"""ORM 模型 —— 答题轮次、题目记录、标签统计、题库元数据."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


# ── 答题轮次 ──────────────────────────────────────
class UserAttemptRound(Base):
    """用户一轮答题记录."""

    __tablename__ = "user_attempt_rounds"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)

    start_ts: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    end_ts: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)

    total_questions: Mapped[int] = mapped_column(Integer, default=0)
    correct_count: Mapped[int] = mapped_column(Integer, default=0)
    accuracy: Mapped[float] = mapped_column(Float, default=0.0)
    passed: Mapped[bool] = mapped_column(Boolean, default=False)

    reported_to_server: Mapped[bool] = mapped_column(Boolean, default=False)
    client_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    records: Mapped[list["QuestionRecord"]] = relationship(
        back_populates="round", cascade="all, delete-orphan"
    )
    tag_stats: Mapped[list["TagStats"]] = relationship(
        back_populates="round", cascade="all, delete-orphan"
    )


# ── 单题答题记录 ──────────────────────────────────
class QuestionRecord(Base):
    """单道题的答题记录."""

    __tablename__ = "question_records"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    round_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user_attempt_rounds.id"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(String(128), nullable=False)
    question_id: Mapped[str] = mapped_column(String(128), nullable=False)

    selected_options: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False)
    elapsed_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    tags: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON 数组

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    round: Mapped["UserAttemptRound"] = relationship(back_populates="records")


# ── 标签统计（每轮/每用户） ────────────────────────
class TagStats(Base):
    """本轮标签级别的统计数据."""

    __tablename__ = "tag_stats"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    round_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user_attempt_rounds.id"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(String(128), nullable=False)
    tag_id: Mapped[str] = mapped_column(String(128), nullable=False)
    tag_name: Mapped[str] = mapped_column(String(256), default="")

    attempts: Mapped[int] = mapped_column(Integer, default=0)
    errors: Mapped[int] = mapped_column(Integer, default=0)
    error_rate: Mapped[float] = mapped_column(Float, default=0.0)
    smoothed_error_rate: Mapped[float] = mapped_column(Float, default=0.0)

    round: Mapped["UserAttemptRound"] = relationship(back_populates="tag_stats")


# ── 题库元数据 ────────────────────────────────────
class QuestionMeta(Base):
    """题库题目元数据."""

    __tablename__ = "question_meta"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    question_id: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)

    tags: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON 数组
    difficulty: Mapped[str | None] = mapped_column(String(32), nullable=True)
    text: Mapped[str | None] = mapped_column(Text, nullable=True)
    choices: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON
    answer: Mapped[str | None] = mapped_column(Text, nullable=True)

    attempts_total: Mapped[int] = mapped_column(Integer, default=0)
