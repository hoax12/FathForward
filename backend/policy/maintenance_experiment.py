"""Isolated YAML maintenance exercise using only the fictional catalog."""

from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from policy.benchmark import ROOT
from policy.engine import load_policy, screen
from policy.question_benchmark import simulate

DEMO = Path(__file__).with_name("demo_definitions")
AS_OF = date(2026, 12, 3)
ANSWERS = {
    "county": "Los Angeles", "electricity_provider": "sce", "gas_provider": "socalgas",
    "primary_residence": True, "household_size": 2, "annual_income": 41500,
    "electric_meter": "shared", "gas_account": "active_direct_in_name",
}


def run():
    electric = (DEMO / "demo-electric.yaml").read_text(encoding="utf-8")
    gas = (DEMO / "demo-gas.yaml").read_text(encoding="utf-8")
    versioned = electric.replace("synthetic.1", "synthetic.2")
    conditional = versioned + (
        "    - {op: eq, fact: electric_meter, value: individual, label: Fictional meter condition}\n"
    )
    variants = (
        ("baseline", {"demo-electric.yaml": electric}, {"demo-electric": "true"}),
        ("threshold", {"demo-electric.yaml": versioned.replace("42000", "41000")}, {"demo-electric": "false"}),
        ("conditional", {"demo-electric.yaml": conditional}, {"demo-electric": "false"}),
        ("overlap", {"demo-electric.yaml": electric, "demo-gas.yaml": gas},
         {"demo-electric": "true", "demo-gas": "true"}),
    )
    results = []
    with TemporaryDirectory() as folder:
        for change, documents, expected in variants:
            policies = []
            for name, content in documents.items():
                path = Path(folder) / name
                path.write_text(content, encoding="utf-8")
                policies.append(load_policy(path))
            for strategy in ("static", "adaptive"):
                facts, asked, skipped = simulate(policies, ANSWERS, AS_OF, strategy)
                observed = {p.program: screen(p, facts, AS_OF).disposition for p in policies}
                if observed != expected:
                    raise AssertionError(f"Unexpected synthetic result for {change}/{strategy}")
                results.append({"variant": change, "strategy": strategy, "files": list(documents),
                                "questions": asked, "skipped": sorted(skipped), "expected": expected,
                                "observed": observed})
    return results


if __name__ == "__main__":
    path = ROOT / "benchmark/phase4/maintenance.json"
    path.write_text(json.dumps(run(), indent=2) + "\n", encoding="utf-8")
    print("Saved 8 strategy runs across 4 fictional catalogs.")
