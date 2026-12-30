"""Upload validation + safe, generated file names (replaces handleImageUpload / handleVideoUpload)."""
import secrets
import time

from django import forms
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile

from .forms_base import FILE_CLASS
from .sniff import (
    CAPTION_MAX_BYTES, DOCUMENT_MAX_BYTES, IMAGE_MAX_BYTES, VIDEO_MAX_BYTES,
    sniff_captions, sniff_document, sniff_image, sniff_video,
)


def _read_header(f, size=32):
    f.seek(0)
    header = f.read(size)
    f.seek(0)
    return header


def _safe_name(prefix, ext):
    return f"{prefix}_{int(time.time())}_{secrets.token_hex(4)}.{ext}"


def process_image_upload(f, prefix="img"):
    if f.size > IMAGE_MAX_BYTES:
        raise ValidationError("Uploaded image exceeds the 5 MB maximum file size.")
    ext = sniff_image(_read_header(f))
    if ext is None:
        raise ValidationError("Invalid image format. Allowed formats: JPG, PNG, WEBP, GIF, BMP, AVIF.")
    f.name = _safe_name(prefix, ext)  # never trust the client's file name
    return f


def process_video_upload(f, prefix="video"):
    if f.size > VIDEO_MAX_BYTES:
        raise ValidationError("Uploaded video exceeds the 100 MB maximum file size.")
    ext = sniff_video(_read_header(f))
    if ext is None:
        raise ValidationError("Invalid video format. Allowed formats: MP4, WEBM, OGG, MOV.")
    f.name = _safe_name(prefix, ext)
    return f


def process_document_upload(f, prefix="doc"):
    if f.size > DOCUMENT_MAX_BYTES:
        raise ValidationError("Uploaded document exceeds the 8 MB maximum file size.")
    ext = sniff_document(_read_header(f))
    if ext is None:
        raise ValidationError("Invalid document. Upload a PDF, JPG, PNG or WEBP file.")
    f.name = _safe_name(prefix, ext)
    return f


def process_caption_upload(f, prefix="captions"):
    if f.size > CAPTION_MAX_BYTES:
        raise ValidationError("Caption file exceeds the 512 KB maximum file size.")
    ext = sniff_captions(_read_header(f))
    if ext is None:
        raise ValidationError("Invalid caption file. Upload a WebVTT (.vtt) file that starts with WEBVTT.")
    f.name = _safe_name(prefix, ext)
    return f


class SafeImageField(forms.FileField):
    """File field that accepts only real images and renames them."""

    def __init__(self, *args, prefix="img", **kwargs):
        self.prefix = prefix
        kwargs.setdefault("widget", forms.FileInput(attrs={"accept": "image/*", "class": FILE_CLASS}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        data = super().clean(data, initial)
        if isinstance(data, UploadedFile):
            data = process_image_upload(data, self.prefix)
        return data


class SafeVideoField(forms.FileField):
    """File field that accepts only real videos and renames them."""

    def __init__(self, *args, prefix="video", **kwargs):
        self.prefix = prefix
        kwargs.setdefault("widget", forms.FileInput(attrs={"accept": "video/*", "class": FILE_CLASS}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        data = super().clean(data, initial)
        if isinstance(data, UploadedFile):
            data = process_video_upload(data, self.prefix)
        return data


class SafeDocumentField(forms.FileField):
    """Credential upload: real PDFs / scans only, renamed to a generated name."""

    def __init__(self, *args, prefix="credential", **kwargs):
        self.prefix = prefix
        kwargs.setdefault(
            "widget",
            forms.FileInput(attrs={"accept": "application/pdf,image/jpeg,image/png,image/webp", "class": FILE_CLASS}),
        )
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        data = super().clean(data, initial)
        if isinstance(data, UploadedFile):
            data = process_document_upload(data, self.prefix)
        return data


class SafeCaptionField(forms.FileField):
    """WebVTT captions for scene videos."""

    def __init__(self, *args, prefix="captions", **kwargs):
        self.prefix = prefix
        kwargs.setdefault("widget", forms.FileInput(attrs={"accept": ".vtt,text/vtt", "class": FILE_CLASS}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        data = super().clean(data, initial)
        if isinstance(data, UploadedFile):
            data = process_caption_upload(data, self.prefix)
        return data
