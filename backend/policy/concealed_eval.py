"""Custodian-only evaluation. Keep packets and aggregate output outside the checkout."""

import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from policy.benchmark import ROOT
from policy.engine import Facts, load_policy, screen
from policy.questions import PROMPTS, select_question


class Case(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    as_of: date
    programs: dict[str, str] = Field(min_length=1)
    answers: Facts
    corrections: list[Facts] = Field(default_factory=list, max_length=12)


class Label(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    program: str
    version: str
    expected: str = Field(pattern=r"^(true|false|unknown|referral)$")
    human_verification: bool
    source_locator: str = Field(min_length=1)
    rationale: str = Field(min_length=1)


def private(path: Path) -> Path:
    resolved = path.resolve()
    if resolved.is_relative_to(ROOT.resolve()):
        raise ValueError("Keep the sealed evaluation artifacts outside the repository.")
    return resolved


def load_packet(packet: Path):
    packet = private(packet)
    manifest = json.loads((packet / "manifest.json").read_text(encoding="utf-8"))
    definitions = tuple(sorted((packet / "policies").glob("*.yaml")))
    files = [packet / name for name in ("cases.json", "labels.json")] + list(definitions)
    if len(manifest) != len(files) or not definitions:
        raise ValueError("The sealed manifest is incomplete.")
    for path in files:
        private(path)
        if sha256(path.read_bytes()).hexdigest() != manifest.get(path.relative_to(packet).as_posix()):
            raise ValueError("A sealed input does not match its hash.")
    policies = {}
    for path in definitions:
        policy = load_policy(path)
        key = (policy.program, policy.version)
        if key in policies:
            raise ValueError("A pinned policy version is duplicated.")
        policies[key] = policy
    cases = [Case.model_validate(value) for value in json.loads(files[0].read_bytes())]
    labels = [Label.model_validate(value) for value in json.loads(files[1].read_bytes())]
    if len(cases) != 24 or len({case.id for case in cases}) != 24:
        raise ValueError("Provide 24 unique concealed cases.")
    expected = {(case.id, program, version) for case in cases for program, version in case.programs.items()}
    actual = {(label.id, label.program, label.version): label for label in labels}
    if set(actual) != expected or len(actual) != len(labels):
        raise ValueError("Use exactly one label for each case and pinned program.")
    if any(label.human_verification and label.expected != "referral" for label in labels):
        raise ValueError("Human-verification labels must be referrals.")
    return cases, actual, policies


def replay(case, policies, strategy):
    facts = Facts()
    oracle = case.answers.model_dump()
    asked, skipped = [], set()
    confirmed_changes = 0

    def interview():
        nonlocal facts
        while prompt := select_question(policies, facts, skipped, case.as_of, strategy=strategy, preview=True):
            name = prompt["fact"]
            asked.append(name)
            if oracle[name] is None:
                skipped.add(name)
            else:
                facts = Facts.model_validate({**facts.model_dump(), name: oracle[name]})

    interview()
    for correction in case.corrections:
        delta = correction.model_dump(exclude_unset=True)
        oracle.update(delta)
        for name, value in delta.items():
            if getattr(facts, name) is not None and getattr(facts, name) != value:
                confirmed_changes += 1
                facts = Facts.model_validate({**facts.model_dump(), name: value})
            if value is None:
                skipped.add(name)
            else:
                skipped.discard(name)
        interview()
    return facts, asked, confirmed_changes


def evaluate(packet):
    cases, labels, policies = load_packet(packet)
    result = {}
    for strategy in ("static", "adaptive", "categorical_first"):
        rows = []
        questions = sensitive = corrections = 0
        for case in cases:
            pinned = [policies[(p, v)] for p, v in case.programs.items()]
            facts, asked, corrected = replay(case, pinned, strategy)
            questions += len(asked)
            sensitive += sum(bool(PROMPTS[name].sensitivity) for name in asked)
            corrections += corrected
            for policy in pinned:
                label = labels[(case.id, policy.program, policy.version)]
                disposition = screen(policy, facts, case.as_of, preview=True).disposition
                rows.append({"expected": label.expected, "observed": disposition,
                             "human_verification": label.human_verification})
        cohorts = {}
        for name, needs_review in (("reference", False), ("human_verification", True)):
            selected = [row for row in rows if row["human_verification"] == needs_review]
            cohorts[name] = {
                "target_decisions": len(selected),
                "matched": sum(row["expected"] == row["observed"] for row in selected),
                "definitive": sum(row["observed"] in {"true", "false"} for row in selected),
                "false_positive": sum(row["expected"] == "false" and row["observed"] == "true" for row in selected),
                "false_negative": sum(row["expected"] == "true" and row["observed"] == "false" for row in selected),
                "expected_positive": sum(row["expected"] == "true" for row in selected),
                "expected_negative": sum(row["expected"] == "false" for row in selected),
                "abstention_reference": sum(row["expected"] in {"unknown", "referral"} for row in selected),
                "correct_abstention": sum(row["expected"] == row["observed"]
                                         and row["expected"] in {"unknown", "referral"} for row in selected),
            }
        result[strategy] = {"cases": len(cases), "questions": questions, "sensitive_questions": sensitive,
                            "corrections": corrections, "cohorts": cohorts}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--packet", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        target = private(args.output)
        data = evaluate(args.packet)
        with target.open("x", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2)
            stream.write("\n")
        print("Wrote concealed-evaluation aggregates.")
    except (OSError, ValueError, KeyError, TypeError):
        parser.exit(2, "Sealed evaluation could not run. Verify private paths, packet schema, hashes and policy versions.\n")
