"""Pydantic request and response schemas."""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator
import re


def sanitize_text(value: str) -> str:
    """Strip unsafe script tags while preserving normal technical punctuation."""
    cleaned = re.sub(r"<\s*script[^>]*>.*?<\s*/\s*script\s*>", "", value, flags=re.IGNORECASE | re.DOTALL)
    return cleaned.strip()


# ── Auth ──────────────────────────────────────────────────────────────────────
class UserRegister(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=180)
    usn: Optional[str] = Field(default=None, max_length=32)
    password: str = Field(..., min_length=6, max_length=128)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        return sanitize_text(v)

    @field_validator("email")
    @classmethod
    def clean_email(cls, v: str) -> str:
        v = v.strip().lower()
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("Invalid email address")
        return v


class UserLogin(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    usn: Optional[str] = None
    role: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ── Modules & Topics ──────────────────────────────────────────────────────────
class TopicBase(BaseModel):
    title: str = Field(..., min_length=2, max_length=240)
    summary: str = ""
    key_points: str = ""
    definitions: str = ""
    diagram_key: str = ""
    sort_order: int = 1


class TopicCreate(TopicBase):
    module_id: int


class TopicUpdate(BaseModel):
    title: Optional[str] = None
    summary: Optional[str] = None
    key_points: Optional[str] = None
    definitions: Optional[str] = None
    diagram_key: Optional[str] = None
    sort_order: Optional[int] = None


class TopicOut(TopicBase):
    id: int
    module_id: int

    model_config = {"from_attributes": True}


class NoteOut(BaseModel):
    id: int
    module_id: int
    title: str
    description: str
    kind: str
    file_path: str
    external_url: str
    file_size: int
    sort_order: int
    download_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ModuleBase(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    subtitle: str = ""
    description: str = ""
    hours: int = 8
    sort_order: int = 1


class ModuleUpdate(BaseModel):
    title: Optional[str] = None
    subtitle: Optional[str] = None
    description: Optional[str] = None
    hours: Optional[int] = None
    sort_order: Optional[int] = None


class ModuleOut(ModuleBase):
    id: int
    module_number: int
    updated_at: datetime
    topics: List[TopicOut] = []
    notes: List[NoteOut] = []

    model_config = {"from_attributes": True}


class ReorderItem(BaseModel):
    id: int
    sort_order: int


class ReorderRequest(BaseModel):
    items: List[ReorderItem]


# ── Notes Update ──────────────────────────────────────────────────────────────
class NoteUpdate(BaseModel):
    module_id: Optional[int] = None
    title: Optional[str] = None
    description: Optional[str] = None
    kind: Optional[str] = None
    external_url: Optional[str] = None
    sort_order: Optional[int] = None


# ── Question Papers & Tagged Questions ────────────────────────────────────────
class PaperOut(BaseModel):
    id: int
    title: str
    year: int
    session: str
    scheme: str
    subject_code: str
    file_path: str
    file_size: int
    sort_order: int
    download_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


class PaperUpdate(BaseModel):
    title: Optional[str] = None
    year: Optional[int] = None
    session: Optional[str] = None
    scheme: Optional[str] = None
    subject_code: Optional[str] = None
    sort_order: Optional[int] = None


class QuestionCreate(BaseModel):
    paper_id: Optional[int] = None
    module_id: int
    topic_name: str = Field(..., min_length=2, max_length=200)
    question_text: str = Field(..., min_length=5)
    marks: int = Field(default=10, ge=1, le=100)
    year: int = Field(..., ge=2010, le=2035)
    session: str = "Dec/Jan"
    is_important: bool = False
    answer_hint: str = ""


class QuestionUpdate(BaseModel):
    paper_id: Optional[int] = None
    module_id: Optional[int] = None
    topic_name: Optional[str] = None
    question_text: Optional[str] = None
    marks: Optional[int] = None
    year: Optional[int] = None
    session: Optional[str] = None
    is_important: Optional[bool] = None
    answer_hint: Optional[str] = None


class QuestionOut(BaseModel):
    id: int
    paper_id: Optional[int] = None
    module_id: int
    topic_name: str
    question_text: str
    marks: int
    year: int
    session: str
    is_important: bool
    answer_hint: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Resources & Announcements ─────────────────────────────────────────────────
class ResourceOut(BaseModel):
    id: int
    title: str
    category: str
    author_or_source: str
    description: str
    file_path: str
    external_url: str
    file_size: int
    sort_order: int
    download_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ResourceUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    author_or_source: Optional[str] = None
    description: Optional[str] = None
    external_url: Optional[str] = None
    sort_order: Optional[int] = None


class AnnouncementCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=220)
    body: str = Field(..., min_length=2)
    tag: str = "Notice"
    is_pinned: bool = False


class AnnouncementUpdate(BaseModel):
    title: Optional[str] = None
    body: Optional[str] = None
    tag: Optional[str] = None
    is_pinned: Optional[bool] = None


class AnnouncementOut(BaseModel):
    id: int
    title: str
    body: str
    tag: str
    is_pinned: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Student Interactions ──────────────────────────────────────────────────────
class BookmarkToggle(BaseModel):
    item_type: str = Field(..., pattern="^(note|paper|resource)$")
    item_id: int
    title: str
    url: str = ""


class BookmarkOut(BaseModel):
    id: int
    item_type: str
    item_id: int
    title: str
    url: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ProgressToggle(BaseModel):
    module_id: int
    topic_id: int
    completed: bool = True


class RecentViewCreate(BaseModel):
    item_type: str = Field(..., pattern="^(module|note|paper|resource)$")
    item_id: int
    title: str
    url: str


# ── Assistant ─────────────────────────────────────────────────────────────────
class AssistantAskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=500)


# ── Site Content CMS ──────────────────────────────────────────────────────────
class SiteContentUpdate(BaseModel):
    values: dict[str, str]
