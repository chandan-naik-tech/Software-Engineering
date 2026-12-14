"""Previous Year Question Papers, Tagged Questions, and Exam Prep Mode analytics routes."""

from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.db.models import DownloadLog, Module, Question, QuestionPaper, User
from backend.schemas.schemas import (
    PaperOut,
    PaperUpdate,
    QuestionCreate,
    QuestionOut,
    QuestionUpdate,
    sanitize_text,
)
from backend.services.analytics_service import build_exam_prep_analytics
from backend.services.auth_service import get_client_ip, get_optional_user, require_admin
from backend.services.storage_service import delete_upload_file, resolve_safe_upload_path, save_upload_file

router = APIRouter(prefix="/api", tags=["Question Papers & Exam Prep"])


@router.get("/papers", response_model=List[PaperOut])
def list_papers(
    year: Optional[int] = Query(default=None),
    session: Optional[str] = Query(default=None),
    scheme: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(QuestionPaper)
    if year is not None:
        q = q.filter(QuestionPaper.year == year)
    if session:
        q = q.filter(QuestionPaper.session == session)
    if scheme:
        q = q.filter(QuestionPaper.scheme == scheme)
    return q.order_by(QuestionPaper.year.desc(), QuestionPaper.sort_order, QuestionPaper.id).all()


@router.post("/papers", response_model=PaperOut, status_code=status.HTTP_201_CREATED)
async def create_paper(
    title: str = Form(...),
    year: int = Form(...),
    session: str = Form(...),
    scheme: str = Form("2022 Scheme"),
    subject_code: str = Form("BCS501"),
    sort_order: int = Form(1),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    file_path, file_size = await save_upload_file(file, "papers")
    paper = QuestionPaper(
        title=sanitize_text(title),
        year=year,
        session=sanitize_text(session),
        scheme=sanitize_text(scheme),
        subject_code=sanitize_text(subject_code),
        file_path=file_path,
        file_size=file_size,
        sort_order=sort_order,
    )
    db.add(paper)
    db.commit()
    db.refresh(paper)
    return paper


@router.put("/papers/{paper_id}", response_model=PaperOut)
def update_paper(
    paper_id: int,
    payload: PaperUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    paper = db.query(QuestionPaper).filter(QuestionPaper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question paper not found.")

    for field in ("title", "session", "scheme", "subject_code"):
        val = getattr(payload, field)
        if val is not None:
            setattr(paper, field, sanitize_text(val))
    if payload.year is not None:
        paper.year = payload.year
    if payload.sort_order is not None:
        paper.sort_order = payload.sort_order

    db.commit()
    db.refresh(paper)
    return paper


@router.delete("/papers/{paper_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_paper(
    paper_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    paper = db.query(QuestionPaper).filter(QuestionPaper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question paper not found.")
    delete_upload_file(paper.file_path)
    db.delete(paper)
    db.commit()


@router.get("/papers/{paper_id}/file")
def download_or_view_paper(
    paper_id: int,
    request: Request,
    download: bool = Query(default=False),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    paper = db.query(QuestionPaper).filter(QuestionPaper.id == paper_id).first()
    if not paper or not paper.file_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question paper file not found.")

    resolved = resolve_safe_upload_path(paper.file_path)
    if not resolved:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File missing on disk.")

    paper.download_count += 1
    db.add(
        DownloadLog(
            item_type="paper",
            item_id=paper.id,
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


# ── Exam Prep Questions CRUD & Analytics ──────────────────────────────────────
@router.get("/questions", response_model=List[QuestionOut])
def list_questions(
    module_id: Optional[int] = Query(default=None),
    year: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(Question)
    if module_id is not None:
        q = q.filter(Question.module_id == module_id)
    if year is not None:
        q = q.filter(Question.year == year)
    return q.order_by(Question.year.desc(), Question.marks.desc()).all()


@router.post("/questions", response_model=QuestionOut, status_code=status.HTTP_201_CREATED)
def create_question(
    payload: QuestionCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    mod = db.query(Module).filter(Module.id == payload.module_id).first()
    if not mod:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Module not found.")

    q = Question(
        paper_id=payload.paper_id,
        module_id=payload.module_id,
        topic_name=sanitize_text(payload.topic_name),
        question_text=sanitize_text(payload.question_text),
        marks=payload.marks,
        year=payload.year,
        session=sanitize_text(payload.session),
        is_important=payload.is_important,
        answer_hint=sanitize_text(payload.answer_hint),
    )
    db.add(q)
    db.commit()
    db.refresh(q)
    return q


@router.put("/questions/{question_id}", response_model=QuestionOut)
def update_question(
    question_id: int,
    payload: QuestionUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")

    for field in ("topic_name", "question_text", "session", "answer_hint"):
        val = getattr(payload, field)
        if val is not None:
            setattr(q, field, sanitize_text(val))
    for field in ("paper_id", "module_id", "marks", "year", "is_important"):
        val = getattr(payload, field)
        if val is not None:
            setattr(q, field, val)

    db.commit()
    db.refresh(q)
    return q


@router.delete("/questions/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_question(
    question_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")
    db.delete(q)
    db.commit()


@router.get("/exam-prep")
def get_exam_prep_heatmap(db: Session = Depends(get_db)):
    return build_exam_prep_analytics(db)
