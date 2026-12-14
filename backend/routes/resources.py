"""Course resources (textbooks, reference books, syllabus PDF, lab/mini-project, assignments, links)."""

from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.db.models import DownloadLog, Resource, User
from backend.schemas.schemas import ReorderRequest, ResourceOut, ResourceUpdate, sanitize_text
from backend.services.auth_service import get_client_ip, get_optional_user, require_admin
from backend.services.storage_service import delete_upload_file, resolve_safe_upload_path, save_upload_file

router = APIRouter(prefix="/api/resources", tags=["Resources"])


@router.get("", response_model=List[ResourceOut])
def list_resources(
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(Resource)
    if category:
        q = q.filter(Resource.category == category)
    return q.order_by(Resource.sort_order, Resource.id).all()


@router.post("", response_model=ResourceOut, status_code=status.HTTP_201_CREATED)
async def create_resource(
    title: str = Form(...),
    category: str = Form(...),
    author_or_source: str = Form(""),
    description: str = Form(""),
    external_url: str = Form(""),
    sort_order: int = Form(1),
    file: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    if category not in {"syllabus", "textbook", "reference", "link"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid resource category.")

    file_path = ""
    file_size = 0
    if file and file.filename:
        file_path, file_size = await save_upload_file(file, "resources")
    elif not external_url.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Upload a file or provide an external link.")

    res = Resource(
        title=sanitize_text(title),
        category=category,
        author_or_source=sanitize_text(author_or_source),
        description=sanitize_text(description),
        file_path=file_path,
        external_url=external_url.strip(),
        file_size=file_size,
        sort_order=sort_order,
    )
    db.add(res)
    db.commit()
    db.refresh(res)
    return res


@router.put("/{resource_id}", response_model=ResourceOut)
def update_resource(
    resource_id: int,
    payload: ResourceUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    res = db.query(Resource).filter(Resource.id == resource_id).first()
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found.")

    for field in ("title", "category", "author_or_source", "description"):
        val = getattr(payload, field)
        if val is not None:
            setattr(res, field, sanitize_text(val))
    if payload.external_url is not None:
        res.external_url = payload.external_url.strip()
    if payload.sort_order is not None:
        res.sort_order = payload.sort_order

    db.commit()
    db.refresh(res)
    return res


@router.delete("/{resource_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resource(
    resource_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    res = db.query(Resource).filter(Resource.id == resource_id).first()
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found.")
    delete_upload_file(res.file_path)
    db.delete(res)
    db.commit()


@router.post("/reorder")
def reorder_resources(
    payload: ReorderRequest,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    for item in payload.items:
        res = db.query(Resource).filter(Resource.id == item.id).first()
        if res:
            res.sort_order = item.sort_order
    db.commit()
    return {"status": "reordered", "count": len(payload.items)}


@router.get("/{resource_id}/file")
def download_or_view_resource(
    resource_id: int,
    request: Request,
    download: bool = Query(default=False),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    res = db.query(Resource).filter(Resource.id == resource_id).first()
    if not res or not res.file_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource file not found.")

    resolved = resolve_safe_upload_path(res.file_path)
    if not resolved:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File missing on disk.")

    res.download_count += 1
    db.add(
        DownloadLog(
            item_type="resource",
            item_id=res.id,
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
