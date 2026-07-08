from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path
from typing import Any

from customer_reply_eval.schema import CaseFeatures, EvalCase, JudgeResult, MetricScores


def parse_judge_json(text: str) -> JudgeResult:
    """Parse LLM Judge response JSON."""
    # Extract JSON from response (handle markdown code blocks)
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError("judge response does not contain a JSON object")

    json_text = text[start : end + 1]
    data = json.loads(json_text)

    # Validate and parse
    scores = data["scores"]
    result = JudgeResult(
        scores=MetricScores(
            accuracy=int(scores["accuracy"]),
            usefulness=int(scores["usefulness"]),
            tone=int(scores["tone"]),
            groundedness=int(scores["groundedness"]),
        ),
        labels=list(data.get("labels", [])),
        risk_flags=list(data.get("risk_flags", [])),
        evidence=list(data.get("evidence", [])),
        recommendation=str(data.get("recommendation", "")),
        confidence=float(data.get("confidence", 0.0)),
    )
    result.scores.validate()
    return result


def llm_judge(
    case: EvalCase,
    features: CaseFeatures,
    prompt_path: str | Path = "configs/judge_prompt.md",
) -> JudgeResult:
    """Call LLM Judge API to evaluate a case."""

    # Read environment variables
    api_base = os.environ.get("LLM_API_BASE")
    api_key = os.environ.get("LLM_API_KEY")
    model = os.environ.get("LLM_MODEL", "gpt-4")

    if not api_base or not api_key:
        raise RuntimeError(
            "LLM mode requires environment variables:\n"
            "  LLM_API_BASE=https://api.example.com/v1/chat/completions\n"
            "  LLM_API_KEY=your-api-key\n"
            "  LLM_MODEL=model-name (optional, default: gpt-4)"
        )

    # Load system prompt
    prompt_path = Path(prompt_path)
    if not prompt_path.exists():
        raise FileNotFoundError(f"Judge prompt not found: {prompt_path}")

    system_prompt = prompt_path.read_text(encoding="utf-8")

    # Prepare input payload
    user_payload = {
        "id": case.id,
        "user_question": case.user_question,
        "auto_reply": case.auto_reply,
        "human_reference": case.human_reference,
        "annotator_notes": case.annotator_notes,
        "features": {
            "intent": features.intent,
            "needs_lookup": features.needs_lookup,
            "emotion": features.emotion,
            "risk_domain": features.risk_domain,
            "multi_intent": features.multi_intent,
        },
    }

    # Prepare API request
    request_payload = {
        "model": model,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False, indent=2)},
        ],
    }

    # Make HTTP request
    body = json.dumps(request_payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        api_base,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            response_data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8")
        raise RuntimeError(f"LLM API error (HTTP {e.code}): {error_body}")
    except Exception as e:
        raise RuntimeError(f"LLM API request failed: {e}")

    # Extract content from response
    try:
        content = response_data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as e:
        raise RuntimeError(f"Unexpected API response format: {response_data}")

    # Parse JSON result
    return parse_judge_json(content)
