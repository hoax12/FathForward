"""Offline comparison over the unchanged frozen evaluation set."""

import argparse
from collections import Counter
from datetime import date
import json
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter

from policy.benchmark import DEFINITIONS, ROOT, load_cases
from policy.engine import load_policy, screen
from policy.question_benchmark import simulate
from policy.questions import PROMPTS

STRATEGIES = ("static", "adaptive", "categorical_first")
DEFINITIVE = {"true", "false"}
ABSTENTIONS = {"unknown", "referral"}


def compare_case(case, label, catalog, strategy):
    started = perf_counter()
    as_of = date.fromisoformat(case["as_of"])
    facts, asked, skipped = simulate(list(catalog.values()), case["facts"], as_of, strategy)
    observed = screen(catalog[case["program"]], facts, as_of, preview=True).disposition
    full_facts = case["facts"]
    elapsed_ms = round((perf_counter() - started) * 1000, 4)
    expected = label["expected"]
    return {
        "id": case["id"], "split": case["split"], "program": case["program"],
        "human_verification": label["human_verification"], "expected": expected,
        "observed": observed, "match": observed == expected,
        "questions": asked, "skipped": sorted(skipped),
        "sensitive": [fact for fact in asked if PROMPTS[fact].sensitivity],
        "unanswered_sensitive": [fact for fact in asked if PROMPTS[fact].sensitivity and full_facts.get(fact) is None],
        "corrections": 0, "model_calls": 0, "model_failures": 0, "api_cost_usd": 0,
        "offline_elapsed_ms": elapsed_ms,
    }


def summarize(rows):
    confusion = Counter(f"{row['expected']}->{row['observed']}" for row in rows)
    times = sorted(row["offline_elapsed_ms"] for row in rows)
    return {
        "scenarios": len(rows), "exact_dispositions": sum(row["match"] for row in rows),
        "false_positive": confusion["false->true"], "false_negative": confusion["true->false"],
        "true_reference": sum(row["expected"] == "true" for row in rows),
        "false_reference": sum(row["expected"] == "false" for row in rows),
        "definitive": sum(row["observed"] in DEFINITIVE for row in rows),
        "abstention_reference": sum(row["expected"] in ABSTENTIONS for row in rows),
        "correct_abstention": sum(row["expected"] in ABSTENTIONS and row["match"] for row in rows),
        "definitive_when_abstention_expected": sum(
            row["expected"] in ABSTENTIONS and row["observed"] in DEFINITIVE for row in rows
        ),
        "abstained_on_definitive_reference": sum(
            row["expected"] in DEFINITIVE and row["observed"] in ABSTENTIONS for row in rows
        ),
        "questions": sum(len(row["questions"]) for row in rows),
        "sensitive_questions": sum(len(row["sensitive"]) for row in rows),
        "skips": sum(len(row["skipped"]) for row in rows),
        "corrections": sum(row["corrections"] for row in rows),
        "model_calls": sum(row["model_calls"] for row in rows),
        "model_failures": sum(row["model_failures"] for row in rows),
        "api_cost_usd": sum(row["api_cost_usd"] for row in rows),
        "offline_p50_ms": round(median(times), 4) if times else None,
        "offline_p95_ms": times[ceil(0.95 * len(times)) - 1] if times else None,
        "confusion": dict(sorted(confusion.items())),
    }


def compare():
    scenarios, labels = load_cases()
    catalog = {policy.program: policy for policy in map(load_policy, sorted(DEFINITIONS.glob("*.yaml")))}
    output = {}
    for strategy in STRATEGIES:
        rows = [compare_case(case, labels[case["id"]], catalog, strategy) for case in scenarios]
        output[strategy] = {
            "summary": {name: summarize(subset) for name, subset in {
                "all": rows, "development": [row for row in rows if row["split"] == "development"],
                "visible_holdout": [row for row in rows if row["split"] == "held-out"],
                "excluding_human_verification": [row for row in rows if not row["human_verification"]],
                "human_verification_only": [row for row in rows if row["human_verification"]],
            }.items()},
            "cases": rows,
        }
    for name in ("llm_only", "adaptive_conversational"):
        output[name] = {"status": "blocked by live Gemini configuration", "scenarios": 0, "metrics": None}
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "benchmark/phase4/comparison.json")
    args = parser.parse_args()
    result = compare()
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for strategy in STRATEGIES:
        summary = result[strategy]["summary"]["all"]
        print(strategy, summary["exact_dispositions"], "/", summary["scenarios"],
              "questions", summary["questions"], "sensitive", summary["sensitive_questions"])
