from datetime import date
from itertools import product
from pathlib import Path
import tempfile
import unittest

from hypothesis import given, strategies as st
from pydantic import ValidationError
import yaml

from policy.benchmark import DEFINITIONS, evaluate
from policy.engine import Compare, Facts, Group, Income, Policy, Truth, check, combine, load_policy, screen

DAY = date(2026, 12, 3)


class EngineTests(unittest.TestCase):
    def test_truth_tables(self):
        states = tuple(Truth)
        expected = {
            "all": "true false unknown false false false unknown false unknown",
            "any": "true true true true false unknown true unknown unknown",
        }
        for op, values in expected.items():
            for operands, outcome in zip(product(states, repeat=2), values.split(), strict=True):
                with self.subTest(op=op, operands=operands):
                    self.assertEqual(combine(op, list(operands)), Truth(outcome))
        self.assertEqual([combine("not", [state]).value for state in states],
                         ["false", "true", "unknown"])
        for precondition, clause in product(states, repeat=2):
            self.assertEqual(combine("when", [precondition, clause]),
                             clause if precondition == Truth.TRUE else Truth.UNKNOWN)

    @given(st.lists(st.sampled_from(tuple(Truth)), min_size=1, max_size=12))
    def test_combinator_order_and_de_morgan(self, values):
        for op in ("all", "any"):
            self.assertEqual(combine(op, values), combine(op, list(reversed(values))))
        self.assertEqual(combine("not", [combine("all", values)]),
                         combine("any", [combine("not", [value]) for value in values]))

    @given(st.integers(0, 100_000), st.integers(0, 100_000))
    def test_income_limit_is_inclusive_and_monotonic(self, income, increase):
        facts = Facts(household_size=2, annual_income=income)
        low = Income(op="income_at_most", limits=[40_000, 50_000], additional=0, label="Test cap")
        high = low.model_copy(update={"limits": [40_000, 50_000 + increase]})
        self.assertEqual(check(low, facts)[0], Truth.TRUE if income <= 50_000 else Truth.FALSE)
        if check(low, facts)[0] == Truth.TRUE:
            self.assertEqual(check(high, facts)[0], Truth.TRUE)

    def test_effective_date_boundaries_and_approval(self):
        policy = load_policy(DEFINITIONS / "sce-care.yaml")
        facts = Facts(county="Los Angeles", electricity_provider="sce",
                      electric_account="active_direct_in_name", electric_meter="individual",
                      primary_residence=True, dependent_claim="none", care_benefit=True)
        for current in (date(2026, 6, 1), date(2027, 5, 31)):
            self.assertEqual(screen(policy, facts, current).disposition, "referral")
            self.assertEqual(screen(policy, facts, current, preview=True).disposition, "true")
        for stale in (date(2026, 5, 31), date(2027, 6, 1)):
            self.assertEqual(screen(policy, facts, stale, approved=True).disposition, "referral")
            self.assertEqual(screen(policy, Facts(), stale, preview=True).disposition, "referral")
        self.assertEqual(screen(policy, Facts(), DAY, preview=True).disposition, "unknown")
        referral = load_policy(DEFINITIONS / "liheap.yaml")
        self.assertEqual(screen(referral, Facts(), DAY, preview=True).disposition, "referral")

    def test_synthetic_policy_changes(self):
        provider = Compare(op="eq", fact="electricity_provider", value="sce", label="Test provider")
        first = Policy(program="synthetic-example", version="test.1", title="Synthetic example",
                       mode="draft", effective_from=DAY, effective_through=DAY,
                       sources=["https://example.org/synthetic-test"], provider=provider,
                       eligibility=Income(op="income_at_most", limits=[50_000], additional=0,
                                          label="Synthetic income requirement"))
        facts = Facts(county="Los Angeles", electricity_provider="sce", household_size=1, annual_income=50_001)
        self.assertEqual(screen(first, facts, DAY, preview=True).disposition, "false")
        second = first.model_copy(update={"version": "test.2", "eligibility": first.eligibility.model_copy(
            update={"limits": [50_001]})})
        self.assertEqual(screen(second, facts, DAY, preview=True).disposition, "true")
        conditional = Group(op="any", rules=[
            Compare(op="eq", fact="recent_unemployment", value=False, label="No recent unemployment"),
            Group(op="all", rules=[
                Compare(op="eq", fact="recent_unemployment", value=True, label="Recent unemployment"),
                Compare(op="eq", fact="primary_residence", value=True, label="Primary residence"),
            ]),
        ])
        new = Policy.model_validate({
            **second.model_dump(), "program": "synthetic-overlap", "version": "test.1",
            "eligibility": Group(op="all", rules=[second.eligibility, conditional]),
        })
        recent = facts.model_copy(update={"recent_unemployment": True})
        self.assertEqual(screen(new, recent, DAY, preview=True).disposition, "unknown")
        confirmed = recent.model_copy(update={"primary_residence": True})
        self.assertEqual(screen(new, confirmed, DAY, preview=True).disposition, "true")
        self.assertEqual(screen(second, recent, DAY, preview=True).disposition, "true")

    def test_rejects_yaml_tags_alias_duplicates_unknown_operations_and_large_documents(self):
        examples = [
            "a: !!python/name:os.system",
            "a: &value 1\nb: *value",
            "program: duplicate\nprogram: duplicate",
            "[" * 25 + "]" * 25,
            "#" * 32769,
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "policy.yaml"
            for raw in examples:
                with self.subTest(raw=raw[:30]):
                    path.write_text(raw, encoding="utf-8")
                    with self.assertRaises((yaml.YAMLError, ValueError)):
                        load_policy(path)
        with self.assertRaises(ValidationError):
            Group(op="all", rules=[{"op": "call", "fact": "annual_income"}])

    def test_development_benchmark(self):
        total, failures = evaluate("development")
        self.assertEqual(total, 40)
        self.assertEqual(failures, [])
