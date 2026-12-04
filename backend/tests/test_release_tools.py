from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ai.live_smoke import load_cases as smoke_cases
from policy.benchmark import DEFINITIONS, ROOT, load_cases
from policy.concealed_eval import evaluate, load_packet
from policy.engine import load_policy


class ReleaseToolsTests(unittest.TestCase):
    def test_visible_fixture_exercises_sealed_harness_without_changing_labels(self):
        cases, labels = load_cases()
        selected = cases[:24]
        with TemporaryDirectory() as folder:
            packet = Path(folder)
            (packet / "policies").mkdir()
            policies = {}
            for definition in DEFINITIONS.glob("*.yaml"):
                policy = load_policy(definition)
                if policy.program in {row["program"] for row in selected}:
                    policies[policy.program] = policy.version
                    (packet / "policies" / definition.name).write_bytes(definition.read_bytes())
            inputs = [{"id": item["id"], "as_of": item["as_of"],
                       "programs": {item["program"]: policies[item["program"]]}, "answers": item["facts"]}
                      for item in selected]
            reference = [{"id": item["id"], "program": item["program"],
                          "version": policies[item["program"]], "expected": labels[item["id"]]["expected"],
                          "human_verification": labels[item["id"]]["human_verification"],
                          "source_locator": "Existing visible reference fixture",
                          "rationale": labels[item["id"]]["basis"]} for item in selected]
            for name, data in (("cases.json", inputs), ("labels.json", reference)):
                (packet / name).write_text(json.dumps(data), encoding="utf-8")
            manifest = {path.relative_to(packet).as_posix(): sha256(path.read_bytes()).hexdigest()
                        for path in sorted(packet.rglob("*")) if path.is_file()}
            (packet / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            measured = evaluate(packet)
            self.assertEqual(measured["static"]["cases"], 24)
            self.assertEqual(measured["adaptive"]["cohorts"]["reference"]["matched"], 24)
            with (packet / "labels.json").open("a", encoding="utf-8") as stream:
                stream.write("\n")
            with self.assertRaises(ValueError):
                load_packet(packet)

    def test_concealed_packet_cannot_be_read_from_the_repo(self):
        with self.assertRaises(ValueError):
            load_packet(ROOT / "benchmark")

    def test_expanded_extraction_fixture_requires_synthetic_marker_and_hash(self):
        baseline = smoke_cases()
        catalog = baseline + [{**baseline[0], "id": "validation-replay"}]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "cases.json"
            raw = json.dumps({"synthetic_only": True, "cases": catalog}).encode()
            path.write_bytes(raw)
            self.assertEqual(len(smoke_cases(path, sha256(raw).hexdigest())), 19)
            with self.assertRaises(ValueError):
                smoke_cases(path, "0" * 64)
