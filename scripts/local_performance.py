"""Run k6 solely on the disposable loopback release stack and save aggregate measures."""

import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryFile
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
IMAGE = "grafana/k6:1.5.0@sha256:2072ea9eafa596532d9aee0cc0e0a50cfb0e7fb703981a46179af5f4f22c5ea4"
API = "pathforward-api-1"
DB = "pathforward-db-1"
SQL = """SELECT current_setting('max_connections'),
  count(*) FILTER (WHERE backend_type='client backend' AND pid<>pg_backend_pid()),
  count(*) FILTER (WHERE backend_type='client backend' AND state='active' AND pid<>pg_backend_pid())
FROM pg_stat_activity"""


def docker(*args):
    return subprocess.check_output(["docker", *args], cwd=ROOT, text=True, timeout=25).strip()


def sample(start):
    counters = docker("stats", "--no-stream", "--format", "{{json .}}", API, DB)
    names = ("Name", "CPUPerc", "MemUsage", "MemPerc", "PIDs")
    rows = [{key: item[key] for key in names}
            for item in map(json.loads, counters.splitlines())]
    limits = docker("exec", DB, "psql", "-U", "pathforward", "-d", "pathforward", "-Atc", SQL)
    maximum, connections, active = map(int, limits.split("|"))
    return {"elapsed_s": round(time.monotonic() - start, 2), "containers": rows,
            "db_client_connections": connections, "db_active_client_connections": active,
            "db_max_connections": maximum}


def verify_stack():
    with urlopen("http://127.0.0.1:18081/health", timeout=5) as response:
        health = json.load(response)
    if not health.get("public_demo") or health.get("extraction_enabled"):
        raise RuntimeError("The local release must be fictional and keyless")


def run(vus, duration, pace):
    verify_stack()
    # Each run begins with a fresh process-local request budget.
    docker("restart", API)
    for _ in range(15):
        try:
            verify_stack()
            with urlopen("http://127.0.0.1:18081/ready", timeout=5):
                break
        except OSError:
            time.sleep(1)
    else:
        raise RuntimeError("Local release did not become ready")
    mount = str(ROOT / "benchmark" / "phase4" / "local_load.js")
    cmd = ["docker", "run", "--rm", "-i", "--network", "pathforward_default",
           "--mount", f"type=bind,src={mount},dst=/load.js,readonly",
           "-e", f"VUS={vus}", "-e", f"DURATION={duration}s",
           "-e", f"PACE_SECONDS={pace}", IMAGE, "run", "--quiet", "/load.js"]
    samples = []
    started = time.monotonic()
    with TemporaryFile(mode="w+t", encoding="utf-8") as capture:
        with subprocess.Popen(cmd, cwd=ROOT, stdout=capture) as proc:
            while proc.poll() is None:
                samples.append(sample(started))
                time.sleep(1)
            if proc.returncode:
                raise RuntimeError(f"k6 exited with {proc.returncode}")
        capture.seek(0)
        raw = capture.read()
    result = json.loads(raw[raw.index("{"):])
    return {"virtual_users": vus, "configured_duration_s": duration, "pace_s": pace,
            "samples": samples, "k6": result}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vus", type=int, nargs="+", default=[1, 4, 8])
    parser.add_argument("--duration", type=int, default=20)
    parser.add_argument("--pace", type=float, default=3.5)
    parser.add_argument("--output", type=Path, default=ROOT / "benchmark/phase4/local_performance.json")
    args = parser.parse_args()
    if (any(not 1 <= vu <= 8 for vu in args.vus) or not 5 <= args.duration <= 30
            or not 1 <= args.pace <= 10):
        parser.error("Keep local runs within 1–8 users, 5–30 seconds and 1–10 seconds pacing")
    result = {"environment": docker("info", "--format",
                                    "{{.NCPU}} vCPUs; {{.MemTotal}} bytes; {{.Architecture}}; {{.OperatingSystem}}"),
              "postgres_version": docker("exec", DB, "postgres", "--version"),
              "loader_image": IMAGE, "runs": []}
    for vu in args.vus:
        result["runs"].append(run(vu, args.duration, args.pace))
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(f"Saved measurements for {vu} virtual users.", flush=True)


if __name__ == "__main__":
    main()
