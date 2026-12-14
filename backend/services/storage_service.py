"""Validated file upload and local /uploads storage service."""

from pathlib import Path
import re
import uuid
from fastapi import HTTPException, UploadFile, status
from backend.config import get_settings

settings = get_settings()

SUBFOLDER_MAP = {
    "notes": "notes",
    "papers": "papers",
    "resources": "resources",
}


def sanitize_filename(filename: str) -> str:
    base = Path(filename).name
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(base).stem).strip("._") or "document"
    ext = Path(base).suffix.lower()
    return f"{stem}_{uuid.uuid4().hex[:8]}{ext}"


async def save_upload_file(upload: UploadFile, category: str) -> tuple[str, int]:
    """Validate extension & size and save under /uploads/<category>/. Returns (web_path, size_bytes)."""
    if category not in SUBFOLDER_MAP:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid upload category.")
    if not upload.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing filename.")

    ext = Path(upload.filename).suffix.lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(settings.ALLOWED_EXTENSIONS))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext}'. Allowed types: {allowed}",
        )

    content = await upload.read()
    size = len(content)
    if size == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if size > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {settings.MAX_UPLOAD_MB} MB upload limit.",
        )

    safe_name = sanitize_filename(upload.filename)
    target_dir = settings.UPLOAD_DIR / SUBFOLDER_MAP[category]
    target_dir.mkdir(parents=True, exist_ok=True)
    dest = target_dir / safe_name
    dest.write_bytes(content)

    return f"/uploads/{SUBFOLDER_MAP[category]}/{safe_name}", size


def resolve_safe_upload_path(web_path: str) -> Path | None:
    """Resolve a /uploads/... path safely, preventing directory traversal."""
    if not web_path or not web_path.startswith("/uploads/"):
        return None
    rel = web_path.removeprefix("/uploads/").lstrip("/")
    candidate = (settings.UPLOAD_DIR / rel).resolve()
    upload_root = settings.UPLOAD_DIR.resolve()
    if upload_root not in candidate.parents and candidate != upload_root:
        return None
    if not candidate.exists() or not candidate.is_file():
        return None
    return candidate


def delete_upload_file(web_path: str) -> None:
    path = resolve_safe_upload_path(web_path)
    if path:
        path.unlink(missing_ok=True)
