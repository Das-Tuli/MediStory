"""Hybrid media storage: Cloudinary for new uploads, local /media/ fallback for bundled files.

Why?
- On Render's free tier, local disk is ephemeral so newly uploaded disease images,
  scene images, and scene videos disappear after a restart or redeploy.
- Existing seeded images committed in `media/` still live on disk in the repo.

When CLOUDINARY_URL is set:
- New uploads are pushed straight to Cloudinary (auto-picking image/video/raw).
- URLs for files that already exist locally in MEDIA_ROOT still serve from /media/,
  so bundled seeded content keeps working without needing a manual re-upload.
"""
import io
import logging
import os
import posixpath
import urllib.request

import cloudinary
import cloudinary.uploader
import cloudinary.utils
from django.core.files.storage import FileSystemStorage

logger = logging.getLogger(__name__)

VIDEO_EXTS = {".mp4", ".webm", ".ogg", ".mov", ".m4v"}
RAW_EXTS = {".vtt", ".txt", ".pdf"}
CLOUDINARY_FOLDER = "medistory"


def _clean_cloudinary_url() -> str:
    raw = (os.environ.get("CLOUDINARY_URL") or "").strip().strip('"').strip("'")
    if raw.startswith("CLOUDINARY_URL="):
        raw = raw.split("=", 1)[1].strip().strip('"').strip("'")
    return raw


def _configure_cloudinary() -> bool:
    url = _clean_cloudinary_url()
    if not url:
        return False
    # Ensure cloudinary SDK picks up the cleaned URL even if the env var had whitespace/quotes.
    os.environ["CLOUDINARY_URL"] = url
    cloudinary.config(cloudinary_url=url, secure=True)
    return True


def _resource_type(name: str) -> str:
    ext = os.path.splitext(name)[1].lower()
    if ext in VIDEO_EXTS:
        return "video"
    if ext in RAW_EXTS:
        return "raw"
    return "image"


def _public_id(name: str, resource_type: str) -> str:
    normalized = name.replace("\\", "/").lstrip("/")
    if resource_type == "raw":
        # Cloudinary keeps extensions inside public_id for raw assets.
        return f"{CLOUDINARY_FOLDER}/{normalized}"
    stem, _ = posixpath.splitext(normalized)
    return f"{CLOUDINARY_FOLDER}/{stem}"


def _format(name: str) -> str:
    return os.path.splitext(name)[1].lstrip(".").lower()


class HybridCloudinaryStorage(FileSystemStorage):
    """Stores uploads on Cloudinary while still serving bundled local MEDIA_ROOT files."""

    def _cloudinary_enabled(self) -> bool:
        return bool(_clean_cloudinary_url())

    def _is_local(self, name: str) -> bool:
        if not name:
            return False
        try:
            full_path = self.path(name)
        except Exception:
            return False
        return os.path.isfile(full_path)

    def _save(self, name, content):
        if not _configure_cloudinary():
            return super()._save(name, content)

        # Normalize to forward slashes and ensure unique deterministic public_id.
        clean_name = name.replace("\\", "/").lstrip("/")
        rtype = _resource_type(clean_name)
        public_id = _public_id(clean_name, rtype)

        # Unwrap Django's UploadedFile safely for Cloudinary's uploader.
        if hasattr(content, "seek"):
            content.seek(0)
        if rtype == "video":
            upload_source = getattr(content, "file", content)
            if hasattr(upload_source, "seek"):
                upload_source.seek(0)
            cloudinary.uploader.upload_large(
                upload_source,
                public_id=public_id,
                resource_type="video",
                overwrite=True,
                invalidate=True,
            )
        else:
            upload_source = io.BytesIO(content.read())
            cloudinary.uploader.upload(
                upload_source,
                public_id=public_id,
                resource_type=rtype,
                overwrite=True,
                invalidate=True,
            )
        return clean_name

    def _open(self, name, mode="rb"):
        if not self._cloudinary_enabled() or self._is_local(name):
            return super()._open(name, mode)
        with urllib.request.urlopen(self.url(name), timeout=20) as resp:
            return io.BytesIO(resp.read())

    def url(self, name):
        if not name:
            return ""
        if not self._cloudinary_enabled() or self._is_local(name):
            return super().url(name)

        _configure_cloudinary()
        clean_name = name.replace("\\", "/").lstrip("/")
        rtype = _resource_type(clean_name)
        public_id = _public_id(clean_name, rtype)

        kwargs = {"resource_type": rtype, "secure": True}
        fmt = _format(clean_name)
        if rtype != "raw" and fmt:
            kwargs["format"] = fmt
        return cloudinary.utils.cloudinary_url(public_id, **kwargs)[0]

    def exists(self, name):
        # Names are generated with timestamp + random hex, so skip remote HEAD checks
        # during form saves and only check local disk when Cloudinary is off.
        if not self._cloudinary_enabled():
            return super().exists(name)
        return self._is_local(name)

    def delete(self, name):
        if not name:
            return
        if self._is_local(name):
            super().delete(name)
            return
        if _configure_cloudinary():
            clean_name = name.replace("\\", "/").lstrip("/")
            rtype = _resource_type(clean_name)
            public_id = _public_id(clean_name, rtype)
            try:
                cloudinary.uploader.destroy(public_id, resource_type=rtype, invalidate=True)
            except Exception:
                logger.exception("Failed to delete Cloudinary asset %s", public_id)
