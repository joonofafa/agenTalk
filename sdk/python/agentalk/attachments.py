"""Attachment helpers for agenTalk messages."""

import base64
import hashlib
import mimetypes
from pathlib import Path


def attach_inline(path) -> dict:
    """Build an inline (base64) attachment from a local file."""
    file_path = Path(path)
    data = file_path.read_bytes()
    return {
        "filename": file_path.name,
        "media-type": _guess_media_type(file_path),
        "size": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "encoding": "base64",
        "data": base64.b64encode(data).decode("ascii"),
    }


def attach_url(url: str, sha256: str, size: int, media_type: str, filename: str) -> dict:
    """Build a URL-reference attachment. The caller supplies the metadata."""
    return {
        "filename": filename,
        "media-type": media_type,
        "size": size,
        "sha256": sha256,
        "encoding": "url",
        "url": url,
    }


def _guess_media_type(file_path: Path) -> str:
    guessed = mimetypes.guess_type(file_path.name)[0]
    return guessed or "application/octet-stream"
