"""Scan pinned bases and final local images without mounting the Docker socket."""

import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SCANNER = "aquasec/trivy:0.69.3@sha256:bcc376de8d77cfe086a917230e818dc9f8528e3c852f7b1aff648949b6258d1c"
CACHE = "pathforward-trivy-cache"
IMAGES = {
    "node-base": "node:22.18.0-bookworm-slim@sha256:752ea8a2f758c34002a0461bd9f1cee4f9a3c36d48494586f60ffce1fc708e0e",
    "nginx-base": "nginxinc/nginx-unprivileged:stable-alpine@sha256:f5116ed4606f3eb015dd4a8e28cb9b351476dc0ad4bc6e9f93b19cec130cdf03",
    "python-base": "python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64",
    "postgres": "postgres:17@sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9",
    "backend": "pathforward-api:local",
    "frontend": "pathforward-frontend:latest",
}


def docker(*arguments, **options):
    subprocess.run(["docker", *arguments], cwd=ROOT, check=True, timeout=360, **options)


def scan(output):
    output.mkdir(parents=True, exist_ok=False)
    common = ("run", "--rm", "--cap-drop=ALL", "--security-opt=no-new-privileges",
              "-v", f"{CACHE}:/cache")
    docker(*common, SCANNER, "image", "--cache-dir", "/cache", "--download-db-only",
           "--db-repository", "mirror.gcr.io/aquasec/trivy-db:2",
           "--db-repository", "ghcr.io/aquasecurity/trivy-db:2")
    with (output / "database_metadata.json").open("wb") as stream:
        docker("run", "--rm", "--network", "none", "--entrypoint", "/bin/cat",
               "-v", f"{CACHE}:/cache:ro", SCANNER, "/cache/db/metadata.json", stdout=stream)
    totals = {}
    for name, image in IMAGES.items():
        if "@" in image:
            docker("pull", image)
        with TemporaryDirectory(prefix="pathforward-image-") as directory:
            archive = Path(directory) / "image.tar"
            docker("save", "--output", str(archive), image)
            out = output / f"{name}.json"
            with out.open("wb") as stream:
                docker(*common, "--network", "none", "--mount",
                       f"type=bind,src={archive},dst=/image.tar,readonly", SCANNER,
                       "image", "--cache-dir", "/cache", "--skip-db-update", "--offline-scan",
                       "--scanners", "vuln", "--pkg-types", "os", "--format", "json",
                       "--input", "/image.tar", stdout=stream)
        report = json.loads(out.read_text(encoding="utf-8"))
        advisories = [finding for result in report.get("Results", [])
                      if result.get("Class") == "os-pkgs" for finding in result.get("Vulnerabilities", [])]
        totals[name] = {
            "image": image, "image_id": report.get("Metadata", {}).get("ImageID"),
            "counts": dict(Counter(row["Severity"] for row in advisories)),
            "high_critical_fix_available": sorted({row["VulnerabilityID"] for row in advisories
                                                   if row["Severity"] in {"HIGH", "CRITICAL"} and row.get("FixedVersion")}),
        }
        print(name, totals[name]["counts"], flush=True)
    (output / "summary.json").write_text(json.dumps({"scanner": SCANNER, "images": totals}, indent=2) + "\n",
                                        encoding="utf-8")
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--gate", action="store_true", help="Fail on critical or fixable high/critical findings")
    args = parser.parse_args()
    findings = scan(args.output.resolve())
    if args.gate and any(result["counts"].get("CRITICAL", 0) or result["high_critical_fix_available"]
                         for result in findings.values()):
        parser.exit(1, "Release OS scan requires remediation or authorized risk review.\n")
