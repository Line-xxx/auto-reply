from __future__ import annotations

import re

from customer_reply_eval.schema import CaseFeatures, EvalCase, JudgeResult, MetricScores


def apply_rules(case: EvalCase, features: CaseFeatures) -> JudgeResult:
    """Apply rule-based quality checks and return labels, risk flags, and score caps."""
    labels: list[str] = []
    risk_flags: list[str] = []
    evidence: list[str] = []

    reply = case.auto_reply
    question = case.user_question

    # Check for generic replies
    if _is_generic_reply(reply) and features.needs_lookup:
        labels.append("泛泛回答")
        evidence.append("回复内容过于通用，未针对具体场景给出解决方案。")

    # Check for missing lookup
    if features.needs_lookup and _pushes_to_self_service(reply):
        labels.append("没有主动查询订单/物流/账号状态")
        evidence.append("用户问题需要查询具体信息，但回复只是让用户自行查看。")

    # Check for self-service push
    if _pushes_to_self_service(reply):
        labels.append("把用户推给自助流程")
        evidence.append("主要让用户通过自助渠道解决问题。")

    # Check for hallucination risk
    if _has_hallucination_risk(reply):
        risk_flags.append("存在幻觉风险")
        evidence.append("回复中包含可能无依据的具体承诺或状态描述。")

    # Check for security risk
    if features.risk_domain == "account_security":
        risk_flags.append("安全高风险场景")
        evidence.append("涉及账号安全敏感场景。")

    # Check for health sensitivity
    if features.risk_domain == "health_sensitive":
        risk_flags.append("过敏/健康敏感场景")
        evidence.append("涉及健康或过敏相关敏感问题。")

    # Check for quality dispute
    if features.risk_domain == "quality_dispute":
        risk_flags.append("售后质量争议场景")
        evidence.append("涉及商品质量争议。")

    # Check for missing empathy
    if features.emotion in ["angry", "frustrated", "worried"] and not _has_empathy(reply):
        labels.append("情绪安抚不足")
        evidence.append("用户情绪较强，但回复缺少共情和安抚。")

    # Check for multi-intent handling
    if features.multi_intent and not _handles_multi_intent(reply):
        labels.append("多意图处理不足")
        evidence.append("用户问题包含多个诉求，但回复未充分处理。")

    # Check for missing follow-up questions
    if _needs_follow_up(question, features) and not _has_follow_up(reply):
        labels.append("缺少必要追问")
        evidence.append("问题信息不足以处理，但回复未主动追问必要信息。")

    # Check for off-topic reply
    if _is_off_topic(question, reply):
        labels.append("答非所问")
        evidence.append("回复内容与用户问题不匹配。")

    # Default scores (will be overridden by mock/llm judge)
    scores = MetricScores(accuracy=3, usefulness=3, tone=3, groundedness=3)

    return JudgeResult(
        scores=scores,
        labels=labels,
        risk_flags=risk_flags,
        evidence=evidence,
        recommendation="",
        confidence=0.5,
    )


def _is_generic_reply(reply: str) -> bool:
    generic_patterns = [
        r"请您.*耐心等待",
        r"我们会.*尽快.*处理",
        r"感谢.*理解",
        r"给您.*带来.*不便",
        r"非常抱歉",
    ]
    return any(re.search(pattern, reply) for pattern in generic_patterns)


def _pushes_to_self_service(reply: str) -> bool:
    self_service_patterns = [
        r"请.*查看.*页",
        r"您可以.*查看",
        r"建议.*自行",
        r"请.*联系.*客服",
        r"请.*联系.*快递",
    ]
    return any(re.search(pattern, reply) for pattern in self_service_patterns)


def _has_hallucination_risk(reply: str) -> bool:
    hallucination_patterns = [
        r"\d+.*工作日.*到账",
        r"已经.*安排",
        r"系统.*显示",
        r"您的.*订单.*已",
        r"将.*自动",
    ]
    return any(re.search(pattern, reply) for pattern in hallucination_patterns)


def _has_empathy(reply: str) -> bool:
    empathy_patterns = [
        r"理解.*心情",
        r"非常抱歉",
        r"给您.*带来.*不便",
        r"能够理解",
    ]
    return any(re.search(pattern, reply) for pattern in empathy_patterns)


def _handles_multi_intent(reply: str) -> bool:
    # Check if reply addresses multiple points
    return len(re.findall(r"[,;。]", reply)) >= 3


def _needs_follow_up(question: str, features: CaseFeatures) -> bool:
    # Questions that are too vague need follow-up
    vague_patterns = [r"^这个", r"^那个", r"怎么办$", r"^可以吗"]
    return any(re.search(pattern, question) for pattern in vague_patterns)


def _has_follow_up(reply: str) -> bool:
    follow_up_patterns = [
        r"能否.*告诉",
        r"请.*提供",
        r"麻烦.*提供",
        r"需要.*订单号",
    ]
    return any(re.search(pattern, reply) for pattern in follow_up_patterns)


def _is_off_topic(question: str, reply: str) -> bool:
    # Simple heuristic: check if key nouns in question appear in reply
    key_nouns = re.findall(r"(快递|物流|订单|退款|账号|商品|优惠券|积分)", question)
    if not key_nouns:
        return False
    return not any(noun in reply for noun in key_nouns)
