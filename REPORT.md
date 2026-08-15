# LLMEvalLab Experiment Report

## Status

Dataset validation, mock/OpenAI-compatible/Ollama adapters, transient retry handling, timeout
forwarding, deterministic caching, parallel execution, seven grader modes, LLM judging, per-model
reports, category metrics, regression comparison, resource deltas, structured logging, and package
distribution are implemented. Only the deterministic mock was executed locally.

## Experimental design

The dataset contains 100 software QA/debugging smoke cases across seven categories. Configuration
uses eight workers, temperature 0, ten-second request timeout, two retries, and a 0.01 regression
threshold. The mock adapter extracts the explicit `EXPECTED:` marker from each prompt, which makes
the run a deterministic pipeline control rather than an assessment of reasoning.

Responses are graded case-by-case, then summarized by overall/category score, reported latency,
input/output tokens, and estimated provider cost. Reports are isolated by model. Regression output
includes overall and category score changes plus latency, token, and cost changes.

## Measured results

| Metric | Mock result |
|---|---:|
| Cases | 100 |
| Overall score | 1.000 |
| Categories | 7 |
| Category score range | 1.000–1.000 |
| Input tokens | 700 |
| Output tokens | 100 |
| Reported generation latency | 0.000100 s |
| Estimated cost | $0.000000 |

A self-comparison yielded overall change `0.000`, no category regressions, latency change `0`, token
change `0`, and cost change `0`. This verifies comparison/report generation but says nothing about
the relative quality of real models.

## Evidence and verification

`results/tables/mock/report.json` preserves all 100 records and the summary; CSV, Markdown, and HTML
representations are generated from the same data. `comparison.json`, Markdown, and HTML preserve the
regression result. The tests cover grading and caching execution, duplicate dataset rejection, JSON
Schema failure, adapter construction, and an actual configured LLM-judge path. Four tests pass,
Ruff reports no findings, and source/wheel packages are built.

## Limitations and recommendations

Expected answers are present in prompts, so the perfect mock score is not a benchmark result. No
OpenAI-compatible or Ollama endpoint was contacted, provider authentication and rate limits were
not integration-tested, and mock timing is too small to characterize concurrency. A real study
should use sealed answer-free prompts, pin model/dataset/grader versions, add live adapter contract
tests outside CI, distinguish cached and uncached latency, repeat stochastic samples, report
confidence intervals and per-case failures, validate LLM judges against human ratings, and compare
quality jointly with cost and latency under an explicit regression policy.
