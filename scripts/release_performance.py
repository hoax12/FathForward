"""Repeat the fictional workload against the two fixed local Docker projects."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryFile
import time

from local_performance import ROOT, IMAGE, SQL, docker


@dataclass(frozen=True)
class Stack:
    project: str
    peer_limit: int

    @property
    def api(self):
        return f"{self.project}-api-1"

    @property
    def db(self):
        return f"{self.project}-db-1"


STACKS = {"public": Stack("pathforward", 180), "isolated": Stack("pathforward-capacity", 600)}


def probe(stack):
    script = (
        "import json,urllib.request;"
        "base='http://127.0.0.1:8000';"
        "h=json.load(urllib.request.urlopen(base+'/health',timeout=4));"
        "assert h['public_demo'] and not h['extraction_enabled'];"
        "assert json.load(urllib.request.urlopen(base+'/ready',timeout=4))['status']=='ready'"
    )
    for _ in range(15):
        result = subprocess.run(["docker", "exec", stack.api, "python", "-c", script],
                                cwd=ROOT, capture_output=True, timeout=15, check=False)
        if result.returncode == 0:
            return
        time.sleep(2)
    raise RuntimeError("The fictional, keyless test API did not become ready")


def sample(stack, started):
    rows = map(json.loads, docker("stats", "--no-stream", "--format", "{{json .}}",
                                  stack.api, stack.db).splitlines())
    values = docker("exec", stack.db, "psql", "-U", "pathforward", "-d", "pathforward",
                    "-Atc", SQL).split("|")
    return {
        "elapsed_s": round(time.monotonic() - started, 2),
        "containers": [{k: row[k] for k in ("Name", "CPUPerc", "MemUsage", "MemPerc", "PIDs")} for row in rows],
        "db_max_connections": int(values[0]), "db_client_connections": int(values[1]),
        "db_active_client_connections": int(values[2]),
    }


def run(stack, vus, duration, pace):
    probe(stack)
    docker("restart", stack.api)
    probe(stack)
    mount = ROOT / "benchmark" / "phase4" / "local_load.js"
    cmd = ["docker", "run", "--rm", "--network", f"{stack.project}_default",
           "--mount", f"type=bind,src={mount},dst=/load.js,readonly",
           "-e", f"VUS={vus}", "-e", f"DURATION={duration}s", "-e", f"PACE_SECONDS={pace}",
           IMAGE, "run", "--quiet", "/load.js"]
    rows = []
    started = time.monotonic()
    with TemporaryFile(mode="w+t", encoding="utf-8") as capture:
        with subprocess.Popen(cmd, cwd=ROOT, stdout=capture) as process:
            try:
                while process.poll() is None:
                    if time.monotonic() - started > duration + 60:
                        raise TimeoutError("The local k6 run exceeded the time budget")
                    rows.append(sample(stack, started))
                    time.sleep(2)
            finally:
                if process.poll() is None:
                    process.terminate()
            if process.returncode:
                raise RuntimeError(f"k6 exited with {process.returncode}")
        capture.seek(0)
        output = capture.read()
    return {
        "project": stack.project, "peer_requests_per_minute": stack.peer_limit,
        "virtual_users": vus, "configured_duration_s": duration, "pace_s": pace,
        "samples": rows, "k6": json.loads(output[output.index("{"):]),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=STACKS, required=True)
    parser.add_argument("--repeats", type=int, default=2, choices=(1, 2, 3))
    parser.add_argument("--duration", type=int, default=65)
    parser.add_argument("--vus", type=int, default=6)
    parser.add_argument("--pace", type=float, default=4.5)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if not (60 <= args.duration <= 120 and 1 <= args.vus <= 8 and 3 <= args.pace <= 10):
        parser.error("Use 60–120 seconds, 1–8 virtual users, and 3–10 seconds pacing")
    if args.output.exists():
        parser.error("Choose a new output path to preserve existing evidence")
    stack = STACKS[args.mode]
    report = {
        "mode": args.mode, "loader_image": IMAGE,
        "host": docker("info", "--format", "{{.NCPU}} vCPUs; {{.MemTotal}} bytes; {{.Architecture}}; {{.OperatingSystem}}"),
        "api_image_id": docker("inspect", "--format", "{{.Image}}", stack.api),
        "db_image_id": docker("inspect", "--format", "{{.Image}}", stack.db),
        "postgres_version": docker("exec", stack.db, "postgres", "--version"),
        "runs": [],
    }
    for _ in range(args.repeats):
        report["runs"].append(run(stack, args.vus, args.duration, args.pace))
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"Saved {args.mode} run {len(report['runs'])}.", flush=True)


if __name__ == "__main__":
    main()
