"""Summarize severe OS-package advisory rows from preserved Trivy scans."""
from collections import Counter
import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "benchmark"
BASELINE = ROOT / "phase4/release_os_scan"
CANDIDATE = ROOT / "release-candidate/final-os"
OUT = CANDIDATE.parent / "runtime-advisories.csv"


def severe_rows(directory, image):
    report = json.loads((directory / f"{image}.json").read_text(encoding="utf-8"))
    return [
        row
        for result in report.get("Results", [])
        if result.get("Class") == "os-pkgs"
        for row in result.get("Vulnerabilities", [])
        if row["Severity"] in {"HIGH", "CRITICAL"}
    ]


def exposure(package):
    if package == "nginx":
        return "Public HTTP proxy and static server"
    if package.startswith(("libssl", "libcrypto", "libcurl", "libkrb", "krb5", "libgss", "libk5")):
        return "Network, crypto or authentication library present. App-specific reachability unproven."
    if package.startswith(("libsqlite", "libxml", "libexpat", "libxslt", "brotli", "zlib", "libzstd")):
        return "Database, parser or compression library present. App-specific reachability unproven."
    return "Base system package present. App-specific reachability unproven."


def main():
    with OUT.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["image", "scan", "advisory", "package", "installed", "fixed", "severity",
                         "runtime_exposure", "remediation", "advisory_url"])
        for image in ("backend", "frontend"):
            after = severe_rows(CANDIDATE, image)
            remaining = {row["VulnerabilityID"] for row in after}
            for version, rows in (("before", severe_rows(BASELINE, image)), ("after", after)):
                print(image, version, dict(Counter(row["Severity"] for row in rows)))
                for row in rows:
                    if version == "before" and row["VulnerabilityID"] not in remaining:
                        action = ("Move to patched Alpine Python" if image == "backend"
                                  else "Patch stable Alpine Nginx and remove unused modules")
                    elif row.get("FixedVersion"):
                        action = "Apply vendor fix and rescan before release"
                    else:
                        action = "Track upstream fix and require review before release"
                    writer.writerow([
                        image, version, row["VulnerabilityID"], row["PkgName"],
                        row["InstalledVersion"], row.get("FixedVersion", ""), row["Severity"],
                        exposure(row["PkgName"]), action, row.get("PrimaryURL", ""),
                    ])


if __name__ == "__main__":
    main()
