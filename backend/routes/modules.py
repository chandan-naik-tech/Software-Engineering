"""Modules and syllabus topics routes (public read, admin edit/reorder)."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from backend.db.database import get_db
from backend.db.models import Module, Topic, User
from backend.schemas.schemas import (
    ModuleOut,
    ModuleUpdate,
    ReorderRequest,
    TopicCreate,
    TopicOut,
    TopicUpdate,
    sanitize_text,
)
from backend.services.auth_service import require_admin

router = APIRouter(prefix="/api", tags=["Modules & Topics"])


@router.get("/modules", response_model=List[ModuleOut])
def list_modules(db: Session = Depends(get_db)):
    return (
        db.query(Module)
        .options(joinedload(Module.topics), joinedload(Module.notes))
        .order_by(Module.sort_order, Module.module_number)
        .all()
    )


@router.get("/modules/{module_number}", response_model=ModuleOut)
def get_module(module_number: int, db: Session = Depends(get_db)):
    mod = (
        db.query(Module)
        .options(joinedload(Module.topics), joinedload(Module.notes))
        .filter(Module.module_number == module_number)
        .first()
    )
    if not mod:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Module not found.")
    return mod


@router.put("/modules/{module_id}", response_model=ModuleOut)
def update_module(
    module_id: int,
    payload: ModuleUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    mod = db.query(Module).filter(Module.id == module_id).first()
    if not mod:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Module not found.")

    if payload.title is not None:
        mod.title = sanitize_text(payload.title)
    if payload.subtitle is not None:
        mod.subtitle = sanitize_text(payload.subtitle)
    if payload.description is not None:
        mod.description = sanitize_text(payload.description)
    if payload.hours is not None:
        mod.hours = payload.hours
    if payload.sort_order is not None:
        mod.sort_order = payload.sort_order

    db.commit()
    db.refresh(mod)
    return mod


@router.post("/topics", response_model=TopicOut, status_code=status.HTTP_201_CREATED)
def create_topic(
    payload: TopicCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    mod = db.query(Module).filter(Module.id == payload.module_id).first()
    if not mod:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parent module not found.")

    topic = Topic(
        module_id=payload.module_id,
        title=sanitize_text(payload.title),
        summary=sanitize_text(payload.summary),
        key_points=sanitize_text(payload.key_points),
        definitions=sanitize_text(payload.definitions),
        diagram_key=sanitize_text(payload.diagram_key),
        sort_order=payload.sort_order,
    )
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return topic


@router.put("/topics/{topic_id}", response_model=TopicOut)
def update_topic(
    topic_id: int,
    payload: TopicUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    topic = db.query(Topic).filter(Topic.id == topic_id).first()
    if not topic:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found.")

    for field in ("title", "summary", "key_points", "definitions", "diagram_key"):
        val = getattr(payload, field)
        if val is not None:
            setattr(topic, field, sanitize_text(val))
    if payload.sort_order is not None:
        topic.sort_order = payload.sort_order

    db.commit()
    db.refresh(topic)
    return topic


@router.delete("/topics/{topic_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_topic(
    topic_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    topic = db.query(Topic).filter(Topic.id == topic_id).first()
    if not topic:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found.")
    db.delete(topic)
    db.commit()


@router.post("/topics/reorder")
def reorder_topics(
    payload: ReorderRequest,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    for item in payload.items:
        topic = db.query(Topic).filter(Topic.id == item.id).first()
        if topic:
            topic.sort_order = item.sort_order
    db.commit()
    return {"status": "reordered", "count": len(payload.items)}
