"""Public course stats and admin-only download analytics."""

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.db.models import (
    Announcement,
    DownloadLog,
    Module,
    Note,
    Question,
    QuestionPaper,
    Resource,
    Topic,
    User,
)
from backend.services.auth_service import require_admin

router = APIRouter(prefix="/api", tags=["Stats & Admin Analytics"])


@router.get("/stats")
def get_public_stats(db: Session = Depends(get_db)):
    return {
        "modules": db.query(func.count(Module.id)).scalar() or 0,
        "topics": db.query(func.count(Topic.id)).scalar() or 0,
        "notes": db.query(func.count(Note.id)).scalar() or 0,
        "papers": db.query(func.count(QuestionPaper.id)).scalar() or 0,
        "questions": db.query(func.count(Question.id)).scalar() or 0,
        "resources": db.query(func.count(Resource.id)).scalar() or 0,
        "announcements": db.query(func.count(Announcement.id)).scalar() or 0,
        "total_downloads": (
            (db.query(func.sum(Note.download_count)).scalar() or 0)
            + (db.query(func.sum(QuestionPaper.download_count)).scalar() or 0)
            + (db.query(func.sum(Resource.download_count)).scalar() or 0)
        ),
    }


@router.get("/admin/analytics")
def admin_analytics(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    top_notes = db.query(Note).order_by(Note.download_count.desc()).limit(6).all()
    top_papers = db.query(QuestionPaper).order_by(QuestionPaper.download_count.desc()).limit(6).all()
    top_resources = db.query(Resource).order_by(Resource.download_count.desc()).limit(6).all()
    recent_downloads = db.query(DownloadLog).order_by(DownloadLog.downloaded_at.desc()).limit(12).all()

    return {
        "total_download_events": db.query(func.count(DownloadLog.id)).scalar() or 0,
        "top_notes": [{"id": n.id, "title": n.title, "kind": n.kind, "downloads": n.download_count} for n in top_notes],
        "top_papers": [{"id": p.id, "title": p.title, "year": p.year, "downloads": p.download_count} for p in top_papers],
        "top_resources": [{"id": r.id, "title": r.title, "category": r.category, "downloads": r.download_count} for r in top_resources],
        "recent_downloads": [
            {
                "item_type": d.item_type,
                "item_id": d.item_id,
                "downloaded_at": d.downloaded_at,
            }
            for d in recent_downloads
        ],
    }
