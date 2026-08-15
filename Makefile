.PHONY: install test lint smoke
install:
	uv sync --extra dev
test:
	uv run pytest -q
lint:
	uv run ruff check .
smoke:
	uv run llmeval run
