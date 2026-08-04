"""抽题服务单元测试."""

import json

from feedback_agent.core.models import QuestionMeta, TagStats
from feedback_agent.services.selection_service import SelectionService


def _make_question(qid: str, tags: list[str], attempts: int = 0) -> QuestionMeta:
    return QuestionMeta(
        question_id=qid,
        tags=json.dumps(tags),
        attempts_total=attempts,
    )


def _make_tag_stat(tag_id: str, attempts: int, errors: int, smoothed: float) -> TagStats:
    return TagStats(
        user_id="u1",
        tag_id=tag_id,
        attempts=attempts,
        errors=errors,
        smoothed_error_rate=smoothed,
    )


class TestSelectionService:
    """抽题服务测试."""

    def test_score_question_perfect_match(self):
        """完全匹配目标标签的题应有较高分."""
        tag_error_rates = {"math": 0.8, "logic": 0.3}
        q = _make_question("q1", ["math"])
        svc = SelectionService()
        score = svc.score_question(q, tag_error_rates, {"math", "logic"})
        # relevance = 1/2 = 0.5, easy_score = 0.8
        # priority = 0.5 * 0.8 / 1 = 0.4
        assert score == 0.4

    def test_score_question_no_match(self):
        """不匹配任何标签 → 0 分."""
        tag_error_rates = {"math": 0.8}
        q = _make_question("q2", ["history"])
        svc = SelectionService()
        score = svc.score_question(q, tag_error_rates, {"math"})
        assert score == 0.0

    def test_score_question_decay_by_attempts(self):
        """被做过多次的题目优先级降低."""
        tag_error_rates = {"math": 0.8}
        q_new = _make_question("q_new", ["math"], attempts=0)
        q_old = _make_question("q_old", ["math"], attempts=100)

        svc = SelectionService()
        score_new = svc.score_question(q_new, tag_error_rates, {"math"})
        score_old = svc.score_question(q_old, tag_error_rates, {"math"})

        assert score_new > score_old

    def test_select_respects_limit(self):
        """返回题目数不超过 limit."""
        questions = [_make_question(f"q{i}", ["math"]) for i in range(20)]
        tag_stats = [_make_tag_stat("math", 10, 8, 0.8)]

        svc = SelectionService()
        result = svc.select(questions, tag_stats, limit=5)
        assert len(result) == 5

    def test_select_sorts_by_priority(self):
        """高优先级题在前."""
        tag_stats = [_make_tag_stat("hard", 10, 9, 0.9), _make_tag_stat("easy", 10, 1, 0.1)]
        questions = [
            _make_question("q_hard", ["hard"]),
            _make_question("q_easy", ["easy"]),
        ]

        svc = SelectionService()
        result = svc.select(questions, tag_stats, limit=2)

        # 高错误标签题在前
        assert result[0].question_id == "q_hard"

    def test_empty_tag_stats_falls_back_to_random(self):
        """无标签统计时随机抽题."""
        questions = [_make_question(f"q{i}", ["math"]) for i in range(5)]
        svc = SelectionService()
        result = svc.select(questions, [], limit=3)
        assert len(result) == 3
