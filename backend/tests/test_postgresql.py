from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic, sleep
import unittest
from unittest.mock import patch
from uuid import UUID, uuid4
import httpx

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from storage import service
from ai.proposals import Extractor, OpenAIProvider
from storage.api import build_router
from storage.models import (
    Fact, FactRevision, HouseholdSession, Mutation, QuestionEvent, ScreeningDecision, SessionPolicy,
)


@unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "Set TEST_DATABASE_URL to migrated PostgreSQL")
class PostgreSQLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        url = os.environ["TEST_DATABASE_URL"]
        cls.engine = create_engine(url, hide_parameters=True)
        cls.addClassCleanup(cls.engine.dispose)
        app = FastAPI()
        app.include_router(build_router(url, frozenset()))
        cls.client = cls.enterClassContext(TestClient(app))

    def setUp(self):
        self.created = []
        self.addCleanup(self.clear_sessions)

    def clear_sessions(self):
        for path, owner in self.created:
            self.client.delete(path, headers=owner)

    def create(self):
        response = self.client.post("/api/v1/sessions", json={"synthetic": True})
        self.assertEqual(response.status_code, 201, response.text)
        data = response.json()
        path = f"/api/v1/sessions/{data['session_id']}"
        owner = {"Authorization": f"Bearer {data['owner_token']}"}
        self.created.append((path, owner))
        return path, owner, UUID(data["session_id"])

    def facts(self, path, owner, revision, payload, key=None):
        return self.client.patch(path + "/facts", headers={**owner, "Idempotency-Key": str(key or uuid4())},
                                 json={"expected_revision": revision, "facts": payload})

    def count(self, model, session_id):
        with Session(self.engine) as db:
            return db.scalar(select(func.count()).select_from(model).where(model.session_id == session_id))

    def test_ownership_idempotency_history_and_cascade_delete(self):
        path, owner, session_id = self.create()
        self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(self.facts(path, {}, 0, {"county": "Los Angeles"}).status_code, 404)
        self.assertEqual(self.client.delete(path, headers={"Authorization": "Bearer invalid"}).status_code, 404)
        key = uuid4()
        initial = {"county": "Los Angeles", "electricity_provider": "sce", "gas_provider": "socalgas"}
        self.assertEqual(self.facts(path, owner, 0, initial, key).json(), {"revision": 1})
        self.assertEqual(self.facts(path, owner, 0, initial, key).json(), {"revision": 1})
        self.assertEqual(self.facts(path, owner, 0, {"county": "outside"}, key).status_code, 409)
        self.assertEqual(self.facts(path, owner, 0, {"county": "outside"}).status_code, 409)
        self.assertEqual(self.facts(path, owner, 1, {"electricity_provider": None}).json(), {"revision": 2})
        self.assertEqual(self.count(Fact, session_id), 3)
        self.assertEqual(self.count(FactRevision, session_id), 4)
        snapshot = self.client.get(path, headers=owner).json()
        self.assertEqual(snapshot["revision"], 2)
        self.assertEqual(snapshot["facts"], {**initial, "electricity_provider": None})
        self.assertEqual(len(snapshot["policies"]), 5)
        question = {"expected_revision": 2, "fact": "electricity_provider", "event": "shown"}
        question_headers = {**owner, "Idempotency-Key": str(uuid4())}
        for _ in range(2):
            self.assertEqual(self.client.post(path + "/questions", headers=question_headers, json=question).status_code, 200)
        self.assertEqual(self.count(QuestionEvent, session_id), 1)
        screen_headers = {**owner, "Idempotency-Key": str(uuid4())}
        for _ in range(2):
            response = self.client.post(path + "/screen", headers=screen_headers, json={"expected_revision": 2})
            self.assertEqual(response.status_code, 200)
            self.assertEqual({d["disposition"] for d in response.json()["decisions"]}, {"referral"})
        self.assertEqual(self.count(ScreeningDecision, session_id), 5)
        self.assertEqual(self.client.delete(path, headers=owner).status_code, 204)
        self.assertEqual(self.facts(path, owner, 2, initial).status_code, 404)
        for model in (Fact, FactRevision, QuestionEvent, ScreeningDecision, Mutation, SessionPolicy):
            self.assertEqual(self.count(model, session_id), 0)

    def test_expiry_blocks_owner_and_purge_removes_private_rows(self):
        path, owner, session_id = self.create()
        self.assertEqual(self.facts(path, owner, 0, {"county": "Los Angeles"}).status_code, 200)
        with Session(self.engine) as db, db.begin():
            db.execute(update(HouseholdSession).where(HouseholdSession.id == session_id).values(
                expires_at=service.utc_now() - timedelta(seconds=1)))
        self.assertEqual(self.facts(path, owner, 1, {"county": "Los Angeles"}).status_code, 404)
        self.assertEqual(self.client.delete(path, headers=owner).status_code, 404)
        with Session(self.engine) as db, db.begin():
            service.purge_expired(db)
            self.assertIsNone(db.get(HouseholdSession, session_id))
        self.assertEqual(self.count(FactRevision, session_id), 0)

    def test_restart_purges_session_that_expires_without_new_traffic(self):
        url = os.environ["TEST_DATABASE_URL"]
        first_app = FastAPI()
        first_app.include_router(build_router(url, frozenset()))
        with TestClient(first_app) as client:
            created = client.post("/api/v1/sessions", json={"synthetic": True})
            self.assertEqual(created.status_code, 201)
            session_id = UUID(created.json()["session_id"])
            headers = {"Authorization": f"Bearer {created.json()['owner_token']}",
                       "Idempotency-Key": str(uuid4())}
            response = client.patch(f"/api/v1/sessions/{session_id}/facts", headers=headers, json={
                "expected_revision": 0, "facts": {"county": "Los Angeles"},
            })
            self.assertEqual(response.status_code, 200)

        def remove_fixture():
            with Session(self.engine) as db, db.begin():
                row = db.get(HouseholdSession, session_id)
                if row:
                    db.delete(row)

        self.addCleanup(remove_fixture)
        initial_sweep = Event()
        purge = service.purge_expired

        def observe_purge(db):
            result = purge(db)
            initial_sweep.set()
            return result

        restarted_app = FastAPI()
        with patch("storage.api.RETENTION_INTERVAL_SECONDS", 0.05):
            restarted_app.include_router(build_router(url, frozenset()))
            with patch.object(service, "purge_expired", side_effect=observe_purge), TestClient(restarted_app):
                self.assertTrue(initial_sweep.wait(timeout=3))
                self.assertEqual(self.count(FactRevision, session_id), 1)
                with Session(self.engine) as db, db.begin():
                    db.execute(update(HouseholdSession).where(HouseholdSession.id == session_id).values(
                        expires_at=service.utc_now() - timedelta(seconds=1),
                    ))

                deadline = monotonic() + 3
                while monotonic() < deadline:
                    with Session(self.engine) as db:
                        if db.get(HouseholdSession, session_id) is None:
                            break
                    sleep(0.02)
                with Session(self.engine) as db:
                    self.assertIsNone(db.get(HouseholdSession, session_id))
                for model in (Fact, FactRevision, Mutation, SessionPolicy):
                    self.assertEqual(self.count(model, session_id), 0)


    def test_screen_replay_rechecks_policy_date_and_cannot_request_preview(self):
        before_midnight = datetime(2026, 12, 4, 7, 59, tzinfo=timezone.utc)
        with patch.object(service, "utc_now", return_value=before_midnight):
            path, owner, _ = self.create()
            headers = {**owner, "Idempotency-Key": str(uuid4())}
            self.assertEqual(self.client.post(path + "/screen", headers=headers, json={
                "expected_revision": 0, "preview": True, "approved": True,
            }).status_code, 422)
            response = self.client.post(path + "/screen", headers=headers, json={"expected_revision": 0})
            self.assertEqual(response.status_code, 200)
            self.assertEqual({row["disposition"] for row in response.json()["decisions"]}, {"referral"})
            with patch.object(service, "utc_now", return_value=before_midnight + timedelta(minutes=2)):
                self.assertEqual(self.client.post(path + "/screen", headers=headers, json={
                    "expected_revision": 0,
                }).status_code, 409)
            self.assertEqual(self.client.delete(path, headers=owner).status_code, 204)

    def test_extraction_is_owned_budgeted_and_non_mutating(self):
        path, owner, session_id = self.create()
        self.assertEqual(self.facts(path, owner, 0, {"electricity_provider": "ladwp"}).status_code, 200)
        text = {"expected_revision": 1, "text": "Fictional case. Private test marker."}
        disabled = self.client.post(path + "/extract", headers=owner, json=text)
        self.assertEqual(disabled.json(), {"status": "disabled", "proposals": {}})
        attempts = []

        def mock(request):
            attempts.append(request.url.host)
            return httpx.Response(200, json={"status": "completed", "output": [
                {"type": "message", "content": [{"type": "output_text", "text":
                                                '{"electricity_provider":"sce","gas_provider":"socalgas"}'}]}
            ]})

        app = FastAPI()
        extractor = Extractor(OpenAIProvider("mock-model", "test-key"), httpx.MockTransport(mock))
        app.include_router(build_router(os.environ["TEST_DATABASE_URL"], frozenset(), extractor,
                                        budget_scope=str(uuid4())))
        with TestClient(app) as client:
            self.assertEqual(client.post(path + "/extract", json=text).status_code, 404)
            self.assertEqual(client.post(path + "/extract", headers=owner, json={
                **text, "expected_revision": 0,
            }).status_code, 409)
            self.assertEqual(attempts, [])
            with ThreadPoolExecutor(max_workers=4) as pool:
                futures = [pool.submit(client.post, path + "/extract", headers=owner, json=text)
                           for _ in range(4)]
            payloads = [future.result().json() for future in futures]
            self.assertCountEqual([payload["status"] for payload in payloads],
                                  ["ready", "ready", "ready", "limited"])
            for payload in payloads:
                self.assertNotIn("Private test marker", str(payload))
                self.assertNotIn("electricity_provider", payload["proposals"])
                if payload["status"] == "ready":
                    self.assertEqual(payload["proposals"], {"gas_provider": "socalgas"})
        self.assertEqual(len(attempts), 3)
        self.assertEqual(self.count(Fact, session_id), 1)
        self.assertEqual(self.count(FactRevision, session_id), 1)
        self.assertEqual(self.count(Mutation, session_id), 1)
        self.assertEqual(self.client.get(path, headers=owner).json()["facts"], {"electricity_provider": "ladwp"})

    def test_global_budget_is_shared_by_concurrent_sessions(self):
        one, owner_one, _ = self.create()
        two, owner_two, _ = self.create()
        attempts = []

        def mock(request):
            attempts.append(request.url.host)
            return httpx.Response(429)

        app = FastAPI()
        extractor = Extractor(OpenAIProvider("mock-model", "test-key"), httpx.MockTransport(mock),
                              minute_limit=1)
        app.include_router(build_router(os.environ["TEST_DATABASE_URL"], frozenset(), extractor,
                                        budget_scope=str(uuid4())))
        now = service.utc_now()
        with patch.object(service, "utc_now", return_value=now), TestClient(app) as client:
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = [pool.submit(client.post, path + "/extract", headers=owner,
                                       json={"expected_revision": 0, "text": "Fictional."})
                           for path, owner in ((one, owner_one), (two, owner_two))]
            statuses = [future.result().json()["status"] for future in futures]
        self.assertCountEqual(statuses, ["quota", "limited"])
        self.assertEqual(len(attempts), 1)

    def test_concurrent_updates_and_atomic_rollback(self):
        path, owner, session_id = self.create()
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(self.facts, path, owner, 0, {"annual_income": income})
                       for income in (30_000, 32_000)]
        self.assertEqual(sorted(f.result().status_code for f in futures), [200, 409])
        self.assertEqual(self.count(FactRevision, session_id), 1)
        original = service.update_facts

        def fail_after_update(db, session, changes):
            original(db, session, changes)
            db.flush()
            raise IntegrityError("test transaction", {}, RuntimeError("test rollback"))

        with patch.object(service, "update_facts", fail_after_update):
            self.assertEqual(self.facts(path, owner, 1, {"county": "Los Angeles", "household_size": 2}).status_code, 503)
        self.assertEqual(self.count(FactRevision, session_id), 1)
        self.assertEqual(self.count(Fact, session_id), 1)
        self.assertEqual(self.facts(path, owner, 1, {"county": "Los Angeles", "household_size": 2}).json(), {"revision": 2})

    def test_policy_version_is_pinned_across_catalog_change(self):
        path, owner, _ = self.create()
        with TemporaryDirectory() as tmp:
            target = Path(tmp)
            for source in service.DEFINITIONS.glob("*.yaml"):
                shutil.copyfile(source, target / source.name)
            changed = target / "sce-care.yaml"
            existing = changed.read_text(encoding="utf-8")
            changed.write_text(existing.replace("43280", "43281"), encoding="utf-8")
            with patch.object(service, "DEFINITIONS", target):
                response = self.client.post("/api/v1/sessions", json={"synthetic": True})
                self.assertEqual(response.status_code, 409)
                changed.write_text(existing.replace("2026-06-draft.1", "phase1-test.1").replace("43280", "43281"),
                                   encoding="utf-8")
                new_path, new_owner, _ = self.create()

        for endpoint, auth, expected in [(path, owner, "2026-06-draft.1"),
                                         (new_path, new_owner, "phase1-test.1")]:
            self.assertEqual(self.facts(endpoint, auth, 0, {"county": "Los Angeles"}).status_code, 200)
            response = self.client.post(endpoint + "/screen", headers={**auth, "Idempotency-Key": str(uuid4())},
                                        json={"expected_revision": 1})
            self.assertEqual(response.status_code, 200)
            self.assertIn(expected, {d["version"] for d in response.json()["decisions"] if d["program"] == "sce-care"})
