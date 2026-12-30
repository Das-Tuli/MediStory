"""Content-based file type detection (no Django imports, so it is easy to unit test).

The PHP app trusted the file's real MIME type, not its name. We do the same by
reading the first bytes ("magic numbers") of the upload.
"""

IMAGE_MAX_BYTES = 5 * 1024 * 1024      # 5 MB
VIDEO_MAX_BYTES = 100 * 1024 * 1024    # 100 MB
DOCUMENT_MAX_BYTES = 8 * 1024 * 1024   # 8 MB (credential scans / PDFs)
CAPTION_MAX_BYTES = 512 * 1024         # 512 KB (WebVTT caption files)

# ISO-media brands that belong to images, not videos (AVIF / HEIC family)
_IMAGE_BRANDS = {b"avif", b"avis", b"heic", b"heix", b"hevc", b"mif1", b"msf1"}


def sniff_image(header: bytes):
    """Return a safe file extension for an allowed image type, or None."""
    if header.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if header[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "webp"
    if header[:2] == b"BM" and len(header) >= 14 and header[6:10] == b"\x00\x00\x00\x00":
        return "bmp"
    if header[4:8] == b"ftyp" and header[8:12] in (b"avif", b"avis"):
        return "avif"
    return None


def sniff_video(header: bytes):
    """Return a safe file extension for an allowed video type, or None."""
    if header[4:8] == b"ftyp":
        brand = header[8:12]
        if brand in _IMAGE_BRANDS:
            return None
        if brand == b"qt  ":
            return "mov"
        return "mp4"
    if header[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    if header[:4] == b"OggS":
        return "ogv"
    return None


def sniff_document(header: bytes):
    """Credential documents: a PDF, or a JPG / PNG / WEBP scan. Returns an extension or None."""
    if header.startswith(b"%PDF-"):
        return "pdf"
    ext = sniff_image(header)
    return ext if ext in ("jpg", "png", "webp") else None


def sniff_captions(header: bytes):
    """WebVTT caption files start with the text WEBVTT (an optional UTF-8 byte-order mark is allowed)."""
    if header.startswith(b"\xef\xbb\xbf"):
        header = header[3:]
    return "vtt" if header.startswith(b"WEBVTT") else None
