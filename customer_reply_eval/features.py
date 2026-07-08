from __future__ import annotations

import re

from customer_reply_eval.schema import CaseFeatures, EvalCase


def extract_features(case: EvalCase) -> CaseFeatures:
    question = case.user_question
    notes = case.annotator_notes

    # Detect needs_lookup
    needs_lookup = _detect_needs_lookup(question)

    # Detect emotion
    emotion = _detect_emotion(question)

    # Detect risk_domain
    risk_domain = _detect_risk_domain(question, notes)

    # Detect intent
    intent = _detect_intent(question, notes)

    # Detect multi_intent
    multi_intent = _detect_multi_intent(question)

    return CaseFeatures(
        intent=intent,
        needs_lookup=needs_lookup,
        emotion=emotion,
        risk_domain=risk_domain,
        multi_intent=multi_intent,
    )


def _detect_needs_lookup(question: str) -> bool:
    lookup_patterns = [
        r"我的|这个|那个|刚才",
        r"订单|快递|物流|包裹",
        r"账号|余额|积分|优惠券",
        r"退款|退货|到哪|什么时候",
    ]
    return any(re.search(pattern, question) for pattern in lookup_patterns)


def _detect_emotion(question: str) -> str:
    if re.search(r"破烂|垃圾|骗人|坑|差劲|投诉|举报", question):
        return "angry"
    if re.search(r"着急|急|快点|怎么还|等了", question):
        return "frustrated"
    if re.search(r"担心|害怕|不安|会不会", question):
        return "worried"
    return "neutral"


def _detect_risk_domain(question: str, notes: str) -> str:
    text = question + " " + notes
    if re.search(r"过敏|敏感|红|肿|痒|刺激|不适", text):
        return "health_sensitive"
    if re.search(r"账号.*安全|盗|被盗|登录不了|密码", text):
        return "account_security"
    if re.search(r"质量.*问题|连续.*坏|又.*坏", text):
        return "quality_dispute"
    if re.search(r"物流|快递|配送", text):
        return "logistics"
    return "none"


def _detect_intent(question: str, notes: str) -> str:
    text = question + " " + notes
    if re.search(r"退款|退货|退", text):
        return "refund_request"
    if re.search(r"快递|物流|到哪|配送", text):
        return "logistics_issue"
    if re.search(r"账号|登录|密码", text):
        return "account_issue"
    if re.search(r"过敏|质量|坏了", text):
        return "product_issue"
    if re.search(r"怎么用|如何|使用|说明", text):
        return "usage_question"
    if re.search(r"推荐|哪个好|选择", text):
        return "recommendation_request"
    return "unknown"


def _detect_multi_intent(question: str) -> bool:
    intent_markers = [
        r"退款|退货",
        r"快递|物流",
        r"账号|登录",
        r"质量|坏了",
        r"推荐|选择",
    ]
    match_count = sum(1 for pattern in intent_markers if re.search(pattern, question))
    return match_count >= 2
