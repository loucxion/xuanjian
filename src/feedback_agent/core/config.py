"""应用配置."""

from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass
class FeedbackConfig:
    """易错反馈 Agent 配置."""

    # 目标正确率
    target_accuracy: float = 0.85

    # 贝叶斯平滑参数
    smoothing_alpha: float = 1.0
    smoothing_min_samples: int = 3

    # 全局先验错误率
    global_error_prior: float = 0.2

    # 跨标签合并上限
    max_combined_tags: int = 3

    # 练习时长上限（秒）
    max_practice_duration: int = 5400  # 1.5 小时

    # 重复题目衰减 K
    recent_question_k: int = 5

    # 数据库
    database_url: str = field(
        default_factory=lambda: os.getenv(
            "DATABASE_URL",
            "sqlite+aiosqlite:///feedback_agent.db",
        )
    )


_config: FeedbackConfig | None = None


def get_config() -> FeedbackConfig:
    global _config
    if _config is None:
        _config = FeedbackConfig()
    return _config


def override_config(config: FeedbackConfig) -> None:
    global _config
    _config = config
