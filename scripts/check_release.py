"""Probe a loopback public-mode Compose release using fictional data."""

import argparse
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from uuid import uuid4


def check(port: int):
    base = f"http://127.0.0.1:{port}"

    def request(path, method="GET", payload=None, owner=None):
        headers = {"Content-Type": "application/json"}
        if owner:
            headers.update(Authorization=f"Bearer {owner}", **{"Idempotency-Key": str(uuid4())})
        req = Request(base + path, data=None if payload is None else json.dumps(payload).encode(),
                      method=method, headers=headers)
        try:
            with urlopen(req, timeout=8) as response:
                content = response.read()
                return response.status, json.loads(content) if "application/json" in response.headers.get(
                    "Content-Type", "") else content
        except HTTPError as error:
            return error.code, {}

    assert request("/")[0] == 200
    assert request("/ready") == (200, {"status": "ready"})
    _, health = request("/health")
    assert health["public_demo"] and not health["extraction_enabled"]
    status, examples = request("/api/v1/demo/extraction-examples")
    assert status == 200 and examples["mode"] == "mocked" and len(examples["examples"]) == 3
    assert request("/api/intake", "POST", {})[0] == 404
    assert request("/api/v1/sessions", "POST", {"synthetic": True})[0] == 422
    status, session = request("/api/v1/sessions", "POST", {"synthetic": True, "persona": "alex"})
    assert status == 201
    path, token = "/api/v1/sessions/" + session["session_id"], session["owner_token"]
    try:
        assert request(path)[0] == 404
        assert request(path + "/extract", "POST", {"text": "fictional"}, token)[0] == 404
        assert request(path + "/facts", "PATCH", {
            "expected_revision": session["revision"], "facts": {"annual_income": 31888},
        }, token)[0] == 422
        status, update = request(path + "/facts", "PATCH", {
            "expected_revision": session["revision"],
            "facts": {"primary_residence": True, "household_size": 2, "annual_income": 32000},
        }, token)
        assert status == 200
        status, result = request(path + "/screen", "POST", {"expected_revision": update["revision"]}, token)
        assert status == 200
        assert {row["disposition"] for row in result["decisions"] if row["data_kind"] == "provider"} == {"referral"}
        assert any(row["disposition"] == "true" for row in result["decisions"] if row["data_kind"] == "synthetic")
    finally:
        assert request(path, "DELETE", owner=token)[0] == 204
    assert request(path, owner=token)[0] == 404
    print(f"Loopback port {port}: public keyless screening, guards, and deletion passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=18082)
    check(parser.parse_args().port)
