"""Tests for doctor verification, the admin panel, messaging/follows, the source finder and the PWA."""
import json
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from . import assist
from .models import Disease, Follow, Message, Story

User = get_user_model()
PASSWORD = "secret12"
PDF = b"%PDF-1.7\n" + b"0" * 64


def mk(email, role, verified=False, **extra):
    user = User.objects.create_user(email=email, password=PASSWORD, name=email.split("@")[0], role=role, **extra)
    if verified:
        user.approve()
    return user


def disease_for(doctor, name="Flu"):
    return Disease.objects.create(doctor=doctor, name=name, category="Infectious", description="d", symptoms="s",
                                  causes="c", prevention="p", treatment="t")


class VerificationTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(email="admin@example.com", password=PASSWORD, name="Admin")
        self.doctor = mk("doc@example.com", "doctor", specialization="Cardiology", qualification="MBBS")
        self.patient = mk("pat@example.com", "user")

    def tearDown(self):
        # remove credential files the tests wrote to private_media/
        for user in User.objects.exclude(credential_document=""):
            user.credential_document.delete(save=False)

    def login(self, user):
        self.client.logout()
        self.assertTrue(self.client.login(email=user.email, password=PASSWORD))

    def test_new_doctor_is_pending_and_unverified(self):
        self.assertEqual(self.doctor.verification_status, "pending")
        self.assertFalse(self.doctor.is_verified)

    def test_is_verified_follows_status_and_only_for_doctors(self):
        self.doctor.approve()
        self.assertTrue(User.objects.get(pk=self.doctor.pk).is_verified)
        self.doctor.reject("blurry")
        self.assertFalse(User.objects.get(pk=self.doctor.pk).is_verified)
        self.patient.verification_status = "approved"
        self.patient.save()
        self.assertFalse(User.objects.get(pk=self.patient.pk).is_verified)

    def test_unverified_doctor_cannot_publish(self):
        self.login(self.doctor)
        for name in ("doctor_disease_add", "doctor_story_add", "doctor_scene_add"):
            res = self.client.get(reverse(name))
            self.assertRedirects(res, reverse("doctor_verification"), fetch_redirect_response=False)
        res = self.client.post(reverse("doctor_disease_add"), {"name": "X", "category": "Other", "description": "d",
                                                              "symptoms": "s", "causes": "c", "prevention": "p", "treatment": "t"})
        self.assertEqual(res.status_code, 302)
        self.assertFalse(Disease.objects.exists())

    def test_unverified_doctor_cannot_answer_questions(self):
        self.login(self.doctor)
        res = self.client.post(reverse("doctor_questions"), {"question_id": "1", "answer": "hi"})
        self.assertRedirects(res, reverse("doctor_verification"), fetch_redirect_response=False)

    def test_upload_credentials_then_admin_approves(self):
        self.login(self.doctor)
        res = self.client.post(reverse("doctor_verification"),
                               {"credential_document": SimpleUploadedFile("lic.pdf", PDF, content_type="application/pdf")})
        self.assertRedirects(res, reverse("doctor_verification"))
        self.doctor.refresh_from_db()
        self.assertTrue(self.doctor.credential_document)
        self.assertRegex(self.doctor.credential_document.name, r"credentials/credential_\d+_[0-9a-f]{8}\.pdf$")

        self.login(self.admin)
        res = self.client.post(reverse("admin_doctor_detail", args=[self.doctor.pk]), {"action": "approve", "note": "ok"})
        self.assertRedirects(res, reverse("admin_doctors"))
        self.doctor.refresh_from_db()
        self.assertTrue(self.doctor.is_verified)

    def test_fake_credential_rejected(self):
        self.login(self.doctor)
        res = self.client.post(reverse("doctor_verification"),
                               {"credential_document": SimpleUploadedFile("lic.pdf", b"<?php ?>", content_type="application/pdf")})
        self.assertEqual(res.status_code, 200)
        self.doctor.refresh_from_db()
        self.assertFalse(self.doctor.credential_document)

    def test_cannot_approve_without_document(self):
        self.login(self.admin)
        self.client.post(reverse("admin_doctor_detail", args=[self.doctor.pk]), {"action": "approve"})
        self.doctor.refresh_from_db()
        self.assertFalse(self.doctor.is_verified)

    def test_reject_requires_reason_and_hides_content(self):
        self.doctor.approve()
        disease = disease_for(self.doctor)
        self.login(self.admin)
        res = self.client.post(reverse("admin_doctor_detail", args=[self.doctor.pk]), {"action": "revoke", "note": "licence expired"})
        self.assertEqual(res.status_code, 302)
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.verification_status, "rejected")
        self.login(self.patient)
        self.assertEqual(self.client.get(reverse("user_disease_detail", args=[disease.pk])).status_code, 404)

    def test_patients_only_see_verified_doctors_content(self):
        verified = mk("v@example.com", "doctor", verified=True)
        disease_for(verified, "Visible")
        disease_for(self.doctor, "Hidden")
        self.login(self.patient)
        res = self.client.get(reverse("user_diseases"))
        self.assertContains(res, "Visible")
        self.assertNotContains(res, "Hidden")

    def test_admin_panel_is_admin_only(self):
        for user in (self.patient, self.doctor):
            self.login(user)
            self.assertEqual(self.client.get(reverse("admin_dashboard")).status_code, 302)
            self.assertEqual(self.client.get(reverse("admin_doctors")).status_code, 302)
        self.login(self.admin)
        self.assertEqual(self.client.get(reverse("admin_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin_doctors")).status_code, 200)

    def test_admin_login_goes_to_admin_dashboard(self):
        self.client.logout()
        res = self.client.post(reverse("home"), {"email": "admin@example.com", "password": PASSWORD, "role": "user"})
        self.assertRedirects(res, reverse("admin_dashboard"))

    def test_credential_download_permissions(self):
        self.doctor.credential_document.save("x.pdf", SimpleUploadedFile("x.pdf", PDF), save=True)
        other = mk("other@example.com", "doctor")
        url = reverse("credential_file", args=[self.doctor.pk])
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 404)
        self.login(self.patient)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.login(other)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.login(self.doctor)
        r1 = self.client.get(url)
        self.assertEqual(r1.status_code, 200)
        r1.close()
        self.login(self.admin)
        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res["X-Content-Type-Options"], "nosniff")
        res.close()


