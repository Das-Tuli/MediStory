"""Scene form: the four media combinations, ordering, moving, and the admin login."""
import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User

from .models import Disease, Scene, Story

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64
MP4 = b"\x00\x00\x00\x18ftypisom" + b"0" * 64
MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=MEDIA)
class SceneTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.doctor = User.objects.create_user("d@example.com", "secret123", name="Doc", role="doctor",
                                               verification_status="approved")
        disease = Disease.objects.create(doctor=self.doctor, name="D", category="Other", description="d",
                                         symptoms="s", causes="c", prevention="p", treatment="t")
        self.story = Story.objects.create(doctor=self.doctor, disease=disease, title="S", description="d")
        self.client.force_login(self.doctor)

    def add(self, title, image=False, video=False):
        data = {"story_id": self.story.pk, "title": title}
        if image:
            data["image"] = SimpleUploadedFile("a.png", PNG)
        if video:
            data["video"] = SimpleUploadedFile("a.mp4", MP4)
        self.assertEqual(self.client.post(reverse("doctor_scene_add"), data).status_code, 302)
        return Scene.objects.get(title=title)

    def titles(self):
        return [s.title for s in self.story.scenes.all()]

    def test_media_combinations_order_move_delete_and_patient_view(self):
        self.add("title-only")
        self.add("image-only", image=True)
        video = self.add("video-only", video=True)
        both = self.add("both", image=True, video=True)
        self.assertEqual(both.scene_order, 4)
        self.client.post(reverse("doctor_scene_move", args=[both.pk]), {"direction": "up"})
        self.assertEqual(self.titles(), ["title-only", "image-only", "both", "video-only"])
        self.client.post(reverse("doctor_scene_delete", args=[video.pk]))
        self.assertEqual([s.scene_order for s in self.story.scenes.all()], [1, 2, 3])
        self.assertContains(self.client.get(reverse("doctor_scenes")), "Move up")
        self.client.force_login(User.objects.create_user("p@example.com", "secret123", name="Pat"))
        page = self.client.get(reverse("user_story_detail", args=[self.story.pk]))
        self.assertContains(page, "<video ", count=1)
        self.assertNotContains(page, "No illustration")

    def test_edit_removes_media_and_keeps_legacy_text(self):
        scene = self.add("x", image=True, video=True)
        Scene.objects.filter(pk=scene.pk).update(narration="old text")
        self.client.post(reverse("doctor_scene_edit", args=[scene.pk]), {"title": "y", "remove_video": "on"})
        scene.refresh_from_db()
        self.assertTrue(scene.image)
        self.assertFalse(scene.video)
        self.assertEqual(scene.narration, "old text")

    def test_admin_login_accepts_only_administrators(self):
        User.objects.create_superuser("a@example.com", "secret123", name="Admin")
        self.client.logout()
        data = {"email": "d@example.com", "password": "secret123", "role": "admin"}
        self.assertContains(self.client.post(reverse("home"), data), "Invalid email or password")
        data["email"] = "a@example.com"
        self.assertRedirects(self.client.post(reverse("home"), data), reverse("admin_dashboard"))

    def test_guests_browse_but_cannot_act(self):
        self.client.logout()
        for name, args in (("user_diseases", []), ("user_disease_detail", [self.story.disease_id]),
                           ("user_stories", []), ("user_story_detail", [self.story.pk]), ("user_doctors", []), ("home", [])):
            self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 200, name)
        url = reverse("user_story_detail", args=[self.story.pk])
        self.assertRedirects(self.client.post(url, {"rating": 5}), f"/?next={url}#login", fetch_redirect_response=False)
        self.assertEqual(self.client.post(reverse("api_like", args=["story", self.story.pk]))["HX-Redirect"], "/#login")
