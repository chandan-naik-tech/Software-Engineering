"""Global instant search route."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.services.search_service import global_search

router = APIRouter(prefix="/api/search", tags=["Search"])


@router.get("")
def search_all(
    q: str = Query(default="", min_length=0, max_length=200),
    limit: int = Query(default=25, ge=1, le=50),
    db: Session = Depends(get_db),
):
    return global_search(db, q, limit=limit)
