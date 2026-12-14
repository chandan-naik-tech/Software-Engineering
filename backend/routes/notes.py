"""Module notes, PPTs, reference & video links CRUD + secure file download/view."""

from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.db.models import DownloadLog, Module, Note, User
from backend.schemas.schemas import NoteOut, NoteUpdate, ReorderRequest, sanitize_text
from backend.services.auth_service import get_client_ip, get_optional_user, require_admin
from backend.services.storage_service import delete_upload_file, resolve_safe_upload_path, save_upload_file

router = APIRouter(prefix="/api/notes", tags=["Notes"])


@router.get("", response_model=List[NoteOut])
def list_notes(
    module_id: Optional[int] = Query(default=None),
    kind: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(Note)
    if module_id is not None:
        q = q.filter(Note.module_id == module_id)
    if kind:
        q = q.filter(Note.kind == kind)
    return q.order_by(Note.sort_order, Note.id).all()


@router.post("", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
async def create_note(
    module_id: int = Form(...),
    title: str = Form(...),
    description: str = Form(""),
    kind: str = Form("pdf"),
    external_url: str = Form(""),
    sort_order: int = Form(1),
    file: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    mod = db.query(Module).filter(Module.id == module_id).first()
    if not mod:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Module not found.")

    if kind not in {"pdf", "ppt", "docx", "image", "link", "video"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid note kind.")

    file_path = ""
    file_size = 0
    if file and file.filename:
        file_path, file_size = await save_upload_file(file, "notes")
    elif kind in {"pdf", "ppt", "docx", "image"} and not external_url.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Upload a file or provide a URL.")

    note = Note(
        module_id=module_id,
        title=sanitize_text(title),
        description=sanitize_text(description),
        kind=kind,
        file_path=file_path,
        external_url=external_url.strip(),
        file_size=file_size,
        sort_order=sort_order,
        uploaded_by=admin.id,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@router.put("/{note_id}", response_model=NoteOut)
def update_note(
    note_id: int,
    payload: NoteUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found.")

    if payload.module_id is not None:
        note.module_id = payload.module_id
    if payload.title is not None:
        note.title = sanitize_text(payload.title)
    if payload.description is not None:
        note.description = sanitize_text(payload.description)
    if payload.kind is not None:
        note.kind = payload.kind
    if payload.external_url is not None:
        note.external_url = payload.external_url.strip()
    if payload.sort_order is not None:
        note.sort_order = payload.sort_order

    db.commit()
    db.refresh(note)
    return note


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(
    note_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found.")
    delete_upload_file(note.file_path)
    db.delete(note)
    db.commit()


@router.post("/reorder")
def reorder_notes(
    payload: ReorderRequest,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    for item in payload.items:
        note = db.query(Note).filter(Note.id == item.id).first()
        if note:
            note.sort_order = item.sort_order
    db.commit()
    return {"status": "reordered", "count": len(payload.items)}


@router.get("/{note_id}/file")
def download_or_view_note(
    note_id: int,
    request: Request,
    download: bool = Query(default=False),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note or not note.file_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note file not found.")

    resolved = resolve_safe_upload_path(note.file_path)
    if not resolved:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File missing on disk.")

    note.download_count += 1
    db.add(
        DownloadLog(
            item_type="note",
            item_id=note.id,
            user_id=user.id if user else None,
            ip_address=get_client_ip(request),
        )
    )
    db.commit()

    disposition = "attachment" if download else "inline"
    return FileResponse(
        path=resolved,
        filename=resolved.name,
        headers={"Content-Disposition": f'{disposition}; filename="{resolved.name}"'},
    )
