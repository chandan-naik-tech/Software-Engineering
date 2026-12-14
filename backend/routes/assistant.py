""""Ask the Notes" Smart Assistant route."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.schemas.schemas import AssistantAskRequest
from backend.services.assistant_service import answer_student_question

router = APIRouter(prefix="/api/assistant", tags=["Ask the Notes"])


@router.post("/ask")
async def ask_notes(payload: AssistantAskRequest, db: Session = Depends(get_db)):
    return await answer_student_question(db, payload.question)
