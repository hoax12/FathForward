"""Check current repository text for common credential formats without printing values."""

from pathlib import Path
import re
import subprocess

pattern = re.compile(
    rb"-----BEGIN [A-Z ]*PRIVATE KEY-----|AIza[0-9A-Za-z_\-]{35}|"
    rb"\b(?:gh[pousr]_[A-Za-z0-9_]{30,}|github_pat_[A-Za-z0-9_]{30,}|"
    rb"sk-(?:proj-)?[A-Za-z0-9_\-]{24,}|(?:AKIA|ASIA)[0-9A-Z]{16})\b"
)
files = subprocess.check_output(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"])
failures = []
for name in set(files.decode("utf-8").split("\0")) - {"", "scripts/scan_credentials.py"}:
    path = Path(name)
    if path.is_file() and not path.is_symlink():
        content = path.read_bytes()
        if b"\0" not in content and pattern.search(content):
            failures.append(name)
print(f"Credential pattern scan flagged {len(failures)} file(s).")
for name in sorted(failures):
    print(name)
raise SystemExit(bool(failures))
