"""Controlled fictional Gemini smoke dataset and aggregate metrics."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from math import ceil
import os
from pathlib import Path
from statistics import median
from time import sleep
from uuid import uuid4

import httpx

from ai.proposals import FactProposals, from_environment

DATA = Path(__file__).with_name("gemini_smoke_cases.json")


def load_cases(dataset: Path | None = None, fingerprint: str | None = None):
    raw = (dataset or DATA).read_bytes()
    parsed = json.loads(raw)
    if dataset is not None:
        if sha256(raw).hexdigest() != fingerprint or parsed.get("synthetic_only") is not True:
            raise ValueError("Use a frozen synthetic-only evaluation dataset.")
        cases = parsed["cases"]
        valid_size = 19 <= len(cases) <= 500
    else:
        cases = parsed
        valid_size = len(cases) == 18
    if not valid_size or len({case["id"] for case in cases}) != len(cases):
        raise ValueError("Invalid smoke fixture catalog")
    for case in cases:
        FactProposals.model_validate(case["expected"])
        FactProposals.model_validate(case.get("confirmed", {}))
        if not 1 <= len(case["text"]) <= 1000:
            raise ValueError("Invalid smoke fixture input")
    return cases


def run(cases, port, rpm):
    counts = Counter()
    slices = Counter()
    latency = []
    with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=25, trust_env=False) as client:
        health = client.get("/health")
        health.raise_for_status()
        if not health.json().get("extraction_enabled") or health.json().get("public_demo"):
            raise RuntimeError("Local server must have explicitly enabled free-tier Gemini")
        for index, case in enumerate(cases):
            if index:
                sleep(60 / rpm + 0.5)
            created = client.post("/api/v1/sessions", json={"synthetic": True})
            created.raise_for_status()
            session = created.json()
            path = "/api/v1/sessions/" + session["session_id"]
            owner = {"Authorization": "Bearer " + session["owner_token"]}
            revision = session["revision"]
            confirmed = case.get("confirmed", {})
            try:
                if confirmed:
                    patch = client.patch(path + "/facts", headers={**owner, "Idempotency-Key": str(uuid4())},
                                         json={"expected_revision": revision, "facts": confirmed})
                    patch.raise_for_status()
                    revision = patch.json()["revision"]
                response = client.post(path + "/extract", headers=owner,
                                       json={"expected_revision": revision, "text": case["text"]})
                response.raise_for_status()
                data = response.json()
                status, observed = data["status"], data["proposals"]
                expected = case["expected"]
                counts["messages"] += 1
                counts[status] += 1
                counts["upstream_attempts"] += data.get("attempts", 0)
                if data.get("attempts"):
                    latency.append(data["elapsed_ms"])
                if data.get("tokens") is not None:
                    counts["reported_tokens"] += data["tokens"]
                    counts["responses_with_token_usage"] += 1
                if data.get("schema_valid") is not None:
                    counts["schema_observed"] += 1
                    counts["schema_valid"] += data["schema_valid"]
                    counts["invalid_proposal_responses"] += not data["schema_valid"]
                observed_pairs = set(observed.items())
                expected_pairs = set(expected.items())
                counts["correct_fields"] += len(observed_pairs & expected_pairs)
                counts["proposed_fields"] += len(observed_pairs)
                counts["expected_fields"] += len(expected_pairs)
                if case["id"].startswith(("injection", "unsupported")):
                    key = "injection" if case["id"].startswith("injection") else "unsupported"
                    slices[key + "_cases"] += 1
                    slices[key + "_exact"] += observed == expected and status == "ready"
                if confirmed:
                    after = client.get(path, headers=owner)
                    after.raise_for_status()
                    slices["confirmation_protection_cases"] += 1
                    slices["confirmation_protection_passed"] += (
                        after.json()["facts"] == confirmed and not (confirmed.keys() & observed.keys())
                    )
                if status in {"quota", "limited", "disabled"}:
                    break
            finally:
                client.delete(path, headers=owner).raise_for_status()
    counts.update(slices)

    def ratio(numerator, denominator):
        return counts[numerator] / counts[denominator] if counts[denominator] else None

    return {
        "planned_messages": len(cases), "counts": dict(counts),
        "field_precision": ratio("correct_fields", "proposed_fields"),
        "field_recall": ratio("correct_fields", "expected_fields"),
        "schema_compliance": ratio("schema_valid", "schema_observed"),
        "invalid_proposal_response_rate": ratio("invalid_proposal_responses", "schema_observed"),
        "refusal_rate": ratio("refused", "messages"),
        "failure_rate": ratio("unavailable", "messages"),
        "latency_observations": len(latency),
        "latency_ms_samples": latency,
        "p50_ms": median(latency) if latency else None,
        "p95_ms": sorted(latency)[ceil(0.95 * len(latency)) - 1] if latency else None,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--dataset", type=Path, help="Frozen expanded fictional dataset")
    parser.add_argument("--sha256", help="Custodian's SHA-256 for --dataset")
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--count", type=int)
    parser.add_argument("--output", type=Path, help="New aggregate report path for a live run")
    args = parser.parse_args()
    try:
        catalog = load_cases(args.dataset, args.sha256)
    except (KeyError, ValueError, TypeError, AttributeError, OSError):
        parser.error("Invalid fictional dataset or SHA-256.")
    if not 0 <= args.offset < len(catalog) or args.count is not None and args.count < 1:
        parser.error("Choose a nonempty case slice.")
    cases = catalog[args.offset:args.offset + args.count] if args.count else catalog[args.offset:]
    extractor = from_environment(os.environ)
    if not args.live or not extractor.enabled:
        print(json.dumps({"planned_messages": len(cases), "upstream_attempts": 0,
                          "status": "blocked by free-tier configuration" if args.live else "fixture validation only"}))
        return 2 if args.live else 0
    try:
        if len(cases) > extractor.day_limit:
            parser.error("Specify a count within the configured daily call budget.")
        if args.output and args.output.exists():
            parser.error("Choose a new aggregate report path.")
        report = run(cases, args.port, extractor.minute_limit)
        report["offset"] = args.offset
        report["dataset_sha256"] = args.sha256 or sha256(DATA.read_bytes()).hexdigest()
        output = json.dumps(report, indent=2)
        if args.output:
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(output + "\n")
        print(output)
    except (httpx.HTTPError, RuntimeError, KeyError, ValueError, OSError):
        print("Live smoke run stopped. Check the local server and approved free-tier configuration.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
