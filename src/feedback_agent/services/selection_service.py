"""抽题服务 —— 基于标签错误率与相关性优先级抽题."""

from __future__ import annotations

import math
import random
from collections import defaultdict

from feedback_agent.core.config import FeedbackConfig, get_config
from feedback_agent.core.models import QuestionMeta, TagStats


class SelectionService:
    """按"高错误 × 高相关"优先级筛选题目.

    算法（对应设计文档）：
    1. 计算每个 tag 的 smoothed_error_rate
    2. 对题库每题计算：
       - relevance = weighted_overlap(question.tags, target_tags)
       - easy_score = max(error_rate for t in question.tags ∩ tags_seen)
       - priority = relevance * easy_score / sqrt(attempts + 1)
    3. 按 priority 降序抽题，过滤最近 K 次出现
    """

    def __init__(self, config: FeedbackConfig | None = None) -> None:
        self.config = config or get_config()

    def score_question(
        self,
        question: QuestionMeta,
        tag_error_rates: dict[str, float],
        target_tags: set[str],
    ) -> float:
        """计算题目优先级分数."""
        q_tags = set(self._parse_tags(question.tags))
        relevance = self._weighted_overlap(q_tags, target_tags)

        overlap = [tag_error_rates[t] for t in q_tags if t in tag_error_rates]
        easy_score = max(overlap) if overlap else 0.0

        return relevance * easy_score / math.sqrt(question.attempts_total + 1)

    def select(
        self,
        questions: list[QuestionMeta],
        tag_stats: list[TagStats],
        recent_question_ids: list[str] | None = None,
        limit: int = 10,
        max_combined_tags: int | None = None,
    ) -> list[QuestionMeta]:
        """从题库中选取最优题目."""
        max_tags = max_combined_tags or self.config.max_combined_tags
        recent = set(recent_question_ids or [])

        # 构建错误率映射
        tag_error_rates: dict[str, float] = {
            ts.tag_id: ts.smoothed_error_rate for ts in tag_stats
        }
        target_tags = set(tag_error_rates.keys())

        if not target_tags:
            # 冷启动：随机抽题
            available = [q for q in questions if q.question_id not in recent]
            return random.sample(available, min(limit, len(available)))

        # 评分排序
        scored: list[tuple[float, QuestionMeta]] = []
        for q in questions:
            if q.question_id in recent:
                continue
            score = self.score_question(q, tag_error_rates, target_tags)
            scored.append((score, q))

        scored.sort(key=lambda x: x[0], reverse=True)

        # 按优先级取题，优先跨标签题（最多合并 max_combined_tags 个标签）
        selected: list[QuestionMeta] = []
        for _, q in scored:
            if len(selected) >= limit:
                break
            selected.append(q)

        return selected

    def _weighted_overlap(self, q_tags: set[str], target_tags: set[str]) -> float:
        """加权标签重叠度（Jaccard 变体）."""
        if not q_tags or not target_tags:
            return 0.0
        intersection = q_tags & target_tags
        union = q_tags | target_tags
        return len(intersection) / len(union) if union else 0.0

    def _parse_tags(self, tags_raw: str | None) -> list[str]:
        if not tags_raw:
            return []
        import json
        try:
            return json.loads(tags_raw)
        except (json.JSONDecodeError, TypeError):
            return []
