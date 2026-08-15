from __future__ import annotations

import importlib
import json
import re
from typing import Any

from jsonschema import ValidationError, validate


def grade(kind: str, response: str, expected: Any, metadata: dict[str, Any]) -> tuple[bool, float]:
    if kind == "exact":
        passed = response.strip() == str(expected).strip()
        return passed, float(passed)
    if kind == "regex":
        passed = re.search(str(expected), response) is not None
        return passed, float(passed)
    if kind == "json_schema":
        try:
            validate(json.loads(response), expected)
            return True, 1.0
        except (ValueError, TypeError, ValidationError):
            return False, 0.0
    if kind == "semantic":
        left, right = set(response.lower().split()), set(str(expected).lower().split())
        score = len(left & right) / max(len(left | right), 1)
        return score >= float(metadata.get("threshold", 0.5)), score
    if kind == "rubric":
        terms = [term.lower() for term in expected]
        score = sum(term in response.lower() for term in terms) / max(len(terms), 1)
        return score >= float(metadata.get("threshold", 0.5)), score
    if kind == "custom":
        module_name, function_name = metadata["callable"].split(":")
        result = getattr(importlib.import_module(module_name), function_name)(response, expected)
        return bool(result), float(bool(result))
    if kind == "llm_judge":
        raise RuntimeError("LLM-as-judge requires an explicitly configured judge adapter")
    raise ValueError(f"unknown grader: {kind}")
