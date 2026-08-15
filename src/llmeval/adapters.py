from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class ModelResponse:
    text: str
    input_tokens: int
    output_tokens: int
    latency_seconds: float
    estimated_cost: float = 0.0


class ModelAdapter(Protocol):
    name: str
    def generate(self, prompt: str, temperature: float, timeout: float) -> ModelResponse: ...


class MockAdapter:
    name = "mock"

    def generate(self, prompt: str, temperature: float, timeout: float) -> ModelResponse:
        del temperature, timeout
        started = time.perf_counter()
        marker = "EXPECTED:"
        text = prompt.split(marker, 1)[1].strip() if marker in prompt else "unknown"
        return ModelResponse(text, len(prompt.split()), len(text.split()), time.perf_counter() - started)


class OpenAICompatibleAdapter:
    def __init__(self, name: str, base_url: str, model: str, api_key_env: str | None = None,
                 input_price: float = 0.0, output_price: float = 0.0) -> None:
        self.name = name
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key_env = api_key_env
        self.input_price = input_price
        self.output_price = output_price

    def generate(self, prompt: str, temperature: float, timeout: float) -> ModelResponse:
        payload = {"model": self.model, "messages": [{"role": "user", "content": prompt}],
                   "temperature": temperature}
        headers = {"Content-Type": "application/json"}
        if self.api_key_env:
            api_key = os.environ.get(self.api_key_env)
            if not api_key:
                raise RuntimeError(f"missing environment variable: {self.api_key_env}")
            headers["Authorization"] = f"Bearer {api_key}"
        started = time.perf_counter()
        request = Request(f"{self.base_url}/chat/completions", data=json.dumps(payload).encode(),
                          headers=headers, method="POST")
        try:
            with urlopen(request, timeout=timeout) as response:
                data = json.load(response)
        except HTTPError as error:
            if error.code in {429, 500, 502, 503, 504}:
                raise ConnectionError(f"retryable provider response: {error.code}") from error
            raise RuntimeError(f"provider response: {error.code}") from error
        except URLError as error:
            raise ConnectionError(str(error)) from error
        usage = data.get("usage", {})
        text = data["choices"][0]["message"]["content"]
        input_tokens = int(usage.get("prompt_tokens", 0))
        output_tokens = int(usage.get("completion_tokens", 0))
        cost = (input_tokens * self.input_price + output_tokens * self.output_price) / 1_000_000
        return ModelResponse(text, input_tokens, output_tokens, time.perf_counter() - started, cost)


class OllamaAdapter:
    def __init__(self, model: str, base_url: str = "http://127.0.0.1:11434") -> None:
        self.name = f"ollama-{model}"
        self.model = model
        self.base_url = base_url.rstrip("/")

    def generate(self, prompt: str, temperature: float, timeout: float) -> ModelResponse:
        payload = {"model": self.model, "prompt": prompt, "stream": False,
                   "options": {"temperature": temperature}}
        request = Request(f"{self.base_url}/api/generate", data=json.dumps(payload).encode(),
                          headers={"Content-Type": "application/json"}, method="POST")
        started = time.perf_counter()
        try:
            with urlopen(request, timeout=timeout) as response:
                data = json.load(response)
        except (HTTPError, URLError) as error:
            raise ConnectionError(str(error)) from error
        return ModelResponse(data["response"], int(data.get("prompt_eval_count", 0)),
                             int(data.get("eval_count", 0)), time.perf_counter() - started)


def adapter_from_config(name: str, configs: dict[str, dict[str, object]]) -> ModelAdapter:
    config = configs[name]
    kind = config["kind"]
    if kind == "mock":
        return MockAdapter()
    if kind == "openai_compatible":
        return OpenAICompatibleAdapter(
            name, str(config["base_url"]), str(config["model"]), config.get("api_key_env"),
            float(config.get("input_price_per_million", 0)),
            float(config.get("output_price_per_million", 0)),
        )
    if kind == "ollama":
        return OllamaAdapter(str(config["model"]), str(config.get("base_url", "http://127.0.0.1:11434")))
    raise ValueError(f"unknown adapter kind: {kind}")
