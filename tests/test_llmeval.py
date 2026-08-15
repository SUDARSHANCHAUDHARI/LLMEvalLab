import pytest

from llmeval.adapters import MockAdapter, ModelResponse, OllamaAdapter, adapter_from_config
from llmeval.graders import grade
from llmeval.runner import run_suite, summarize
from llmeval.schema import EvalCase, validate_cases


def test_grader_and_runner(tmp_path) -> None:
    case = EvalCase("1", "debug", "Return value. EXPECTED: fixed", "fixed", "exact")
    records = run_suite([case], MockAdapter(), 1, temperature=0, timeout=1, retries=0, cache_directory=tmp_path)
    assert summarize(records)["overall_score"] == 1
    assert grade("regex", "error 42", r"\d+", {}) == (True, 1.0)


def test_schema_rejects_duplicates() -> None:
    item = {"id": "x", "category": "c", "prompt": "p", "expected": "e", "grader": "exact"}
    with pytest.raises(ValueError): validate_cases([item, item])


def test_json_schema_failure_is_a_failed_grade() -> None:
    schema = {"type": "object", "required": ["answer"]}
    assert grade("json_schema", "{}", schema, {}) == (False, 0.0)


def test_adapter_factory_and_llm_judge(tmp_path) -> None:
    ollama = adapter_from_config("local", {"local": {"kind": "ollama", "model": "tiny"}})
    assert isinstance(ollama, OllamaAdapter)

    class Judge:
        name = "judge"

        def generate(self, prompt: str, temperature: float, timeout: float) -> ModelResponse:
            del prompt, temperature, timeout
            return ModelResponse('{"score": 0.8}', 1, 1, 0.01)

    case = EvalCase("j", "rubric", "EXPECTED: candidate", "quality", "llm_judge")
    records = run_suite([case], MockAdapter(), 1, temperature=0, timeout=1, retries=0,
                        cache_directory=tmp_path, judge_adapter=Judge())
    assert records[0]["passed"] and records[0]["score"] == 0.8
