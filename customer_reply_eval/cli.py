from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from statistics import mean

from customer_reply_eval.features import extract_features
from customer_reply_eval.io_utils import join_cases, load_auto_replies, load_human_refs, write_json
from customer_reply_eval.llm_judge import llm_judge
from customer_reply_eval.mock_judge import mock_judge
from customer_reply_eval.report_writer import render_report, write_report
from customer_reply_eval.rules import apply_rules
from customer_reply_eval.schema import CaseEvaluation, EvalCase
from customer_reply_eval.scorer import compute_grade, compute_overall_score


def evaluate_case(case: EvalCase, mode: str) -> CaseEvaluation:
    """Evaluate a single case."""
    # Extract features
    features = extract_features(case)

    # Apply rules
    rule_result = apply_rules(case, features)

    # Get judge result (mock or llm)
    if mode == "mock":
        judge_result = mock_judge(case, features, rule_result)
    elif mode == "llm":
        judge_result = llm_judge(case, features)
    else:
        raise ValueError(f"Unsupported mode: {mode}")

    # Compute overall score and grade
    overall_score = compute_overall_score(judge_result.scores)
    grade = compute_grade(
        overall_score=overall_score,
        scores=judge_result.scores,
        labels=judge_result.labels,
        risk_flags=judge_result.risk_flags,
        features=features,
    )

    return CaseEvaluation(
        id=case.id,
        user_question=case.user_question,
        auto_reply=case.auto_reply,
        human_reference=case.human_reference,
        annotator_notes=case.annotator_notes,
        features=features,
        scores=judge_result.scores,
        overall_score=overall_score,
        grade=grade,
        labels=judge_result.labels,
        risk_flags=judge_result.risk_flags,
        evidence=judge_result.evidence,
        recommendation=judge_result.recommendation,
    )


def summarize_evaluations(evaluations: list[CaseEvaluation]) -> dict:
    """Compute summary statistics."""
    if not evaluations:
        return {
            "case_count": 0,
            "overall_avg": 0.0,
            "metric_avg": {},
            "grade_distribution": {},
            "label_distribution": {},
            "risk_count": 0,
        }

    grade_counts = Counter(e.grade for e in evaluations)
    label_counts = Counter(label for e in evaluations for label in e.labels)

    return {
        "case_count": len(evaluations),
        "overall_avg": round(mean(e.overall_score for e in evaluations), 1),
        "metric_avg": {
            "accuracy": round(mean(e.scores.accuracy for e in evaluations), 2),
            "usefulness": round(mean(e.scores.usefulness for e in evaluations), 2),
            "tone": round(mean(e.scores.tone for e in evaluations), 2),
            "groundedness": round(mean(e.scores.groundedness for e in evaluations), 2),
        },
        "grade_distribution": dict(grade_counts),
        "label_distribution": dict(label_counts.most_common()),
        "risk_count": sum(1 for e in evaluations if e.risk_flags),
    }


def run_pipeline(
    mode: str,
    auto_replies_path: str | Path,
    human_ref_path: str | Path,
    output_dir: str | Path,
) -> dict:
    """Run the full evaluation pipeline."""
    # Load and join data
    auto_replies = load_auto_replies(auto_replies_path)
    human_refs = load_human_refs(human_ref_path)
    cases = join_cases(auto_replies, human_refs)

    # Evaluate all cases
    evaluations = []
    for idx, case in enumerate(cases, 1):
        print(f"正在评估 {idx}/{len(cases)}: {case.id}", end=" ... ")
        try:
            result = evaluate_case(case, mode)
            evaluations.append(result)
            print("完成")

            # Add delay between LLM requests to avoid rate limiting
            if mode == "llm" and idx < len(cases):
                import time
                time.sleep(5)  # Wait 5 seconds between requests
        except Exception as e:
            print(f"失败: {e}")
            raise

    # Compute summary
    summary = summarize_evaluations(evaluations)

    # Prepare output
    run_id = f"{datetime.now().strftime('%Y-%m-%dT%H-%M-%S')}_{mode}"
    case_dicts = [asdict(e) for e in evaluations]

    result = {
        "run_id": run_id,
        "mode": mode,
        "summary": summary,
        "cases": case_dicts,
    }

    # Write outputs (add mode prefix to avoid overwriting)
    output_dir = Path(output_dir)
    write_json(output_dir / f"evaluation_results_{mode}.json", result)

    report = render_report(mode=mode, summary=summary, cases=case_dicts)
    write_report(output_dir / f"evaluation_report_{mode}.md", report)

    return result


def main() -> None:
    """CLI entry point."""
    import sys
    import io

    # Fix Windows console encoding
    if sys.platform == 'win32':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    parser = argparse.ArgumentParser(description="Evaluate customer service auto replies.")
    parser.add_argument("--mode", choices=["mock", "llm"], default="mock", help="Judge mode")
    parser.add_argument("--auto-replies", default="task3_auto_replies.json", help="Auto replies JSON file")
    parser.add_argument("--human-ref", default="task3_human_ref.json", help="Human reference JSON file")
    parser.add_argument("--output-dir", default="outputs", help="Output directory")

    args = parser.parse_args()

    print("=" * 70)
    print("客服自动回复质量评估流水线")
    print("=" * 70)
    print(f"模式: {args.mode}")
    print(f"输入: {args.auto_replies} + {args.human_ref}")
    print(f"输出: {args.output_dir}/")
    print("-" * 70)

    result = run_pipeline(args.mode, args.auto_replies, args.human_ref, args.output_dir)
    summary = result['summary']

    print("\n" + "=" * 70)
    print("评估完成")
    print("=" * 70)
    print(f"样本数量: {summary['case_count']}")
    print(f"总体平均分: {summary['overall_avg']} / 100")
    print(f"高风险 Case: {summary['risk_count']}")
    print()

    print("各指标平均分 (满分 5.0):")
    for metric, score in summary['metric_avg'].items():
        bar_len = int(score * 10)
        bar = "[" + "#" * bar_len + " " * (50 - bar_len) + "]"
        print(f"  {metric:15s}: {score:.2f} {bar}")
    print()

    print("等级分布:")
    total = summary['case_count']
    for grade in ['A', 'B', 'C', 'D']:
        count = summary['grade_distribution'].get(grade, 0)
        pct = count / total * 100 if total > 0 else 0
        bar_len = int(pct / 2)
        bar = "[" + "#" * bar_len + " " * (50 - bar_len) + "]"
        print(f"  {grade}: {count:2d} ({pct:5.1f}%) {bar}")
    print()

    print("常见问题 (TOP 5):")
    for idx, (label, count) in enumerate(list(summary['label_distribution'].items())[:5], 1):
        print(f"  {idx}. {label}: {count}")
    print()

    print("输出文件:")
    print(f"  - {Path(args.output_dir) / f'evaluation_results_{args.mode}.json'}")
    print(f"  - {Path(args.output_dir) / f'evaluation_report_{args.mode}.md'}")
    print("=" * 70)


if __name__ == "__main__":
    main()
