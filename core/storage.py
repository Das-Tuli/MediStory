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
import os
import posixpath

import cloudinary
import cloudinary.uploader
import cloudinary.utils
from django.core.files.storage import FileSystemStorage

VIDEO_EXTS = {".mp4", ".webm", ".ogg", ".mov", ".m4v"}
RAW_EXTS = {".vtt", ".txt", ".pdf"}
CLOUDINARY_FOLDER = "medistory"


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
        return bool(os.environ.get("CLOUDINARY_URL"))

    def _is_local(self, name: str) -> bool:
        if not name:
            return False
        try:
            full_path = self.path(name)
        except Exception:
            return False
        return os.path.isfile(full_path)

    def _save(self, name, content):
        if not self._cloudinary_enabled():
            return super()._save(name, content)

        # Normalize to forward slashes and ensure unique deterministic public_id.
        clean_name = name.replace("\\", "/").lstrip("/")
        rtype = _resource_type(clean_name)
        public_id = _public_id(clean_name, rtype)

        content.seek(0)
        cloudinary.uploader.upload(
            content,
            public_id=public_id,
            resource_type=rtype,
            overwrite=True,
            invalidate=True,
            use_filename=True,
            unique_filename=False,
        )
        return clean_name

    def url(self, name):
        if not name:
            return ""
        if not self._cloudinary_enabled() or self._is_local(name):
            return super().url(name)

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
        if self._cloudinary_enabled():
            clean_name = name.replace("\\", "/").lstrip("/")
            rtype = _resource_type(clean_name)
            public_id = _public_id(clean_name, rtype)
            try:
                cloudinary.uploader.destroy(public_id, resource_type=rtype, invalidate=True)
            except Exception:
                pass
