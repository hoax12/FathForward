import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path

from policy.engine import Facts, load_policy, screen

ROOT = Path(__file__).resolve().parents[2]
BENCHMARK = ROOT / "benchmark" / "phase1-v1"
DEFINITIONS = Path(__file__).resolve().parent / "definitions"


def load_cases() -> tuple[list[dict], dict[str, dict]]:
    expected_files = {"scenarios.json", "labels.json"}
    manifest = {}
    for line in (BENCHMARK / "SHA256SUMS").read_text().splitlines():
        fingerprint, name = line.split()
        if name not in expected_files or name in manifest:
            raise ValueError("Unexpected benchmark manifest entry")
        manifest[name] = fingerprint
    if set(manifest) != expected_files:
        raise ValueError("Incomplete benchmark manifest")
    data = {}
    for filename, fingerprint in manifest.items():
        raw = (BENCHMARK / filename).read_bytes()
        if sha256(raw).hexdigest() != fingerprint:
            raise ValueError(f"Frozen benchmark hash mismatch for {filename}")
        data[filename] = json.loads(raw)
    cases = data["scenarios.json"]
    labels = {row["id"]: row for row in data["labels.json"]}
    if len(cases) != len(labels) or {row["id"] for row in cases} != set(labels):
        raise ValueError("Benchmark scenarios and labels differ")
    return cases, labels


def evaluate(split: str) -> tuple[int, list[str]]:
    cases, labels = load_cases()
    policies = {p.program: p for p in map(load_policy, DEFINITIONS.glob("*.yaml"))}
    total, failures = 0, []
    for case in cases:
        if case["split"] != split:
            continue
        total += 1
        observed = screen(policies[case["program"]], Facts.model_validate(case["facts"]),
                          date.fromisoformat(case["as_of"]), preview=True).disposition
        expected = labels[case["id"]]["expected"]
        if observed != expected:
            failures.append(f"{case['id']}: expected {expected}, got {observed}")
    return total, failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=("development", "held-out"), default="development")
    args = parser.parse_args()
    total, failures = evaluate(args.split)
    print(f"{args.split}: {total - len(failures)}/{total} expected dispositions matched")
    for failure in failures:
        print(failure)
    raise SystemExit(bool(failures))
