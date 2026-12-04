"""Scan repository text or a source ZIP for common credentials without printing values."""

import argparse
from pathlib import Path, PurePosixPath
import re
import subprocess
from zipfile import ZipFile


PATTERN = re.compile(
    rb"-----BEGIN [A-Z ]*PRIVATE KEY-----|AIza[0-9A-Za-z_\-]{35}|"
    rb"\b(?:gh[pousr]_[A-Za-z0-9_]{30,}|github_pat_[A-Za-z0-9_]{30,}|"
    rb"sk-(?:proj-)?[A-Za-z0-9_\-]{24,}|(?:AKIA|ASIA)[0-9A-Z]{16})\b"
)
ZIP_FORBIDDEN = {".git", ".venv", ".baseline-venv", "__pycache__", "node_modules",
                 "dist", ".vite", ".hypothesis", "test-results", "playwright-report"}
CREDENTIAL_SETTINGS = {"PATHFORWARD_DB_PASSWORD", "DATABASE_URL", "TEST_DATABASE_URL",
                       "GEMINI_API_KEY", "OPENAI_API_KEY"}


def flagged(name, content):
    # The scanner contains the patterns it is looking for.
    if name == "scripts/scan_credentials.py":
        return False
    return b"\0" not in content and bool(PATTERN.search(content))


def scan_zip(path):
    failures = []
    with ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or archive.testzip() is not None:
            raise ValueError("Archive integrity check failed")
        for name in names:
            member = PurePosixPath(name)
            if (member.is_absolute() or ".." in member.parts or ZIP_FORBIDDEN.intersection(member.parts)
                    or any(part.startswith(".env") for part in member.parts) and name != ".env.example"
                    or member.suffix.lower() in {".db", ".sqlite", ".dump", ".log", ".pyc", ".npy"}):
                failures.append(name)
                continue
            if not name.endswith("/") and flagged(name, archive.read(name)):
                failures.append(name)
        template = dict(line.split("=", 1) for line in archive.read(".env.example").decode().splitlines()
                        if "=" in line and not line.lstrip().startswith("#"))
        if any(template.get(setting) != "" for setting in CREDENTIAL_SETTINGS):
            failures.append(".env.example")
        print(f"Checked {len(names)} ZIP entries.")
    return failures


def scan_worktree():
    raw = subprocess.check_output(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"])
    files = {Path(name) for name in raw.decode("utf-8").split("\0") if name}
    return [path.as_posix() for path in files
            if path.is_file() and not path.is_symlink() and flagged(path.as_posix(), path.read_bytes())]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", type=Path)
    args = parser.parse_args()
    failures = scan_zip(args.zip) if args.zip else scan_worktree()
    print(f"Credential and content checks flagged {len(failures)} file(s).")
    for name in sorted(failures):
        print(name)
    return bool(failures)


if __name__ == "__main__":
    raise SystemExit(main())
