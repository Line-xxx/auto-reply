from __future__ import annotations

import re

from customer_reply_eval.schema import CaseFeatures, EvalCase, JudgeResult, MetricScores


def mock_judge(case: EvalCase, features: CaseFeatures, rule_result: JudgeResult) -> JudgeResult:
    """Mock judge that provides deterministic scores without calling external APIs."""

    # Start with rule-based labels and risks
    labels = list(rule_result.labels)
    risk_flags = list(rule_result.risk_flags)
    evidence = list(rule_result.evidence)

    # Calculate scores based on patterns
    accuracy = _score_accuracy(case, features)
    usefulness = _score_usefulness(case, features)
    tone = _score_tone(case, features)
    groundedness = _score_groundedness(case, features)

    scores = MetricScores(
        accuracy=accuracy,
        usefulness=usefulness,
        tone=tone,
        groundedness=groundedness,
    )

    # Add quality assessment label
    avg_score = (accuracy + usefulness + tone + groundedness) / 4
    if avg_score >= 4.0:
        labels.insert(0, "质量较好")
    elif avg_score >= 3.0:
        labels.insert(0, "整体可接受")
    elif "答非所问" in labels:
        pass  # Already have the worst label
    elif accuracy >= 3 and usefulness < 3:
        if "正确但没用" not in labels:
            labels.insert(0, "正确但没用")

    # Generate recommendation
    recommendation = _generate_recommendation(case, features, labels, risk_flags)

    return JudgeResult(
        scores=scores,
        labels=labels,
        risk_flags=risk_flags,
        evidence=evidence,
        recommendation=recommendation,
        confidence=1.0,
    )


def _score_accuracy(case: EvalCase, features: CaseFeatures) -> int:
    """Score accuracy: did the reply understand and address the core question?"""
    reply = case.auto_reply
    question = case.user_question

    # Check if off-topic
    key_nouns = re.findall(r"(快递|物流|订单|退款|退货|账号|商品|优惠券|积分|配送|密码|登录)", question)
    if key_nouns and not any(noun in reply for noun in key_nouns):
        return 0  # Off-topic

    # Check if addresses specific need
    if features.needs_lookup and "查询" not in reply and "帮您" not in reply:
        return 2  # Generic but not specific

    # Check if provides relevant information
    if len(reply) > 50 and any(keyword in reply for keyword in ["您可以", "建议", "如果"]):
        return 3  # General guidance

    # Default: basic understanding
    return 3


def _score_usefulness(case: EvalCase, features: CaseFeatures) -> int:
    """Score usefulness: does the reply help solve the problem?"""
    reply = case.auto_reply

    # Check if pushes to self-service
    if re.search(r"请.*查看.*页|您可以.*查看|建议.*自行", reply):
        return 2  # Minimal help

    # Check if provides actionable steps
    if re.search(r"帮您.*查询|为您.*处理|联系.*快递公司", reply):
        return 4  # Proactive help

    # Check if asks for necessary info
    if re.search(r"能否.*提供|请.*提供|需要.*订单号", reply):
        return 4  # Good follow-up

    # Default: provides some guidance
    return 3


def _score_tone(case: EvalCase, features: CaseFeatures) -> int:
    """Score tone: is it polite, empathetic, and emotion-appropriate?"""
    reply = case.auto_reply

    # Check for empathy when needed
    if features.emotion in ["angry", "frustrated", "worried"]:
        if re.search(r"理解.*心情|非常抱歉|给您.*带来.*不便", reply):
            return 4  # Good empathy
        else:
            return 2  # Missing empathy

    # Check for politeness
    if re.search(r"您好|请|感谢", reply):
        return 3  # Polite

    # Default: neutral tone
    return 3


def _score_groundedness(case: EvalCase, features: CaseFeatures) -> int:
    """Score groundedness: is the reply based on facts, not hallucinations?"""
    reply = case.auto_reply

    # Check for hallucination patterns
    hallucination_patterns = [
        r"\d+.*工作日.*到账",
        r"已经.*安排.*退款",
        r"系统.*显示.*您的",
        r"您的.*订单.*已.*发货",
    ]
    if any(re.search(pattern, reply) for pattern in hallucination_patterns):
        return 2  # Likely hallucination

    # Check for vague but safe statements
    if re.search(r"一般|通常|可能|建议", reply):
        return 4  # Grounded in general knowledge

    # Default: no obvious issues
    return 4


def _generate_recommendation(
    case: EvalCase, features: CaseFeatures, labels: list[str], risk_flags: list[str]
) -> str:
    """Generate improvement recommendation based on identified issues."""
    recommendations = []

    if "没有主动查询订单/物流/账号状态" in labels:
        recommendations.append("应主动查询相关信息并告知用户具体状态")

    if "泛泛回答" in labels:
        recommendations.append("应针对用户具体场景给出更明确的解决方案")

    if "情绪安抚不足" in labels:
        recommendations.append("应加强情绪共情和安抚")

    if "存在幻觉风险" in risk_flags:
        recommendations.append("避免在未查询的情况下给出具体承诺")

    if risk_flags and not recommendations:
        recommendations.append("建议人工介入处理此类敏感场景")

    if not recommendations:
        recommendations.append("回复基本合理，可考虑进一步优化语气和主动性")

    return "；".join(recommendations) + "。"
