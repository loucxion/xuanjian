"""Pydantic Schema."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


# ── 答题记录提交 ──────────────────────────────────
class QuestionRecordIn(BaseModel):
    question_id: str
    selected_options: str | None = None
    is_correct: bool
    elapsed_ms: int | None = None
    tags: list[str] = Field(default_factory=list)


class RoundSubmitRequest(BaseModel):
    user_id: str
    records: list[QuestionRecordIn]
    duration_seconds: float | None = None


class RoundSubmitResponse(BaseModel):
    round_id: uuid.UUID
    total_questions: int
    correct_count: int
    accuracy: float
    passed: bool
    message: str
    pie_data: list[dict]
    recommended_tags: list[dict]


# ── 题目筛选 ──────────────────────────────────────
class QuestionFilterRequest(BaseModel):
    user_id: str
    round_id: uuid.UUID | None = None
    tags: list[str] = Field(default_factory=list)
    limit: int = Field(default=10, ge=1, le=50)
    exclude_recent_k: int = Field(default=5)


class QuestionOut(BaseModel):
    question_id: str
    text: str | None = None
    choices: list | None = None
    difficulty: str | None = None
    tags: list[str] = Field(default_factory=list)
    priority_score: float | None = None

    model_config = {"from_attributes": True}


class QuestionFilterResponse(BaseModel):
    questions: list[QuestionOut]
    total: int


# ── 遥测上报 ──────────────────────────────────────
class TelemetryReport(BaseModel):
    round_id: uuid.UUID
    user_id: str
    pie_data: list[dict]
    recommended_tags: list[dict]
    accuracy: float
    passed: bool