class MessagingTests(TestCase):
    def setUp(self):
        self.doctor = mk("doc@example.com", "doctor", verified=True)
        self.unverified = mk("new@example.com", "doctor")
        self.patient = mk("pat@example.com", "user")
        self.other_patient = mk("pat2@example.com", "user")

    def login(self, user):
        self.client.logout()
        self.client.login(email=user.email, password=PASSWORD)

    def send(self, to, body):
        return self.client.post(reverse("api_send_message", args=[to.pk]), data=json.dumps({"body": body}),
                                content_type="application/json")

    def test_follow_toggle(self):
        self.login(self.patient)
        url = reverse("api_follow", args=[self.doctor.pk])
        self.assertEqual(self.client.post(url).json(), {"following": True, "followers": 1})
        self.assertEqual(self.client.post(url).json(), {"following": False, "followers": 0})
        self.assertEqual(Follow.objects.count(), 0)

    def test_cannot_follow_unverified_doctor_or_follow_as_doctor(self):
        self.login(self.patient)
        self.assertEqual(self.client.post(reverse("api_follow", args=[self.unverified.pk])).status_code, 403)
        self.login(self.doctor)
        self.assertEqual(self.client.post(reverse("api_follow", args=[self.doctor.pk])).status_code, 403)

    def test_follow_pair_is_unique(self):
        Follow.objects.create(user=self.patient, doctor=self.doctor)
        from django.db import IntegrityError, transaction
        with self.assertRaises(IntegrityError), transaction.atomic():
            Follow.objects.create(user=self.patient, doctor=self.doctor)

    def test_patient_can_message_verified_doctor_and_thread_works(self):
        self.login(self.patient)
        res = self.send(self.doctor, "Hello doctor")
        self.assertEqual(res.status_code, 201)
        self.login(self.doctor)
        convo = self.client.get(reverse("api_conversations")).json()["conversations"]
        self.assertEqual(convo[0]["unread"], 1)
        thread = self.client.get(reverse("api_thread", args=[self.patient.pk])).json()
        self.assertEqual(thread["messages"][0]["body"], "Hello doctor")
        self.assertFalse(thread["messages"][0]["mine"])
        self.assertEqual(self.client.get(reverse("api_conversations")).json()["conversations"][0]["unread"], 0)
        self.assertEqual(self.send(self.patient, "Reply").status_code, 201)  # patient wrote first, so reply is allowed

    def test_cannot_message_unverified_doctor_or_same_role(self):
        self.login(self.patient)
        self.assertEqual(self.send(self.unverified, "hi").status_code, 403)
        self.assertEqual(self.send(self.other_patient, "hi").status_code, 403)

    def test_doctor_cannot_cold_message_but_can_message_followers(self):
        self.login(self.doctor)
        self.assertEqual(self.send(self.patient, "spam").status_code, 403)
        Follow.objects.create(user=self.patient, doctor=self.doctor)
        self.assertEqual(self.send(self.patient, "welcome").status_code, 201)

    def test_third_party_cannot_read_thread(self):
        Message.objects.create(sender=self.patient, recipient=self.doctor, body="private")
        self.login(self.other_patient)
        res = self.client.get(reverse("api_thread", args=[self.doctor.pk]))
        self.assertEqual(res.json()["messages"], [])  # their own (empty) thread with that doctor only

    def test_validation_and_auth(self):
        self.login(self.patient)
        self.assertEqual(self.send(self.doctor, "   ").status_code, 400)
        self.assertEqual(self.send(self.doctor, "x" * 2001).status_code, 400)
        self.assertEqual(self.client.post(reverse("api_send_message", args=[self.doctor.pk]), data="not json",
                                          content_type="application/json").status_code, 400)
        self.client.logout()
        self.assertEqual(self.client.get(reverse("api_conversations")).status_code, 401)

    def test_csrf_is_enforced(self):
        from django.test import Client
        strict = Client(enforce_csrf_checks=True)
        strict.login(email=self.patient.email, password=PASSWORD)
        res = strict.post(reverse("api_send_message", args=[self.doctor.pk]), data=json.dumps({"body": "x"}),
                          content_type="application/json")
        self.assertEqual(res.status_code, 403)

    def test_rate_limit(self):
        self.login(self.patient)
        with mock.patch("core.views_social.RATE_LIMIT_PER_MINUTE", 3):
            codes = [self.send(self.doctor, f"m{i}").status_code for i in range(5)]
        self.assertEqual(codes, [201, 201, 201, 429, 429])

    def test_message_is_escaped_in_json_not_html(self):
        self.login(self.patient)
        self.send(self.doctor, "<script>alert(1)</script>")
        res = self.client.get(reverse("api_thread", args=[self.doctor.pk]))
        self.assertEqual(res.json()["messages"][0]["body"], "<script>alert(1)</script>")
        self.assertEqual(res["Content-Type"], "application/json")


