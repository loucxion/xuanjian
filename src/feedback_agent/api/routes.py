"""API 路由 —— 提交轮次、抽取题目、上报遥测."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from feedback_agent.api.schemas import (
    QuestionFilterRequest,
    QuestionFilterResponse,
    QuestionOut,
    RoundSubmitRequest,
    RoundSubmitResponse,
    TelemetryReport,
)
from feedback_agent.core.models import (
    QuestionMeta,
    QuestionRecord,
    TagStats,
    UserAttemptRound,
)
from feedback_agent.services.reporting_service import ReportingService
from feedback_agent.services.selection_service import SelectionService
from feedback_agent.services.stats_service import StatsService

router = APIRouter(prefix="/api/v1", tags=["feedback-agent"])


async def get_session() -> AsyncSession:
    raise NotImplementedError("Session dependency overridden in main.py")


# ── 提交一轮答题结果 ──────────────────────────────
@router.post("/rounds", response_model=RoundSubmitResponse)
async def submit_round(
    body: RoundSubmitRequest,
    session: AsyncSession = Depends(get_session),
) -> RoundSubmitResponse:
    """提交一轮答题结果，返回易错分析和推荐标签."""
    stats_svc = StatsService()
    report_svc = ReportingService()

    # 创建轮次
    now = datetime.now(timezone.utc)
    total = len(body.records)
    correct = sum(1 for r in body.records if r.is_correct)
    accuracy = correct / total if total > 0 else 0.0
    passed = stats_svc.check_pass(total, correct)

    round_record = UserAttemptRound(
        user_id=body.user_id,
        end_ts=now,
        duration_seconds=body.duration_seconds,
        total_questions=total,
        correct_count=correct,
        accuracy=accuracy,
        passed=passed,
    )
    session.add(round_record)
    await session.flush()

    # 创建答题记录
    records: list[QuestionRecord] = []
    for r in body.records:
        rec = QuestionRecord(
            round_id=round_record.id,
            user_id=body.user_id,
            question_id=r.question_id,
            selected_options=r.selected_options,
            is_correct=r.is_correct,
            elapsed_ms=r.elapsed_ms,
            tags=json.dumps(r.tags, ensure_ascii=False),
        )
        session.add(rec)
        records.append(rec)

    await session.flush()

    # 计算标签统计
    tag_stats = stats_svc.compute_tag_stats(records, body.user_id)
    for ts in tag_stats:
        ts.round_id = round_record.id
        session.add(ts)

    # 生成报告
    summary = report_svc.generate_round_summary(total, correct, passed, tag_stats)
    round_record.client_summary = json.dumps(summary, ensure_ascii=False, default=str)

    await session.commit()

    return RoundSubmitResponse(
        round_id=round_record.id,
        total_questions=total,
        correct_count=correct,
        accuracy=accuracy,
        passed=passed,
        message=summary["message"],
        pie_data=summary["pie_data"],
        recommended_tags=summary["recommended_tags"],
    )


# ── 基于标签筛选题目 ──────────────────────────────
@router.get("/questions", response_model=QuestionFilterResponse)
async def filter_questions(
    tags: str | None = None,
    limit: int = 10,
    user_id: str | None = None,
    round_id: str | None = None,
    session: AsyncSession = Depends(get_session),
) -> QuestionFilterResponse:
    """根据标签和优先级筛选题目."""
    tag_list = tags.split(",") if tags else []

    # 查询题库
    result = await session.execute(select(QuestionMeta))
    all_questions = list(result.scalars().all())

    # 获取标签统计（用于优先级）
    tag_stats: list[TagStats] = []
    if round_id:
        stats_result = await session.execute(
            select(TagStats).where(TagStats.round_id == round_id)
        )
        tag_stats = list(stats_result.scalars().all())

    selector = SelectionService()
    selected = selector.select(all_questions, tag_stats, limit=limit)

    return QuestionFilterResponse(
        questions=[
            QuestionOut(
                question_id=q.question_id,
                text=q.text,
                choices=json.loads(q.choices) if q.choices else None,
                difficulty=q.difficulty,
                tags=json.loads(q.tags) if q.tags else [],
                priority_score=selector.score_question(
                    q,
                    {ts.tag_id: ts.smoothed_error_rate for ts in tag_stats},
                    set(t.tag_id for t in tag_stats),
                ),
            )
            for q in selected
        ],
        total=len(selected),
    )


# ── 遥测上报 ──────────────────────────────────────
@router.post("/telemetry/round-summary")
async def report_telemetry(
    body: TelemetryReport,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """上报轮次摘要数据（用于分析和训练）."""
    result = await session.execute(
        select(UserAttemptRound).where(UserAttemptRound.id == body.round_id)
    )
    round_record = result.scalar_one_or_none()
    if round_record is None:
        raise HTTPException(status_code=404, detail="轮次不存在")

    round_record.reported_to_server = True
    await session.commit()

    return {"status": "ok", "round_id": str(body.round_id)}
