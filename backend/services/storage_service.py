"""Validated file upload and persistent DB + /uploads storage service."""

import mimetypes
from pathlib import Path
import re
import uuid
from fastapi import HTTPException, UploadFile, status
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.db.models import StoredFile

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


def guess_content_type(filename: str, fallback: str = "application/octet-stream") -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return "application/pdf"
    if ext == ".pptx":
        return "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    if ext == ".ppt":
        return "application/vnd.ms-powerpoint"
    if ext == ".docx":
        return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    if ext == ".doc":
        return "application/msword"
    guessed, _ = mimetypes.guess_type(filename)
    return guessed or fallback


async def save_upload_file(upload: UploadFile, category: str, db: Session | None = None) -> tuple[str, int]:
    """Validate extension & size, save to disk (best-effort) AND persist in StoredFile DB table."""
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
    web_path = f"/uploads/{SUBFOLDER_MAP[category]}/{safe_name}"
    ctype = upload.content_type or guess_content_type(safe_name)

    # Save to local/tmp disk if writable
    try:
        target_dir = settings.UPLOAD_DIR / SUBFOLDER_MAP[category]
        target_dir.mkdir(parents=True, exist_ok=True)
        (target_dir / safe_name).write_bytes(content)
    except OSError:
        pass

    # Persist bytes in database so serverless hosts (Vercel) never lose files
    if db is not None:
        db.add(
            StoredFile(
                web_path=web_path,
                filename=safe_name,
                content_type=ctype,
                data=content,
            )
        )

    return web_path, size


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


def build_file_response(web_path: str, db: Session, download: bool = False):
    """Serve file from disk if present, otherwise stream seamlessly from StoredFile in Neon DB."""
    resolved = resolve_safe_upload_path(web_path)
    if resolved:
        headers = (
            {"Content-Disposition": f'attachment; filename="{resolved.name}"'}
            if download
            else {"Content-Disposition": "inline", "X-Content-Type-Options": "nosniff"}
        )
        return FileResponse(
            path=resolved,
            media_type=guess_content_type(resolved.name),
            headers=headers,
        )

    stored = db.query(StoredFile).filter(StoredFile.web_path == web_path).first()
    if stored:
        headers = (
            {"Content-Disposition": f'attachment; filename="{stored.filename}"'}
            if download
            else {"Content-Disposition": "inline", "X-Content-Type-Options": "nosniff"}
        )
        return Response(
            content=stored.data,
            media_type=stored.content_type or guess_content_type(stored.filename),
            headers=headers,
        )

    return None


def delete_upload_file(web_path: str, db: Session | None = None) -> None:
    path = resolve_safe_upload_path(web_path)
    if path:
        path.unlink(missing_ok=True)
    if db is not None and web_path:
        db.query(StoredFile).filter(StoredFile.web_path == web_path).delete()
