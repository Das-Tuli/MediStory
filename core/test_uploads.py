"""Upload hardening tests: content-based type detection, size limits and generated file names.

The rules (same as the original PHP handleImageUpload / handleVideoUpload, but stricter):
  * the file's real bytes decide the type, never its name or the browser's Content-Type
  * size limits: images 5 MB, videos 100 MB, credential documents 8 MB, captions 512 KB
  * the stored name is always generated (prefix_timestamp_random.ext); the client's name is discarded
"""
import re

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase

from . import sniff
from .uploads import (
    process_caption_upload, process_document_upload, process_image_upload, process_video_upload,
)

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
GIF = b"GIF89a" + b"\x00" * 64
WEBP = b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 64
AVIF = b"\x00\x00\x00\x20ftypavif" + b"\x00" * 64
HEIC = b"\x00\x00\x00\x20ftypheic" + b"\x00" * 64
MP4 = b"\x00\x00\x00\x20ftypisom" + b"\x00" * 64
MOV = b"\x00\x00\x00\x14ftypqt  " + b"\x00" * 64
WEBM = b"\x1a\x45\xdf\xa3" + b"\x00" * 64
PDF = b"%PDF-1.7\n" + b"0" * 64
EXE = b"MZ\x90\x00" + b"\x00" * 64
PHP = b"<?php system($_GET['c']); ?>"
HTML = b"<!doctype html><script>alert(1)</script>"
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"></svg>'
GENERATED = re.compile(r"^[a-z_]+_\d{9,}_[0-9a-f]{8}\.[a-z0-9]+$")


def upload(name, data, content_type="application/octet-stream"):
    return SimpleUploadedFile(name, data, content_type=content_type)


class ImageUploadTests(SimpleTestCase):
    def test_real_images_accepted(self):
        for data, ext in [(PNG, "png"), (JPG, "jpg"), (GIF, "gif"), (WEBP, "webp"), (AVIF, "avif")]:
            f = process_image_upload(upload("x.bin", data), "disease")
            self.assertTrue(f.name.endswith("." + ext), f.name)

    def test_extension_is_taken_from_content_not_filename(self):
        f = process_image_upload(upload("photo.php", PNG), "disease")
        self.assertTrue(f.name.endswith(".png"))

    def test_lying_content_type_does_not_help(self):
        with self.assertRaises(ValidationError):
            process_image_upload(upload("a.png", PHP, content_type="image/png"))

    def test_dangerous_content_rejected_even_with_image_name(self):
        for name, data in [("a.png", PHP), ("a.jpg", HTML), ("a.png", SVG), ("a.jpg", EXE), ("a.png", b"")]:
            with self.assertRaises(ValidationError, msg=name):
                process_image_upload(upload(name, data))

    def test_heic_is_not_an_allowed_image(self):
        with self.assertRaises(ValidationError):
            process_image_upload(upload("a.heic", HEIC))

    def test_size_limit_is_enforced_before_reading_content(self):
        f = upload("big.png", PNG)
        f.size = sniff.IMAGE_MAX_BYTES + 1
        with self.assertRaisesMessage(ValidationError, "5 MB"):
            process_image_upload(f)

    def test_exactly_at_limit_is_allowed(self):
        f = upload("ok.png", PNG)
        f.size = sniff.IMAGE_MAX_BYTES
        self.assertIsNotNone(process_image_upload(f))

    def test_generated_name_discards_client_name(self):
        hostile = ["../../etc/passwd.png", "..\\..\\evil.png", "evil.php.png", "a\x00.php.png", "<script>.png", "ünï.png", ""]
        for name in hostile:
            f = process_image_upload(upload(name or "x", PNG), "scene")
            self.assertRegex(f.name, GENERATED, name)
            self.assertNotIn("..", f.name)
            self.assertNotIn("/", f.name)
            self.assertNotIn("\\", f.name)

    def test_two_uploads_never_share_a_name(self):
        names = {process_image_upload(upload("same.png", PNG), "scene").name for _ in range(50)}
        self.assertEqual(len(names), 50)


