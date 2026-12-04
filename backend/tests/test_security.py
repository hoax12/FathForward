import unittest

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient

from security import Guard, allowed_origins


class BoundaryTests(unittest.TestCase):
    def test_sizes_malformed_origin_and_error_sanitization(self):
        app = FastAPI()
        app.add_middleware(Guard, body_limit=24)
        app.add_middleware(CORSMiddleware, allow_origins=allowed_origins("https://demo.example"),
                           allow_methods=["POST"], allow_headers=["Content-Type"])

        @app.post("/api/test")
        def save(body: dict):
            if body.get("fail"):
                raise RuntimeError("private test marker")
            return {"ok": True}

        with TestClient(app) as client:
            valid = client.post("/api/test", json={"valid": True})
            self.assertEqual(valid.headers["Cache-Control"], "no-store")
            self.assertEqual(valid.headers["X-Content-Type-Options"], "nosniff")
            self.assertEqual(client.post("/api/test", json={"long": "x" * 60}).status_code, 413)
            self.assertEqual(client.post("/api/test", content=iter([b"x" * 15, b"y" * 15]),
                                         headers={"Content-Type": "application/json"}).status_code, 413)
            self.assertEqual(client.post("/api/test", content="plain", headers={
                "Content-Type": "text/plain",
            }).status_code, 415)
            self.assertEqual(client.post("/api/test", content="{", headers={
                "Content-Type": "application/json",
            }).status_code, 422)
            with self.assertLogs("security", level="ERROR") as messages:
                failure = client.post("/api/test", json={"fail": True})
            self.assertEqual(failure.status_code, 500)
            self.assertNotIn("private test marker", failure.text + str(messages.output))
            for origin, expected in (("https://demo.example", 200), ("https://other.example", 400)):
                response = client.options("/api/test", headers={
                    "Origin": origin, "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "Content-Type",
                })
                self.assertEqual(response.status_code, expected)
                self.assertNotIn("access-control-allow-credentials", response.headers)
        with self.assertRaises(ValueError):
            allowed_origins("*")

    def test_rate_limit_and_public_routes(self):
        app = FastAPI()
        app.add_middleware(Guard, public_demo=True, peer_limit=1, global_limit=2)

        @app.get("/api/v1/sample")
        def sample():
            return {"ok": True}

        with TestClient(app) as client:
            self.assertEqual(client.post("/api/intake", json={}).status_code, 404)
            self.assertEqual(client.post("/api/v1/sessions/example/extract", json={}).status_code, 404)
            self.assertEqual(client.get("/api/v1/sample").status_code, 200)
            throttled = client.get("/api/v1/sample", headers={"X-Forwarded-For": "192.0.2.2"})
            self.assertEqual(throttled.status_code, 429)
            self.assertEqual(throttled.headers["Retry-After"], "60")
