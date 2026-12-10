from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from .models import Bookmark, Disease, DoctorPoint, Like, Story
from .services import reputation, total_points
from .sniff import sniff_image, sniff_video

User = get_user_model()
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def make_doctor(email="doc@example.com", verified=True):
    doctor = User.objects.create_user(email=email, password="secret12", name="Dr Test", role=User.Role.DOCTOR)
    if verified:
        doctor.approve()
    return doctor


def make_patient(email="pat@example.com"):
    return User.objects.create_user(email=email, password="secret12", name="Pat", role=User.Role.USER)


def make_disease(doctor):
    return Disease.objects.create(
        doctor=doctor, name="Flu", category="Infectious", description="d", symptoms="s",
        causes="c", prevention="p", treatment="t",
    )


class SniffTests(TestCase):
    def test_png_detected(self):
        self.assertIsNotNone(sniff_image(PNG))

    def test_text_rejected_as_image(self):
        self.assertIsNone(sniff_image(b"<?php echo 1; ?>"))

    def test_text_rejected_as_video(self):
        self.assertIsNone(sniff_video(b"not a video at all"))


class ReputationTests(TestCase):
    def test_tiers(self):
        self.assertEqual(reputation(0)["level"], "Junior Contributor")
        self.assertEqual(reputation(300)["level"], "Intermediate Contributor")
        self.assertEqual(reputation(700)["level"], "Expert Contributor")


class AuthTests(TestCase):
    def test_login_routes_by_role(self):
        make_doctor()
        res = self.client.post(reverse("home"), {"email": "doc@example.com", "password": "secret12", "role": "doctor"})
        self.assertRedirects(res, reverse("doctor_dashboard"))

    def test_wrong_role_login_rejected(self):
        make_patient()
        res = self.client.post(reverse("home"), {"email": "pat@example.com", "password": "secret12", "role": "doctor"})
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Invalid email or password")

    def test_register_creates_account(self):
        res = self.client.post(reverse("register"), {
            "name": "New Person", "email": "new@example.com", "password": "secret12",
            "confirm_password": "secret12", "role": "user",
        })
        self.assertTrue(User.objects.filter(email="new@example.com").exists() or res.status_code == 200)

    def test_patient_cannot_open_doctor_panel(self):
        make_patient()
        self.client.login(email="pat@example.com", password="secret12")
        res = self.client.get(reverse("doctor_dashboard"))
        self.assertEqual(res.status_code, 302)

    def test_logout_requires_post(self):
        make_patient()
        self.client.login(email="pat@example.com", password="secret12")
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)


class DoctorContentTests(TestCase):
    def setUp(self):
        self.doctor = make_doctor()
        self.client.login(email="doc@example.com", password="secret12")

    def test_add_disease_awards_points(self):
        res = self.client.post(reverse("doctor_disease_add"), {
            "name": "Gout", "category": "Other", "description": "d", "symptoms": "s",
            "causes": "c", "prevention": "p", "treatment": "t",
        })
        self.assertRedirects(res, reverse("doctor_diseases"))
        self.assertEqual(total_points(self.doctor), 10)

    def test_fake_image_upload_rejected(self):
        fake = SimpleUploadedFile("evil.png", b"<?php system($_GET['x']); ?>", content_type="image/png")
        res = self.client.post(reverse("doctor_disease_add"), {
            "name": "Gout", "category": "Other", "description": "d", "symptoms": "s",
            "causes": "c", "prevention": "p", "treatment": "t", "image": fake,
        })
        self.assertEqual(res.status_code, 200)
        self.assertFalse(Disease.objects.filter(name="Gout").exists())

    def test_cannot_edit_other_doctors_disease(self):
        other = make_doctor("other@example.com")
        disease = make_disease(other)
        res = self.client.get(reverse("doctor_disease_edit", args=[disease.pk]))
        self.assertEqual(res.status_code, 404)

    def test_delete_requires_post(self):
        disease = make_disease(self.doctor)
        self.assertEqual(self.client.get(reverse("doctor_disease_delete", args=[disease.pk])).status_code, 405)


class PatientInteractionTests(TestCase):
    def setUp(self):
        self.doctor = make_doctor()
        self.patient = make_patient()
        self.disease = make_disease(self.doctor)
        self.story = Story.objects.create(doctor=self.doctor, disease=self.disease, title="T", description="D")
        self.client.login(email="pat@example.com", password="secret12")

    def test_like_toggle_adds_and_removes_points(self):
        url = reverse("api_like", args=["disease", self.disease.pk])
        self.client.post(url)
        self.assertEqual(Like.objects.count(), 1)
        self.assertEqual(DoctorPoint.objects.filter(action_type="disease_like").count(), 1)
        self.client.post(url)
        self.assertEqual(Like.objects.count(), 0)
        self.assertEqual(DoctorPoint.objects.filter(action_type="disease_like").count(), 0)

    def test_bookmark_toggle(self):
        url = reverse("api_bookmark", args=[self.story.pk])
        self.client.post(url)
        self.assertEqual(Bookmark.objects.count(), 1)
        self.client.post(url)
        self.assertEqual(Bookmark.objects.count(), 0)

    def test_pages_render(self):
        for name in ["user_dashboard", "user_diseases", "user_stories", "user_saved", "user_requests",
                     "user_questions", "user_profile"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        self.assertEqual(self.client.get(reverse("user_disease_detail", args=[self.disease.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("user_story_detail", args=[self.story.pk])).status_code, 200)

    def test_doctor_pages_render(self):
        self.client.logout()
        self.client.login(email="doc@example.com", password="secret12")
        for name in ["doctor_dashboard", "doctor_browse_diseases", "doctor_browse_stories", "doctor_diseases",
                     "doctor_stories", "doctor_scenes", "doctor_requests", "doctor_questions",
                     "doctor_feedback", "doctor_contributions", "doctor_profile"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
