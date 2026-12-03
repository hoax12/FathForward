import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import main
from graph.traversal import evaluate_criterion
from schemas import IntakeProfile


class PhaseZeroTests(unittest.TestCase):
    def setUp(self):
        self.client = self.enterContext(TestClient(main.app))

    def submit(self, **changes):
        profile = {
            "location": {"county": "Los Angeles", "city": "Los Angeles"},
            "income_band": "20-35k",
            "employment_status": "employee",
            "urgent_needs": ["utilities"],
            **changes,
        }
        response = self.client.post("/api/intake", json=profile)
        self.assertEqual(response.status_code, 200)
        session = response.json()
        return (f"/api/results/{session['session_id']}",
                {"Authorization": f"Bearer {session['owner_token']}"})

    def result(self, **changes):
        path, headers = self.submit(**changes)
        response = self.client.get(path, headers=headers)
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_mandatory_criteria_gate_matches_and_guidance(self):
        for needs in (None, [], ["food"]):
            with self.subTest(needs=needs):
                result = self.result(urgent_needs=needs)
                self.assertNotIn("prog_211la_utilities_001",
                                 {m["program_id"] for m in result["ranked_matches"]})
                self.assertNotIn("prog_211la_utilities_001",
                                 {step["program_id"] for step in result["action_plan"]})
        self.assertIsNone(evaluate_criterion(IntakeProfile(), "urgent_needs", "contains", "utilities"))
        self.assertIs(evaluate_criterion(IntakeProfile(urgent_needs=[]), "urgent_needs",
                                         "contains", "utilities"), False)

    def test_needs_vocabulary(self):
        profile = IntakeProfile(urgent_needs=[" Cash Flow ", "Rent", "Legal"])
        for need in ("cashflow", "housing", "legal"):
            self.assertTrue(evaluate_criterion(profile, "urgent_needs", "contains", need))
        self.assertFalse(evaluate_criterion(profile, "urgent_needs", "contains", "licensing"))
        self.assertTrue(evaluate_criterion(IntakeProfile(urgent_needs=["licensing"]),
                                           "urgent_needs", "contains", "licensing"))
        result = self.result(urgent_needs=["rent", "licensing"])
        ids = {m["program_id"] for m in result["ranked_matches"]}
        self.assertIn("prog_lahsa_shelter_002", ids)
        self.assertIn("prog_gobiz_fee_001", ids)

    def test_county_scope(self):
        for county in ("Orange", None):
            result = self.result(location={"city": "Irvine", "zip_code": "92612", "county": county})
            self.assertFalse(result["ranked_matches"])
            self.assertFalse(result["action_plan"])
            self.assertTrue(result["fairness_flags"])
        result = self.result(location={"county": " los angeles county "})
        self.assertIn("prog_211la_utilities_001", {m["program_id"] for m in result["ranked_matches"]})

    def test_no_misleading_verification_or_agency_metadata(self):
        fixtures = self.client.app.state.programs
        self.assertEqual(len(fixtures), 15)
        result = self.result()
        self.assertEqual(result["data_kind"], "synthetic")
        self.assertTrue(result["ranked_matches"])
        for match in result["ranked_matches"]:
            self.assertEqual(match["data_kind"], "synthetic")
            for field in ("org_name", "data_verified_date", "source_url", "application_url"):
                self.assertNotIn(field, match)

    def test_keyless_intake_and_minimized_results(self):
        with patch.dict(os.environ, {}, clear=True):
            result = self.result(free_text="private synthetic marker",
                                 extracted_attributes={"unknown": "private synthetic marker"})
        self.assertIn("prog_211la_utilities_001", {m["program_id"] for m in result["ranked_matches"]})
        self.assertNotIn("private synthetic marker", str(result))

    def test_ownership_overwrite_and_deletion(self):
        path, headers = self.submit()
        for invalid in ({}, {"Authorization": "Bearer wrong"}):
            self.assertEqual(self.client.get(path, headers=invalid).status_code, 404)
            self.assertEqual(self.client.delete(path, headers=invalid).status_code, 404)
        other_path, other_headers = self.submit(session_id=path.rsplit("/", 1)[-1])
        self.assertNotEqual(path, other_path)
        self.assertEqual(self.client.get(path, headers=other_headers).status_code, 404)
        response = self.client.get(path, headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertEqual(self.client.delete(path, headers=headers).status_code, 204)
        self.assertEqual(self.client.get(path, headers=headers).status_code, 404)

    def test_expiry(self):
        with patch("main.monotonic", return_value=100):
            path, headers = self.submit()
        with patch("main.monotonic", return_value=100 + main.SESSION_TTL_SECONDS):
            self.assertEqual(self.client.get(path, headers=headers).status_code, 404)
            self.assertNotIn(path.rsplit("/", 1)[-1], main.sessions)

    def test_capacity_is_bounded(self):
        with patch("main.MAX_SESSIONS", 1):
            path, headers = self.submit()
            self.assertEqual(self.client.post("/api/intake", json={}).status_code, 503)
            self.assertEqual(self.client.delete(path, headers=headers).status_code, 204)
            self.submit()

    def test_validation_and_internal_errors_are_sanitized(self):
        marker = "private synthetic marker"
        response = self.client.post("/api/intake", json={"income_band": marker})
        self.assertEqual(response.status_code, 422)
        self.assertNotIn(marker, response.text)
        with patch("main.build_routing_result", side_effect=ValueError(marker)):
            with self.assertLogs("main", level="ERROR") as log:
                response = self.client.post("/api/intake", json={})
        self.assertEqual(response.status_code, 500)
        self.assertNotIn(marker, response.text + str(log.output))
