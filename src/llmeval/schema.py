from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class EvalCase:
    id: str
    category: str
    prompt: str
    expected: Any
    grader: str
    metadata: dict[str, Any] = field(default_factory=dict)


def validate_cases(raw: list[dict[str, Any]]) -> list[EvalCase]:
    required = {"id", "category", "prompt", "expected", "grader"}
    ids = set()
    cases = []
    for index, item in enumerate(raw):
        missing = required - item.keys()
        if missing:
            raise ValueError(f"case {index} missing fields: {sorted(missing)}")
        if item["id"] in ids:
            raise ValueError(f"duplicate case id: {item['id']}")
        ids.add(item["id"])
        cases.append(EvalCase(**item))
    return cases