class AssistParsingTests(SimpleTestCase):
    PUBMED = {"result": {"uids": ["123", "456"],
        "123": {"title": "Salt and blood pressure.", "authors": [{"name": "Lee A"}, {"name": "Kim B"}, {"name": "Roy C"}, {"name": "Das D"}],
                "source": "Hypertension", "pubdate": "2021 Jan", "articleids": [{"idtype": "doi", "value": "10.1/abc"}]},
        "456": {"title": "", "authors": []}}}
    MEDLINE = b"""<?xml version="1.0"?><nlmSearchResult><list>
      <document url="https://medlineplus.gov/highbloodpressure.html"><content name="title">High &lt;span&gt;Blood&lt;/span&gt; Pressure</content>
      <content name="FullSummary">&lt;p&gt;Blood pressure is the force...&lt;/p&gt;</content></document>
      <document url="http://evil.example/x"><content name="title">Bad</content></document></list></nlmSearchResult>"""

    def test_pubmed_summary_parsing(self):
        items = assist.parse_pubmed_summary(self.PUBMED)
        self.assertEqual(len(items), 1)  # the entry with no title is dropped
        self.assertIn("Lee A, Kim B, Roy C et al", items[0]["citation"])
        self.assertIn("PMID: 123", items[0]["citation"])
        self.assertEqual(items[0]["url"], "https://pubmed.ncbi.nlm.nih.gov/123/")

    def test_medlineplus_parsing_strips_html_and_foreign_hosts(self):
        items = assist.parse_medlineplus(self.MEDLINE)
        self.assertEqual([i["title"] for i in items], ["High Blood Pressure"])
        self.assertNotIn("<", items[0]["summary"])

    def test_query_validation(self):
        for bad in ("", "ab", "x" * 201, "   "):
            with self.assertRaises(assist.AssistError):
                assist.clean_query(bad)
        self.assertEqual(assist.clean_query("  high   blood  pressure "), "high blood pressure")

    def test_api_key_stays_server_side(self):
        with mock.patch.dict("os.environ", {"NCBI_API_KEY": "SECRET123"}):
            self.assertIn("api_key=SECRET123", assist._ncbi_params({"db": "pubmed"}))


