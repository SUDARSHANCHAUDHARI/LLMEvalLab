import csv
import html
import json
from pathlib import Path
from typing import Any


def markdown_cell(value: Any) -> str:
    """Escape dataset-controlled text so it stays inside one Markdown table cell."""
    text = html.escape(str(value), quote=False).replace("\\", "\\\\")
    for character in "|[]`":
        text = text.replace(character, f"\\{character}")
    return " ".join(text.splitlines())


def write_reports(records: list[dict[str, Any]], summary: dict[str, Any], directory: str | Path) -> None:
    output = Path(directory); output.mkdir(parents=True, exist_ok=True)
    (output / "report.json").write_text(json.dumps({"summary": summary, "records": records}, indent=2))
    with (output / "report.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=records[0].keys()); writer.writeheader(); writer.writerows(records)
    rows = "\n".join(
        f"| {markdown_cell(r['id'])} | {markdown_cell(r['category'])} | {r['score']:.3f} | {r['passed']} |"
        for r in records
    )
    categories = "\n".join(
        f"| {markdown_cell(name)} | {score:.3f} |" for name, score in summary["category_scores"].items()
    )
    markdown = (
        f"# Evaluation Report\n\nOverall: {summary['overall_score']:.3f}\n\n"
        f"Latency: {summary['latency_seconds']:.4f}s · Tokens: "
        f"{summary['input_tokens'] + summary['output_tokens']} · Cost: ${summary['estimated_cost']:.6f}\n\n"
        f"## Categories\n\n| Category | Score |\n|---|---:|\n{categories}\n\n"
        f"## Cases\n\n| ID | Category | Score | Pass |\n|---|---|---:|---|\n{rows}\n"
    )
    (output / "report.md").write_text(markdown)
    table = "".join(f"<tr><td>{html.escape(r['id'])}</td><td>{html.escape(r['category'])}</td><td>{r['score']:.3f}</td></tr>" for r in records)
    category_html = "".join(
        f"<li>{html.escape(name)}: {score:.3f}</li>"
        for name, score in summary["category_scores"].items()
    )
    (output / "report.html").write_text(
        f"<!doctype html><title>LLM Eval</title><h1>Score {summary['overall_score']:.3f}</h1>"
        f"<p>Latency {summary['latency_seconds']:.4f}s; input tokens {summary['input_tokens']}; "
        f"output tokens {summary['output_tokens']}; cost ${summary['estimated_cost']:.6f}</p>"
        f"<h2>Categories</h2><ul>{category_html}</ul><h2>Cases</h2><table>{table}</table>"
    )


def compare(current: dict[str, Any], baseline: dict[str, Any], threshold: float) -> dict[str, Any]:
    change = current["overall_score"] - baseline["overall_score"]
    categories = sorted(set(current["category_scores"]) | set(baseline["category_scores"]))
    category_changes = {
        name: current["category_scores"].get(name, 0) - baseline["category_scores"].get(name, 0)
        for name in categories
    }
    return {
        "overall_change": change,
        "regression": change < -abs(threshold),
        "category_changes": category_changes,
        "category_regressions": [
            name for name, value in category_changes.items() if value < -abs(threshold)
        ],
        "latency_change": current["latency_seconds"] - baseline["latency_seconds"],
        "token_change": (current["input_tokens"] + current["output_tokens"])
        - (baseline["input_tokens"] + baseline["output_tokens"]),
        "cost_change": current["estimated_cost"] - baseline["estimated_cost"],
    }


def write_comparison(result: dict[str, Any], output: str | Path) -> None:
    directory = Path(output)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "comparison.json").write_text(json.dumps(result, indent=2))
    rows = "\n".join(
        f"| {markdown_cell(name)} | {change:+.3f} |" for name, change in result["category_changes"].items()
    )
    markdown = (
        f"# Regression Comparison\n\nOverall change: {result['overall_change']:+.3f}\n\n"
        f"Regression: {result['regression']}\n\n| Category | Change |\n|---|---:|\n{rows}\n"
    )
    (directory / "comparison.md").write_text(markdown)
    category_html = "".join(
        f"<tr><td>{html.escape(name)}</td><td>{value:+.3f}</td></tr>"
        for name, value in result["category_changes"].items()
    )
    (directory / "comparison.html").write_text(
        f"<!doctype html><title>Regression comparison</title><h1>Change "
        f"{result['overall_change']:+.3f}</h1><p>Regression: {result['regression']}</p>"
        f"<table>{category_html}</table>"
    )
