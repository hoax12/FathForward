"""Offline comparison against the frozen development labels."""

from dataclasses import dataclass, asdict
from datetime import date
import json

from policy.benchmark import DEFINITIONS, load_cases
from policy.engine import Facts, load_policy, screen
from policy.questions import select_question


@dataclass
class Totals:
    cases: int = 0
    prompts: int = 0
    skipped: int = 0
    agreements: int = 0


def simulate(policies, known_answers: dict, as_of: date, strategy: str):
    facts, skipped, asked = Facts(), set(), []
    while question := select_question(policies, facts, skipped, as_of, strategy=strategy, preview=True):
        name = question["fact"]
        if name in asked:
            raise AssertionError(f"Repeated question: {name}")
        asked.append(name)
        answer = known_answers.get(name)
        if answer is None:
            skipped.add(name)
        else:
            facts = Facts.model_validate({**facts.model_dump(), name: answer})
    return facts, asked, skipped


def compare():
    scenarios, labels = load_cases()
    catalog = {p.program: p for p in map(load_policy, DEFINITIONS.glob("*.yaml"))}
    totals = {strategy: Totals() for strategy in ("static", "adaptive")}
    for case in scenarios:
        if case["split"] != "development":
            continue
        as_of = date.fromisoformat(case["as_of"])
        policy = catalog[case["program"]]
        for strategy, tally in totals.items():
            facts, asked, skipped = simulate(list(catalog.values()), case["facts"], as_of, strategy)
            tally.cases += 1
            tally.prompts += len(asked)
            tally.skipped += len(skipped)
            if screen(policy, facts, as_of, preview=True).disposition == labels[case["id"]]["expected"]:
                tally.agreements += 1
    return {strategy: asdict(tally) for strategy, tally in totals.items()}


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
