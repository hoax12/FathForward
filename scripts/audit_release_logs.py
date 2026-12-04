"""Verify that fictional request markers and owner tokens stay out of local logs."""

from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryFile
from time import sleep
from uuid import uuid4

import httpx

ROOT = Path(__file__).resolve().parents[1]


def probe(port, public, marker):
    with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=6, trust_env=False) as client:
        health = client.get("/health").json()
        assert health["public_demo"] is public and health["extraction_enabled"] is False
        payload = {"synthetic": True, **({"persona": "alex"} if public else {})}
        created = client.post("/api/v1/sessions", json=payload)
        assert created.status_code == 201
        session = created.json()
        endpoint = "/api/v1/sessions/" + session["session_id"]
        headers = {"Authorization": "Bearer " + session["owner_token"], "Idempotency-Key": str(uuid4())}
        try:
            response = client.post(endpoint + "/extract", headers=headers, json={
                "expected_revision": session["revision"], "text": marker,
            })
            if public:
                assert response.status_code == 404
            else:
                assert response.status_code == 200 and response.json()["status"] == "disabled"
            invalid = client.patch(endpoint + "/facts", headers=headers, json={
                "expected_revision": session["revision"], "facts": {"unrecognized": marker},
            })
            assert invalid.status_code == 422 and marker not in invalid.text
            state = client.get(endpoint, headers=headers).json()
            assert marker not in str(state) and state["revision"] == session["revision"]
        finally:
            assert client.delete(endpoint, headers=headers).status_code == 204
        assert client.get(endpoint, headers=headers).status_code == 404
        return session["owner_token"]


def main():
    marker = "PF_FICTIONAL_INTAKE_" + uuid4().hex
    password = (ROOT / ".env.phase1.local").read_text(encoding="utf-8").strip().split("=", 1)[1]
    since = datetime.now(timezone.utc).isoformat()
    owner = probe(18081, True, marker)
    logs = "".join(subprocess.check_output(
        ["docker", "logs", "--since", since, container],
        cwd=ROOT, stderr=subprocess.STDOUT, text=True, timeout=10,
    ) for container in ("pathforward-api-1", "pathforward-frontend-1", "pathforward-db-1"))
    assert all(value not in logs for value in (marker, owner, password))
    print("Public API, proxy and database logs passed the fictional marker/token/password check.")

    env = {**os.environ, "DATABASE_URL": f"postgresql+psycopg://pathforward:{password}@127.0.0.1:55432/pathforward",
           "PATHFORWARD_PUBLIC_DEMO": "0", "PATHFORWARD_ENABLE_PROVIDER_CALLS": "0", "LLM_PROVIDER": "none"}
    port = 18083
    with TemporaryFile(mode="w+t", encoding="utf-8") as logs:
        with subprocess.Popen(
            [sys.executable, "-B", "-m", "uvicorn", "main:app", "--host", "127.0.0.1",
             "--port", str(port), "--no-access-log", "--no-proxy-headers"],
            cwd=ROOT / "backend", env=env, stdout=logs, stderr=subprocess.STDOUT,
        ) as service:
            try:
                with httpx.Client(timeout=2, trust_env=False) as client:
                    for _ in range(12):
                        if service.poll() is not None:
                            raise RuntimeError("Keyless probe process did not start")
                        try:
                            if client.get(f"http://127.0.0.1:{port}/ready").is_success:
                                break
                        except httpx.HTTPError:
                            pass
                        sleep(0.5)
                    else:
                        raise RuntimeError("Keyless probe process did not become ready")
                owner = probe(port, False, marker)
            finally:
                service.terminate()
                service.wait(timeout=10)
        logs.seek(0)
        contents = logs.read()
    assert all(value not in contents for value in (marker, owner, password))
    print("Keyless development logs passed for accepted raw text, validation rejection and owner-token traffic.")


if __name__ == "__main__":
    main()
