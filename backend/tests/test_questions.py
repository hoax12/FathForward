from datetime import date
from pathlib import Path
import tempfile
import unittest

from policy.engine import Facts, load_policy, screen
from policy.question_benchmark import compare, simulate
from policy.questions import dependencies, select_question

DAY = date(2026, 12, 3)
ELECTRIC = """program: test-electric
version: test.1
title: Fictional electric example
mode: draft
sources: [https://example.org/synthetic-fixture]
effective_from: 2026-01-01
effective_through: 2026-12-31
provider: {op: eq, fact: electricity_provider, value: sce, label: Electric service}
eligibility:
  op: all
  rules:
    - {op: eq, fact: primary_residence, value: true, label: Primary residence}
    - {op: income_at_most, limits: [40000, 50000], additional: 10000, label: Synthetic limit}
"""


class QuestionTests(unittest.TestCase):
    def load(self, content):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "policy.yaml"
            path.write_text(content, encoding="utf-8")
            return load_policy(path)

    def test_dependency_paths_priorities_skips_and_stop(self):
        electric = self.load(ELECTRIC)
        gas = self.load(ELECTRIC.replace("test-electric", "test-gas").replace(
            "Fictional electric", "Fictional gas").replace(
            "electricity_provider, value: sce", "gas_provider, value: socalgas"))
        self.assertIn(("annual_income", "eligibility.1", "test-electric"),
                      {(item.fact, item.rule, item.program) for item in dependencies(electric)})
        known = Facts(county="Los Angeles", electricity_provider="sce", gas_provider="socalgas")
        question = select_question([electric, gas], known, set(), DAY, preview=True)
        self.assertEqual(question["fact"], "primary_residence")
        self.assertEqual(len(question["programs"]), 2)
        question = select_question([electric, gas], known, {"primary_residence"}, DAY, preview=True)
        self.assertEqual(question["fact"], "household_size")
        false = known.model_copy(update={"primary_residence": False})
        self.assertIsNone(select_question([electric, gas], false, set(), DAY, preview=True))
        self.assertIsNone(select_question([electric], known, set(), DAY))
        self.assertIsNone(select_question([electric], known, set(), date(2027, 1, 1), preview=True))
        self.assertIsNone(select_question([electric], known, {"household_size", "annual_income",
                                                             "primary_residence"}, DAY, preview=True))

    def test_threshold_conditional_and_addition_without_selector_edits(self):
        answers = {"county": "Los Angeles", "electricity_provider": "sce", "gas_provider": "socalgas",
                   "primary_residence": True, "household_size": 2, "annual_income": 50001,
                   "dependent_claim": "none"}
        electric = self.load(ELECTRIC)
        raised = self.load(ELECTRIC.replace("50000", "50001"))
        conditional = self.load(ELECTRIC.replace("50000", "50001") + """
    - op: any
      rules:
        - {op: eq, fact: dependent_claim, value: none, label: No dependent claim}
        - op: all
          rules:
            - {op: eq, fact: dependent_claim, value: spouse, label: Spouse exception}
            - {op: eq, fact: care_benefit, value: true, label: Synthetic exception evidence}
""")
        gas = self.load(ELECTRIC.replace("test-electric", "test-gas").replace(
            "Fictional electric", "Fictional gas").replace(
            "electricity_provider, value: sce", "gas_provider, value: socalgas"))
        for strategy in ("static", "adaptive"):
            partial, base, _ = simulate([electric], answers, DAY, strategy)
            self.assertEqual(screen(electric, partial, DAY, preview=True).disposition, "false")
            partial, updated, _ = simulate([raised], answers, DAY, strategy)
            self.assertEqual(screen(raised, partial, DAY, preview=True).disposition, "true")
            self.assertEqual(set(base), set(updated))
            partial, expanded, _ = simulate([conditional, gas], answers, DAY, strategy)
            self.assertIn("dependent_claim", expanded)
            self.assertIn("gas_provider", expanded)
            self.assertNotIn("care_benefit", expanded)
            self.assertEqual(screen(conditional, partial, DAY, preview=True).disposition, "true")
            self.assertEqual(screen(gas, partial, DAY, preview=True).disposition, "false")

    def test_question_baselines_keep_expected_decisions(self):
        results = compare()
        for strategy in ("static", "adaptive"):
            self.assertEqual(results[strategy]["cases"], 40)
            self.assertEqual(results[strategy]["agreements"], 40)
