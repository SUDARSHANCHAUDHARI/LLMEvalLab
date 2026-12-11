# LLMEvalLab

LLMEvalLab is a version-controlled LLM evaluation and regression-testing framework. It provides
provider-neutral adapter contracts, bounded parallel execution, retry/backoff, timeout forwarding,
deterministic response caching, multiple grader types, token/cost/latency accounting, category
dashboards, and JSON/CSV/Markdown/HTML reports.

The checked-in evaluation uses a deterministic mock adapter whose prompts expose expected answers.
Its perfect score validates infrastructure only; it is deliberately not a model-quality benchmark.

## Setup and commands

```bash
uv sync --extra dev
uv run llmeval validate-dataset
uv run llmeval run
uv run llmeval report
uv run llmeval compare --baseline previous-report.json
uv run llmeval list-models
uv run pytest -q
uv run ruff check .
```

Configured adapters include the deterministic CI mock, OpenAI, local OpenAI-compatible servers,
and Ollama. Secrets are read only from environment variables; copy `.env.example` and export values
in your shell rather than committing them. Each model writes an isolated report directory so
comparisons retain category, latency, token, and cost changes.

## Architecture

- `schema.py` validates unique, version-controlled evaluation cases.
- `adapters.py` defines the response contract and implements mock, OpenAI-compatible, and Ollama
  clients with usage/cost extraction and environment-only credentials.
- `graders.py` supports exact, regex, JSON Schema, semantic overlap, rubric, custom callable, and
  explicitly configured LLM-as-judge evaluation.
- `runner.py` hashes adapter name, model id, base URL, grader version, temperature and prompt into
  cache keys, retries transient failures, dispatches a thread pool, grades cases, and aggregates
  category and resource metrics.
- `reporting.py` writes per-model reports and regression comparisons including category, latency,
  token, and cost deltas.
- `cli.py` provides structured progress logging and the main validation/run/report/compare workflow.

## Dataset and examples

`datasets/qa-debugging.yaml` contains 100 smoke cases across bug analysis, log interpretation, test
generation, API testing, edge cases, requirements, and support reasoning. Each record declares an
ID, category, prompt, expected value, grader, and metadata. A minimal exact-match case looks like:

```yaml
- id: qa-001
  category: bug_analysis
  prompt: "Analyze software QA case 001. EXPECTED: action-001"
  expected: action-001
  grader: exact
```

The mock extracts text following `EXPECTED:`. Real adapters receive the identical prompt but do not
receive expected values through any separate API. For a meaningful real benchmark, prompts must be
rewritten so expected answers are not embedded in them.

## Methodology

The configured smoke run uses eight workers, temperature 0, ten-second per-request timeout, two
retries with exponential backoff, and content-addressed caching. Each case records response text,
pass/fail, score, input/output tokens, latency, and estimated cost. Summaries average scores overall
and per category while summing resource usage. Comparison subtracts a selected baseline and marks
overall or category regression when a delta is below the configured 0.01 threshold.

LLM judging is opt-in at the case level. The runner sends a JSON-score rubric prompt to the
configured judge adapter and never silently treats a missing judge as a pass.

## Verified mock results

The 100-case mock run scored `1.000` overall and `1.000` in all seven categories. It recorded 700
input tokens, 100 output tokens, zero configured cost, and approximately `0.000100` seconds of
adapter-reported generation latency. Comparing the report to itself produced zero overall,
category, latency, token, and cost change and no regression.

Per-model evidence lives in `results/tables/mock/`: report and comparison outputs are available as
JSON, Markdown, HTML, plus report CSV. These are reproducible infrastructure artifacts, not model
leaderboard evidence.

## Limitations and recommended experiments

The smoke prompts leak expected answers to make CI deterministic, cached latency is not wall-clock
suite latency, token counts depend on provider reporting, and no live endpoint was called in the
checked-in run. Before model comparison, create a contamination-reviewed held-out dataset without
answer markers, pin provider model revisions, separate cache-hit and live latency, repeat stochastic
runs, bootstrap category confidence intervals, calibrate judge agreement against humans, audit
failure examples, and set task-specific cost/latency budgets. Never compare model scores generated
under different grader or dataset versions without recording that change.

---

## About

I'm Sudarshan Kishor Chaudhari, a Senior Quality Engineer, Test Automation specialist, and AI systems builder based in Bangkok, Thailand.

I have 13+ years of experience in software quality engineering, working across SaaS, fintech, gaming, web, mobile, cloud, and digital signage platforms. My background combines hands-on test automation with QA leadership, test strategy, CI/CD, release quality, production investigation, and cross-platform validation.

Alongside my professional QA career, I run [SudarshanTechLabs](https://sudarshantechlabs.com/), my independent engineering and product lab where I design, build, test, and ship software across Android, web, AI, cybersecurity, developer tooling, and cross-platform applications.

### What I work on

- ⚙️ **Quality Engineering & Test Automation** — Playwright, Selenium, Cypress, Appium, API testing, automation frameworks, end-to-end testing, CI/CD, release gates, GitHub Actions, risk-based testing, and production validation
- 🤖 **AI Systems & Automation** — AI agents, multi-agent orchestration, MCP servers, AI-assisted QA, prompt tooling, developer workflows, automation systems, and Claude Code plugins
- 📱 **Mobile & Cross-Platform Applications** — Android applications built with Kotlin and Jetpack Compose, Google Play releases, automated build and publishing pipelines, and cross-platform development spanning iOS, web, Windows, and macOS
- 🌐 **Web Applications & Platforms** — Full-stack applications using Next.js, TypeScript, Firebase, Cloudflare, REST APIs, and modern web infrastructure
- 🛠️ **Developer Tooling & CLI Engineering** — Rust, Python, TypeScript, CLI utilities, multi-repository tooling, build automation, release tooling, and engineering productivity systems
- 🛡️ **Cybersecurity & Observability** — Threat detection, log analysis, security auditing, vulnerability assessment, monitoring, and security-focused developer tools
- 📺 **Digital Signage & Device Platforms** — Content validation, playback testing, device compatibility, production investigation, monitoring, and QA across diverse hardware and operating-system environments

My work sits at the intersection of quality engineering, automation, AI, and software development. I approach products with a QA mindset from the beginning: understanding failure modes, designing for testability, automating repetitive work, and building release confidence into the engineering process.

Through SudarshanTechLabs, I also build products and tools from idea to production, covering architecture, development, testing, CI/CD, release automation, monitoring, and ongoing maintenance.

🌐 [sudarshantechlabs.com](https://sudarshantechlabs.com/) · 💼 [LinkedIn](https://linkedin.com/in/sudarshan-chaudhari) · 🐙 [GitHub](https://github.com/SUDARSHANCHAUDHARI) · ✉️ [sunny.sudarshan@gmail.com](mailto:sunny.sudarshan@gmail.com)
