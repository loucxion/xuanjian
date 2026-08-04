"""统计服务单元测试 —— 验证贝叶斯平滑、通过判定."""

import json

from feedback_agent.core.models import QuestionRecord
from feedback_agent.services.stats_service import StatsService


def _make_record(question_id: str, tags: list[str], is_correct: bool) -> QuestionRecord:
    return QuestionRecord(
        user_id="test_user",
        question_id=question_id,
        is_correct=is_correct,
        tags=json.dumps(tags),
    )


class TestStatsService:
    """统计服务测试."""

    def test_empty_records(self):
        """空记录应返回空统计."""
        svc = StatsService()
        stats = svc.compute_tag_stats([], "test_user")
        assert stats == []

    def test_single_tag_all_correct(self):
        """全部正确 → error_rate = 0."""
        records = [
            _make_record("q1", ["math"], True),
            _make_record("q2", ["math"], True),
            _make_record("q3", ["math"], True),
        ]
        svc = StatsService()
        stats = svc.compute_tag_stats(records, "test_user")
        assert len(stats) == 1
        assert stats[0].tag_id == "math"
        assert stats[0].error_rate == 0.0
        assert stats[0].smoothed_error_rate == 0.0

    def test_single_tag_all_wrong(self):
        """全部错误 → error_rate = 1.0."""
        records = [
            _make_record("q1", ["math"], False),
            _make_record("q2", ["math"], False),
            _make_record("q3", ["math"], False),
        ]
        svc = StatsService()
        stats = svc.compute_tag_stats(records, "test_user")
        assert stats[0].error_rate == 1.0

    def test_multiple_tags(self):
        """多标签分别统计."""
        records = [
            _make_record("q1", ["math", "logic"], True),
            _make_record("q2", ["math"], False),
            _make_record("q3", ["logic"], False),
            _make_record("q4", ["memory"], True),
        ]
        svc = StatsService()
        stats = svc.compute_tag_stats(records, "test_user")

        tag_map = {s.tag_id: s for s in stats}
        assert tag_map["math"].attempts == 2
        assert tag_map["math"].errors == 1
        assert tag_map["math"].error_rate == 0.5

        assert tag_map["logic"].attempts == 2
        assert tag_map["logic"].errors == 1

        assert tag_map["memory"].attempts == 1
        assert tag_map["memory"].errors == 0

    def test_bayesian_smoothing_low_sample(self):
        """小样本应使用贝叶斯平滑."""
        records = [
            _make_record("q1", ["new_tag"], False),
        ]
        svc = StatsService()
        stats = svc.compute_tag_stats(records, "test_user")

        # attempts=1 < min_samples=3 → 平滑
        # smoothed = (1 + 1 * 0.2) / (1 + 1) = 0.6
        assert stats[0].smoothed_error_rate == 0.6

    def test_sorted_by_error_rate_desc(self):
        """统计结果按平滑错误率降序."""
        records = [
            _make_record("q1", ["hard"], False),
            _make_record("q2", ["hard"], False),
            _make_record("q3", ["hard"], False),
            _make_record("q4", ["easy"], True),
            _make_record("q5", ["easy"], True),
            _make_record("q6", ["easy"], True),
        ]
        svc = StatsService()
        stats = svc.compute_tag_stats(records, "test_user")
        assert stats[0].smoothed_error_rate > stats[1].smoothed_error_rate

    def test_check_pass_above_threshold(self):
        """达到 85% 应通过."""
        svc = StatsService()
        assert svc.check_pass(100, 85) is True

    def test_check_pass_below_threshold(self):
        """低于 85% 不应通过."""
        svc = StatsService()
        assert svc.check_pass(100, 84) is False

    def test_check_pass_exact_threshold(self):
        """恰好 85% 应通过."""
        svc = StatsService()
        assert svc.check_pass(20, 17) is True  # 17/20 = 0.85
