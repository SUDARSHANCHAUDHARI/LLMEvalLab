import argparse
import json
import logging
from pathlib import Path

import yaml

from .adapters import adapter_from_config
from .reporting import compare, write_comparison, write_reports
from .runner import run_suite, summarize
from .schema import validate_cases

LOGGER = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(prog="llmeval")
    parser.add_argument("command", choices=("run", "compare", "report", "list-models", "validate-dataset"))
    parser.add_argument("--dataset", default="datasets/qa-debugging.yaml")
    parser.add_argument("--config", default="configs/smoke.yaml")
    parser.add_argument("--baseline")
    parser.add_argument("--model")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    config = yaml.safe_load(Path(args.config).read_text())
    model_name = args.model or config["model"]
    if args.command == "list-models":
        print("\n".join(config["models"]))
        return
    cases = validate_cases(yaml.safe_load(Path(args.dataset).read_text()))
    LOGGER.info("Validated dataset %s with %s cases", args.dataset, len(cases))
    if args.command == "validate-dataset": print(json.dumps({"valid": True, "cases": len(cases)})); return
    report_directory = Path("results/tables") / model_name
    report_path = report_directory / "report.json"
    if args.command == "compare":
        if not args.baseline: raise SystemExit("compare requires --baseline")
        result = compare(json.loads(report_path.read_text())["summary"],
                         json.loads(Path(args.baseline).read_text())["summary"],
                         config["regression_threshold"])
        write_comparison(result, report_directory)
        print(json.dumps(result, indent=2))
        return
    if args.command == "report":
        data = json.loads(report_path.read_text())
        write_reports(data["records"], data["summary"], report_directory)
        return
    adapter = adapter_from_config(model_name, config["models"])
    judge = adapter_from_config(config["judge_model"], config["models"])
    LOGGER.info("Evaluating model=%s workers=%s", model_name, config["workers"])
    records = run_suite(cases, adapter, workers=config["workers"],
        temperature=config["temperature"], timeout=config["timeout_seconds"],
        retries=config["retries"], cache_directory=config["cache_directory"],
        judge_adapter=judge)
    summary = summarize(records)
    summary["model"] = model_name
    write_reports(records, summary, report_directory)
    LOGGER.info("Completed model=%s score=%.3f", model_name, summary["overall_score"])
    print(json.dumps(summary, indent=2))


if __name__ == "__main__": main()