class VideoUploadTests(SimpleTestCase):
    def test_real_videos_accepted(self):
        for data, ext in [(MP4, "mp4"), (MOV, "mov"), (WEBM, "webm")]:
            self.assertTrue(process_video_upload(upload("v.bin", data), "scene_video").name.endswith("." + ext))

    def test_image_and_script_rejected_as_video(self):
        for data in (PNG, PHP, HTML, EXE, HEIC, AVIF):
            with self.assertRaises(ValidationError):
                process_video_upload(upload("v.mp4", data))

    def test_video_size_limit(self):
        f = upload("big.mp4", MP4)
        f.size = sniff.VIDEO_MAX_BYTES + 1
        with self.assertRaisesMessage(ValidationError, "100 MB"):
            process_video_upload(f)

    def test_video_name_is_generated(self):
        self.assertRegex(process_video_upload(upload("../x.mp4", MP4), "scene_video").name, GENERATED)


class DocumentUploadTests(SimpleTestCase):
    def test_pdf_and_scans_accepted(self):
        for data, ext in [(PDF, "pdf"), (PNG, "png"), (JPG, "jpg"), (WEBP, "webp")]:
            self.assertTrue(process_document_upload(upload("licence", data)).name.endswith("." + ext))

    def test_other_types_rejected(self):
        for data in (EXE, PHP, HTML, SVG, GIF, MP4):
            with self.assertRaises(ValidationError):
                process_document_upload(upload("licence.pdf", data))

    def test_document_size_limit(self):
        f = upload("big.pdf", PDF)
        f.size = sniff.DOCUMENT_MAX_BYTES + 1
        with self.assertRaisesMessage(ValidationError, "8 MB"):
            process_document_upload(f)

    def test_document_name_is_generated(self):
        self.assertRegex(process_document_upload(upload("My Licence.pdf", PDF), "credential").name, GENERATED)


class CaptionUploadTests(SimpleTestCase):
    def test_webvtt_accepted_with_or_without_bom(self):
        for data in (b"WEBVTT\n\n00:00.000 --> 00:02.000\nHello", b"\xef\xbb\xbfWEBVTT\n"):
            self.assertTrue(process_caption_upload(upload("c.txt", data)).name.endswith(".vtt"))

    def test_other_text_rejected(self):
        for data in (PHP, HTML, b"1\n00:00:01,000 --> 00:00:02,000\nSRT is not accepted", b"<html>"):
            with self.assertRaises(ValidationError):
                process_caption_upload(upload("c.vtt", data))

    def test_caption_size_limit(self):
        f = upload("c.vtt", b"WEBVTT\n")
        f.size = sniff.CAPTION_MAX_BYTES + 1
        with self.assertRaises(ValidationError):
            process_caption_upload(f)


class SniffUnitTests(SimpleTestCase):
    """Pure byte-level checks, including truncated and boundary input."""

    def test_empty_and_tiny_inputs_are_rejected(self):
        for fn in (sniff.sniff_image, sniff.sniff_video, sniff.sniff_document, sniff.sniff_captions):
            for data in (b"", b"\x00", b"\xff", b"RIFF"):
                self.assertIsNone(fn(data), (fn.__name__, data))

    def test_riff_without_webp_is_not_an_image(self):
        self.assertIsNone(sniff.sniff_image(b"RIFF\x00\x00\x00\x00WAVEfmt "))

    def test_bmp_requires_reserved_zero_bytes(self):
        self.assertEqual(sniff.sniff_image(b"BM" + b"\x00" * 4 + b"\x00\x00\x00\x00" + b"\x00" * 8), "bmp")
        self.assertIsNone(sniff.sniff_image(b"BM this is just text that starts with BM"))
