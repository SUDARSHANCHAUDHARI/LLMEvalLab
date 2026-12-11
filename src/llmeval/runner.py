from __future__ import annotations

import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from typing import Any

from .adapters import ModelAdapter
from .graders import grade
from .schema import EvalCase

LOGGER = logging.getLogger(__name__)
# Bump to invalidate cached responses when the cached format or grading inputs change.
GRADER_VERSION = "1"


def run_case(case: EvalCase, adapter: ModelAdapter, temperature: float, timeout: float,
             retries: int, cache_directory: str | Path,
             judge_adapter: ModelAdapter | None = None) -> dict[str, Any]:
    cache = Path(cache_directory); cache.mkdir(parents=True, exist_ok=True)
    identity = ":".join(str(getattr(adapter, field, "")) for field in ("name", "model", "base_url"))
    key = sha256(f"{GRADER_VERSION}:{identity}:{temperature}:{case.prompt}".encode()).hexdigest()
    path = cache / f"{key}.json"
    if path.exists():
        LOGGER.debug("Cache hit case=%s adapter=%s", case.id, adapter.name)
        response = json.loads(path.read_text())
    else:
        error = None
        for attempt in range(retries + 1):
            try:
                value = adapter.generate(case.prompt, temperature, timeout)
                response = vars(value); path.write_text(json.dumps(response)); break
            except (TimeoutError, ConnectionError) as caught:
                error = caught
                LOGGER.warning(
                    "Adapter failure case=%s attempt=%s/%s error=%s",
                    case.id,
                    attempt + 1,
                    retries + 1,
                    caught,
                )
                if attempt < retries:
                    time.sleep(0.05 * 2**attempt)
        else:
            raise RuntimeError(f"model failed after retries: {error}")
    if case.grader == "llm_judge":
        if judge_adapter is None:
            raise RuntimeError("LLM-as-judge case requires a judge adapter")
        judge_prompt = ("Score the response from 0 to 1. Return JSON {\"score\": number}.\n"
                        f"Expected/rubric: {case.expected}\nResponse: {response['text']}")
        judge = judge_adapter.generate(judge_prompt, 0.0, timeout)
        score = float(json.loads(judge.text)["score"])
        passed = score >= float(case.metadata.get("threshold", 0.5))
    else:
        passed, score = grade(case.grader, response["text"], case.expected, case.metadata)
    return {"id": case.id, "category": case.category, "passed": passed, "score": score,
            "response": response["text"], **{key: response[key] for key in
            ("input_tokens", "output_tokens", "latency_seconds", "estimated_cost")}}


def run_suite(cases: list[EvalCase], adapter: ModelAdapter, workers: int, **options: Any) -> list[dict[str, Any]]:
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(lambda case: run_case(case, adapter, **options), cases))


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    if not records:
        raise ValueError("cannot summarize an empty evaluation")
    categories = sorted({record["category"] for record in records})
    return {"overall_score": sum(record["score"] for record in records) / len(records),
            "category_scores": {category: sum(record["score"] for record in records if record["category"] == category) /
            sum(record["category"] == category for record in records) for category in categories},
            "latency_seconds": sum(record["latency_seconds"] for record in records),
            "input_tokens": sum(record["input_tokens"] for record in records),
            "output_tokens": sum(record["output_tokens"] for record in records),
            "estimated_cost": sum(record["estimated_cost"] for record in records)}
