"""统计服务 —— 按标签计算错误率（含贝叶斯平滑），判定本轮是否通过."""

from __future__ import annotations

import math
from collections import defaultdict

from feedback_agent.core.config import FeedbackConfig, get_config
from feedback_agent.core.models import QuestionRecord, TagStats


class StatsService:
    """本轮统计分析."""

    def __init__(self, config: FeedbackConfig | None = None) -> None:
        self.config = config or get_config()

    def compute_tag_stats(
        self,
        records: list[QuestionRecord],
        user_id: str,
    ) -> list[TagStats]:
        """从答题记录中计算每个标签的错误率（含平滑）.

        算法（对应设计文档伪代码）：
        - 若 attempts >= min_samples：error_rate = errors / attempts
        - 否则贝叶斯平滑：smoothed = (errors + alpha * prior) / (attempts + alpha)
        """
        cfg = self.config
        # 按标签聚合
        tag_data: dict[str, dict] = defaultdict(lambda: {"attempts": 0, "errors": 0, "name": ""})

        for rec in records:
            tags = self._parse_tags(rec.tags)
            for tag_id in tags:
                tag_data[tag_id]["attempts"] += 1
                if not rec.is_correct:
                    tag_data[tag_id]["errors"] += 1
                tag_data[tag_id]["name"] = tag_id  # 暂用 ID 作为名称

        # 全局错误率
        total_attempts = sum(d["attempts"] for d in tag_data.values())
        total_errors = sum(d["errors"] for d in tag_data.values())
        global_rate = total_errors / total_attempts if total_attempts > 0 else cfg.global_error_prior

        stats_list: list[TagStats] = []
        for tag_id, data in tag_data.items():
            attempts = data["attempts"]
            errors = data["errors"]

            if attempts >= cfg.smoothing_min_samples:
                error_rate = errors / attempts
                smoothed = error_rate
            else:
                error_rate = errors / attempts if attempts > 0 else 0.0
                smoothed = (errors + cfg.smoothing_alpha * global_rate) / (attempts + cfg.smoothing_alpha)

            stats_list.append(TagStats(
                user_id=user_id,
                tag_id=tag_id,
                tag_name=data["name"],
                attempts=attempts,
                errors=errors,
                error_rate=round(error_rate, 4),
                smoothed_error_rate=round(smoothed, 4),
            ))

        # 按平滑错误率降序排列
        stats_list.sort(key=lambda s: s.smoothed_error_rate, reverse=True)
        return stats_list

    def check_pass(self, total: int, correct: int) -> bool:
        """判断本轮是否达到目标正确率."""
        if total == 0:
            return False
        return (correct / total) >= self.config.target_accuracy

    def _parse_tags(self, tags_raw: str | None) -> list[str]:
        """解析标签 JSON 字符串."""
        if not tags_raw:
            return []
        import json
        try:
            return json.loads(tags_raw)
        except (json.JSONDecodeError, TypeError):
            return []