class AssistEndpointTests(TestCase):
    def setUp(self):
        self.doctor = mk("doc@example.com", "doctor", verified=True)
        self.patient = mk("pat@example.com", "user")

    def test_requires_doctor(self):
        self.client.login(email=self.patient.email, password=PASSWORD)
        self.assertEqual(self.client.get(reverse("doctor_assist"), {"q": "asthma"}).status_code, 302)

    def test_returns_sources_and_never_leaks_key(self):
        self.client.login(email=self.doctor.email, password=PASSWORD)
        fake = {"query": "asthma", "sources": [{"type": "PubMed", "title": "T", "citation": "C", "url": "https://x"}]}
        with mock.patch.dict("os.environ", {"NCBI_API_KEY": "SECRET123"}), \
             mock.patch("core.assist.find_sources", return_value=fake):
            res = self.client.get(reverse("doctor_assist"), {"q": "asthma"})
        self.assertEqual(res.status_code, 200)
        self.assertNotIn("SECRET123", res.content.decode())

    def test_upstream_failure_is_a_clean_error(self):
        self.client.login(email=self.doctor.email, password=PASSWORD)
        with mock.patch("core.assist.find_sources", side_effect=assist.AssistError("down")):
            res = self.client.get(reverse("doctor_assist"), {"q": "asthma attack"})
        self.assertEqual(res.status_code, 502)
        self.assertEqual(res.json()["error"], "down")

    def test_short_query_rejected(self):
        self.client.login(email=self.doctor.email, password=PASSWORD)
        self.assertEqual(self.client.get(reverse("doctor_assist"), {"q": "a"}).status_code, 400)


class PwaTests(TestCase):
    def test_manifest(self):
        res = self.client.get(reverse("pwa_manifest"))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res["Content-Type"], "application/manifest+json")
        data = json.loads(res.content)
        self.assertEqual(data["display"], "standalone")
        self.assertEqual(data["scope"], "/")
        sizes = {i["sizes"] for i in data["icons"]}
        self.assertTrue({"192x192", "512x512"} <= sizes)
        self.assertTrue(any(i["purpose"] == "maskable" for i in data["icons"]))

    def test_service_worker_scope_and_content(self):
        res = self.client.get(reverse("service_worker"))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res["Service-Worker-Allowed"], "/")
        self.assertIn("javascript", res["Content-Type"])
        self.assertEqual(res["Cache-Control"], "no-cache")
        body = res.content.decode()
        self.assertIn("/offline/", body)
        self.assertIn("request.method !== 'GET'", body)
        for private in ("/api/", "/messages", "/credentials"):
            self.assertNotIn(f"cache.put('{private}", body)

    def test_offline_page_is_public_and_self_contained(self):
        res = self.client.get(reverse("offline"))
        self.assertEqual(res.status_code, 200)
        self.assertNotContains(res, "cdn.tailwindcss.com")

    def test_pages_offer_no_install_and_set_theme_colour(self):
        res = self.client.get(reverse("home"))
        self.assertNotContains(res, 'rel="manifest"')
        self.assertContains(res, 'name="theme-color"')
        self.assertContains(res, "viewport-fit=cover")


class AccessibilityContractTests(TestCase):
    def test_landing_page_has_skip_link_target_and_lang(self):
        res = self.client.get(reverse("home"))
        self.assertContains(res, 'href="#main"')
        self.assertContains(res, 'id="main"')
        self.assertContains(res, '<html lang="en">')

    def test_scene_reader_uses_tab_pattern_and_alt_text(self):
        doctor = mk("doc@example.com", "doctor", verified=True)
        disease = disease_for(doctor)
        story = Story.objects.create(doctor=doctor, disease=disease, title="T", description="D")
        story.scenes.create(title="Scene A", narration="n", medical_explanation="m", scene_order=1,
                            image="scenes/a.png", image_alt="A garden hose with water spraying")
        mk("pat@example.com", "user")
        self.client.login(email="pat@example.com", password=PASSWORD)
        res = self.client.get(reverse("user_story_detail", args=[story.pk]))
        self.assertContains(res, 'role="tablist"')
        self.assertContains(res, 'aria-controls="scene-panel-0"')
        self.assertContains(res, 'role="tabpanel"')
        self.assertContains(res, 'alt="A garden hose with water spraying"')

    def test_form_errors_are_linked_to_fields(self):
        mk("pat@example.com", "user")
        res = self.client.post(reverse("register"), {"name": "", "email": "bad", "password": "1", "confirm_password": "2", "role": "user"})
        self.assertContains(res, 'role="alert"')
        self.assertContains(res, 'aria-invalid="true"')
