"""报告服务 —— 生成饼图数据与推荐标签列表."""

from __future__ import annotations

from feedback_agent.core.models import TagStats


# 颜色调色板
PIE_COLORS = [
    "#FF6B6B", "#FFA07A", "#FFD93D", "#6BCB77",
    "#4D96FF", "#9B59B6", "#1ABC9C", "#E74C3C",
    "#3498DB", "#F39C12", "#2ECC71", "#E91E63",
]


class ReportingService:
    """生成可视化数据和推荐标签."""

    @staticmethod
    def generate_pie_data(
        tag_stats: list[TagStats],
    ) -> list[dict]:
        """生成饼图数据.

        每个扇区：{label_name, error_rate, attempts, color}
        """
        if not tag_stats:
            return []

        # 取 Top N（避免饼图太碎）
        top_tags = tag_stats[:10]
        total_errors = sum(ts.errors for ts in top_tags)

        result: list[dict] = []
        for i, ts in enumerate(top_tags):
            percentage = (ts.errors / total_errors * 100) if total_errors > 0 else 0
            result.append({
                "label_name": ts.tag_name or ts.tag_id,
                "tag_id": ts.tag_id,
                "error_rate": ts.smoothed_error_rate,
                "attempts": ts.attempts,
                "errors": ts.errors,
                "percentage": round(percentage, 1),
                "color": PIE_COLORS[i % len(PIE_COLORS)],
            })

        return result

    @staticmethod
    def generate_recommendations(
        tag_stats: list[TagStats],
        top_n: int = 5,
    ) -> list[dict]:
        """生成推荐下一轮标签列表."""
        recommendations = []
        for ts in tag_stats[:top_n]:
            recommendations.append({
                "tag_id": ts.tag_id,
                "tag_name": ts.tag_name or ts.tag_id,
                "error_rate": ts.smoothed_error_rate,
                "attempts": ts.attempts,
                "priority": "high" if ts.smoothed_error_rate >= 0.5 else "medium",
            })
        return recommendations

    @staticmethod
    def generate_round_summary(
        total: int,
        correct: int,
        passed: bool,
        tag_stats: list[TagStats],
    ) -> dict:
        """生成本轮完整摘要."""
        pie = ReportingService.generate_pie_data(tag_stats)
        recommendations = ReportingService.generate_recommendations(tag_stats)

        return {
            "accuracy": round(correct / total, 4) if total > 0 else 0.0,
            "total_questions": total,
            "correct_count": correct,
            "passed": passed,
            "target_accuracy": 0.85,
            "message": "练习通过！" if passed else "练习失败，请重新来过",
            "pie_data": pie,
            "recommended_tags": recommendations,
        }
