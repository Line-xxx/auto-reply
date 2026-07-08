from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from customer_reply_eval.schema import EvalCase


def load_json(path: str | Path) -> Any:
    path = Path(path)
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_auto_replies(path: str | Path) -> list[dict[str, Any]]:
    data = load_json(path)
    if not isinstance(data, list):
        raise ValueError("auto replies input must be a JSON array")
    required = {"id", "user_question", "auto_reply"}
    for index, item in enumerate(data):
        missing = required - set(item)
        if missing:
            raise ValueError(f"auto replies item {index} missing fields: {sorted(missing)}")
    return data


def load_human_refs(path: str | Path) -> list[dict[str, Any]]:
    data = load_json(path)
    if not isinstance(data, list):
        raise ValueError("human reference input must be a JSON array")
    required = {"id", "human_reference", "annotator_notes"}
    for index, item in enumerate(data):
        missing = required - set(item)
        if missing:
            raise ValueError(f"human reference item {index} missing fields: {sorted(missing)}")
    return data


def join_cases(auto_replies: list[dict[str, Any]], human_refs: list[dict[str, Any]]) -> list[EvalCase]:
    refs_by_id = {item["id"]: item for item in human_refs}
    cases: list[EvalCase] = []
    for item in auto_replies:
        case_id = item["id"]
        if case_id not in refs_by_id:
            raise ValueError(f"missing human reference for {case_id}")
        ref = refs_by_id[case_id]
        cases.append(
            EvalCase(
                id=case_id,
                user_question=item["user_question"],
                auto_reply=item["auto_reply"],
                human_reference=ref["human_reference"],
                annotator_notes=ref["annotator_notes"],
            )
        )
    return cases


def write_json(path: str | Path, data: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")
