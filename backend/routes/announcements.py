"""Faculty announcements routes."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.db.models import Announcement, User
from backend.schemas.schemas import AnnouncementCreate, AnnouncementOut, AnnouncementUpdate, sanitize_text
from backend.services.auth_service import require_admin

router = APIRouter(prefix="/api/announcements", tags=["Announcements"])


@router.get("", response_model=List[AnnouncementOut])
def list_announcements(db: Session = Depends(get_db)):
    return (
        db.query(Announcement)
        .order_by(Announcement.is_pinned.desc(), Announcement.created_at.desc())
        .all()
    )


@router.post("", response_model=AnnouncementOut, status_code=status.HTTP_201_CREATED)
def create_announcement(
    payload: AnnouncementCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    ann = Announcement(
        title=sanitize_text(payload.title),
        body=sanitize_text(payload.body),
        tag=sanitize_text(payload.tag),
        is_pinned=payload.is_pinned,
        created_by=admin.id,
    )
    db.add(ann)
    db.commit()
    db.refresh(ann)
    return ann


@router.put("/{ann_id}", response_model=AnnouncementOut)
def update_announcement(
    ann_id: int,
    payload: AnnouncementUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    ann = db.query(Announcement).filter(Announcement.id == ann_id).first()
    if not ann:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Announcement not found.")
    if payload.title is not None:
        ann.title = sanitize_text(payload.title)
    if payload.body is not None:
        ann.body = sanitize_text(payload.body)
    if payload.tag is not None:
        ann.tag = sanitize_text(payload.tag)
    if payload.is_pinned is not None:
        ann.is_pinned = payload.is_pinned
    db.commit()
    db.refresh(ann)
    return ann


@router.delete("/{ann_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_announcement(
    ann_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    ann = db.query(Announcement).filter(Announcement.id == ann_id).first()
    if not ann:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Announcement not found.")
    db.delete(ann)
    db.commit()
