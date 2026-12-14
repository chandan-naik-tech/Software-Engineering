"""SQLAlchemy ORM models matching the Neon PostgreSQL schema."""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from backend.db.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(180), nullable=False, unique=True, index=True)
    usn = Column(String(32), nullable=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="student")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class Module(Base):
    __tablename__ = "modules"

    id = Column(Integer, primary_key=True, index=True)
    module_number = Column(Integer, nullable=False, unique=True)
    title = Column(String(200), nullable=False)
    subtitle = Column(String(260), nullable=False, default="")
    description = Column(Text, nullable=False, default="")
    hours = Column(Integer, nullable=False, default=8)
    sort_order = Column(Integer, nullable=False, default=1)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    topics = relationship("Topic", back_populates="module", cascade="all, delete-orphan", order_by="Topic.sort_order")
    notes = relationship("Note", back_populates="module", cascade="all, delete-orphan", order_by="Note.sort_order")
    questions = relationship("Question", back_populates="module", cascade="all, delete-orphan")


class Topic(Base):
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, index=True)
    module_id = Column(Integer, ForeignKey("modules.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(240), nullable=False)
    summary = Column(Text, nullable=False, default="")
    key_points = Column(Text, nullable=False, default="")
    definitions = Column(Text, nullable=False, default="")
    diagram_key = Column(String(80), nullable=False, default="")
    sort_order = Column(Integer, nullable=False, default=1)

    module = relationship("Module", back_populates="topics")


class Note(Base):
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    module_id = Column(Integer, ForeignKey("modules.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(240), nullable=False)
    description = Column(Text, nullable=False, default="")
    kind = Column(String(32), nullable=False, default="pdf")  # pdf, ppt, docx, image, link, video
    file_path = Column(String(500), nullable=False, default="")
    external_url = Column(String(600), nullable=False, default="")
    file_size = Column(Integer, nullable=False, default=0)
    sort_order = Column(Integer, nullable=False, default=1)
    download_count = Column(Integer, nullable=False, default=0)
    uploaded_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    module = relationship("Module", back_populates="notes")


class QuestionPaper(Base):
    __tablename__ = "question_papers"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(240), nullable=False)
    year = Column(Integer, nullable=False, index=True)
    session = Column(String(40), nullable=False)  # Dec/Jan, June/July
    scheme = Column(String(40), nullable=False)   # 2022 Scheme, 2021 Scheme, 2018 Scheme
    subject_code = Column(String(30), nullable=False, default="BCS501")
    file_path = Column(String(500), nullable=False, default="")
    file_size = Column(Integer, nullable=False, default=0)
    sort_order = Column(Integer, nullable=False, default=1)
    download_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    questions = relationship("Question", back_populates="paper")


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    paper_id = Column(Integer, ForeignKey("question_papers.id", ondelete="SET NULL"), nullable=True)
    module_id = Column(Integer, ForeignKey("modules.id", ondelete="CASCADE"), nullable=False, index=True)
    topic_name = Column(String(200), nullable=False, index=True)
    question_text = Column(Text, nullable=False)
    marks = Column(Integer, nullable=False, default=10)
    year = Column(Integer, nullable=False)
    session = Column(String(40), nullable=False, default="Dec/Jan")
    is_important = Column(Boolean, nullable=False, default=False)
    answer_hint = Column(Text, nullable=False, default="")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    module = relationship("Module", back_populates="questions")
    paper = relationship("QuestionPaper", back_populates="questions")


class Resource(Base):
    __tablename__ = "resources"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(240), nullable=False)
    category = Column(String(60), nullable=False, index=True)  # syllabus, textbook, reference, lab, assignment, link
    author_or_source = Column(String(200), nullable=False, default="")
    description = Column(Text, nullable=False, default="")
    file_path = Column(String(500), nullable=False, default="")
    external_url = Column(String(600), nullable=False, default="")
    file_size = Column(Integer, nullable=False, default=0)
    sort_order = Column(Integer, nullable=False, default=1)
    download_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class Announcement(Base):
    __tablename__ = "announcements"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(220), nullable=False)
    body = Column(Text, nullable=False)
    tag = Column(String(40), nullable=False, default="Notice")
    is_pinned = Column(Boolean, nullable=False, default=False)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class Bookmark(Base):
    __tablename__ = "bookmarks"
    __table_args__ = (UniqueConstraint("user_id", "item_type", "item_id", name="uq_bookmark_user_item"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    item_type = Column(String(32), nullable=False)
    item_id = Column(Integer, nullable=False)
    title = Column(String(240), nullable=False)
    url = Column(String(500), nullable=False, default="")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class Progress(Base):
    __tablename__ = "progress"
    __table_args__ = (UniqueConstraint("user_id", "topic_id", name="uq_progress_user_topic"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    module_id = Column(Integer, ForeignKey("modules.id", ondelete="CASCADE"), nullable=False)
    topic_id = Column(Integer, ForeignKey("topics.id", ondelete="CASCADE"), nullable=False)
    completed = Column(Boolean, nullable=False, default=True)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class DownloadLog(Base):
    __tablename__ = "downloads_log"

    id = Column(Integer, primary_key=True, index=True)
    item_type = Column(String(32), nullable=False)
    item_id = Column(Integer, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    ip_address = Column(String(64), nullable=False, default="")
    downloaded_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class RecentView(Base):
    __tablename__ = "recent_views"
    __table_args__ = (UniqueConstraint("user_id", "item_type", "item_id", name="uq_recent_user_item"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    item_type = Column(String(32), nullable=False)
    item_id = Column(Integer, nullable=False)
    title = Column(String(240), nullable=False)
    url = Column(String(500), nullable=False)
    viewed_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class SiteSetting(Base):
    __tablename__ = "site_settings"

    key = Column(String(120), primary_key=True)
    value = Column(Text, nullable=False, default="")
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class StoredFile(Base):
    __tablename__ = "stored_files"

    web_path = Column(String(500), primary_key=True)
    filename = Column(String(260), nullable=False)
    content_type = Column(String(140), nullable=False, default="application/octet-stream")
    data = Column(LargeBinary, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
