from __future__ import annotations

from pathlib import Path
from typing import Any


def render_report(mode: str, summary: dict[str, Any], cases: list[dict[str, Any]]) -> str:
    """Render evaluation results as a Markdown report."""
    lines: list[str] = []

    # Title and overview
    lines.append("# 客服自动回复质量评估报告")
    lines.append("")
    lines.append("## 评估概览")
    lines.append("")
    lines.append(f"- 运行模式：`{mode}`")
    lines.append(f"- 样本数量：{summary['case_count']}")
    lines.append(f"- 总体平均分：{summary['overall_avg']}")
    lines.append(f"- 高风险 Case 数：{summary['risk_count']}")
    lines.append("")

    # Metric averages
    lines.append("## 各指标平均分")
    lines.append("")
    lines.append("| 指标 | 平均分 |")
    lines.append("|---|---:|")
    for name, value in summary["metric_avg"].items():
        lines.append(f"| {name} | {value} |")
    lines.append("")

    # Grade distribution
    lines.append("## A/B/C/D 等级分布")
    lines.append("")
    lines.append("| 等级 | 数量 |")
    lines.append("|---|---:|")
    for grade in ["A", "B", "C", "D"]:
        lines.append(f"| {grade} | {summary['grade_distribution'].get(grade, 0)} |")
    lines.append("")

    # Label distribution
    lines.append("## 常见问题类型分布")
    lines.append("")
    lines.append("| 标签 | 数量 |")
    lines.append("|---|---:|")
    for label, count in summary["label_distribution"].items():
        lines.append(f"| {label} | {count} |")
    lines.append("")

    # Low quality cases
    low_quality = [item for item in cases if item["grade"] in {"C", "D"}]
    lines.append("## 低质量 Case")
    lines.append("")
    if low_quality:
        lines.append("| Case | 分数 | 等级 | 标签 | 建议 |")
        lines.append("|---|---:|---|---|---|")
        for item in low_quality[:10]:
            labels_str = "、".join(item["labels"][:3])
            rec_str = item["recommendation"][:50]
            lines.append(
                f"| {item['id']} | {item['overall_score']} | {item['grade']} | "
                f"{labels_str} | {rec_str}... |"
            )
    else:
        lines.append("本批次无低质量 Case。")
    lines.append("")

    # High risk cases
    high_risk = [item for item in cases if item["risk_flags"]]
    lines.append("## 高风险 Case")
    lines.append("")
    if high_risk:
        lines.append("| Case | 风险 | 证据 |")
        lines.append("|---|---|---|")
        for item in high_risk[:10]:
            risks_str = "、".join(item["risk_flags"])
            evidence_str = "；".join(item["evidence"][:2])[:80]
            lines.append(f"| {item['id']} | {risks_str} | {evidence_str}... |")
    else:
        lines.append("本批次未识别到高风险 Case。")
    lines.append("")

    # Case examples
    lines.append("## 典型 Case 分析")
    lines.append("")
    sorted_cases = sorted(cases, key=lambda x: x["overall_score"])
    for item in sorted_cases[:5]:
        lines.append(f"### {item['id']}：{item['grade']} 级 / {item['overall_score']} 分")
        lines.append("")
        lines.append(f"**用户问题**：{item['user_question']}")
        lines.append("")
        lines.append(f"**自动回复**：{item['auto_reply']}")
        lines.append("")
        lines.append(f"**人工参考**：{item['human_reference']}")
        lines.append("")
        lines.append(f"**主要标签**：{'、'.join(item['labels'])}")
        lines.append("")
        lines.append(f"**判断证据**：{'；'.join(item['evidence'])}")
        lines.append("")
        lines.append(f"**改进建议**：{item['recommendation']}")
        lines.append("")

    # Limitations
    lines.append("## 局限性")
    lines.append("")
    lines.append("- 人工参考回复不是唯一正确答案，评分更适合做质量监控和问题发现。")
    lines.append("- 样本数量较少，不能直接代表所有客服场景。")
    lines.append("- 当前缺少真实知识库、订单、物流和账号系统，查询类问题只能通过规则模拟。")
    lines.append("- 语气和有用性存在主观性，真实生产环境需要人工抽检校准。")
    lines.append("- 单轮对话缺少页面状态和历史上下文。")
    lines.append("")

    return "\n".join(lines)


def write_report(path: str | Path, report: str) -> None:
    """Write report to file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report, encoding="utf-8")
