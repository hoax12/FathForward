import unittest

from ai.proposals import FactProposals
from policy.comparative_eval import compare
from policy.maintenance_experiment import run
from storage.demo import EXTRACTION_EXAMPLES


class PhaseFourTests(unittest.TestCase):
    def test_shadow_policy_preserves_labels_and_old_question_counts(self):
        snapshot = compare()
        expected = {"static": 459, "adaptive": 461, "categorical_first": 459}
        for key, prompts in expected.items():
            summary = snapshot[key]["summary"]
            self.assertEqual(summary["development"]["questions"], prompts)
            self.assertEqual(summary["all"]["exact_dispositions"], 60)
            self.assertEqual(summary["human_verification_only"]["correct_abstention"], 7)
        prior = snapshot["adaptive"]["cases"]
        candidate = snapshot["categorical_first"]["cases"]
        self.assertEqual(
            [a["id"] for a, b in zip(prior, candidate, strict=True) if len(a["questions"]) != len(b["questions"])],
            ["LA-048", "LA-049"],
        )
        self.assertIsNone(snapshot["llm_only"]["metrics"])

    def test_policy_changes_match_expected_outcomes(self):
        results = run()
        self.assertEqual(len(results), 8)
        self.assertEqual({row["variant"] for row in results}, {"baseline", "threshold", "conditional", "overlap"})
        self.assertTrue(all(row["observed"] == row["expected"] for row in results))

    def test_server_demo_proposals_use_allowlisted_fact_values(self):
        self.assertEqual(len(EXTRACTION_EXAMPLES), 3)
        for example in EXTRACTION_EXAMPLES:
            validated = FactProposals.model_validate(example["proposals"]).model_dump(exclude_none=True)
            self.assertEqual(validated, example["proposals"])
