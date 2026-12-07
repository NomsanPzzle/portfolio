"""What would be published, and the gated push."""
from __future__ import annotations

import subprocess
from datetime import date
from pathlib import Path

WATCHED = ("content", "quartz", "data")
UPSTREAM = "jackyzha0/quartz"


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, capture_output=True)


def summary(root: Path) -> list[str]:
    """`new:`, `changed:`, `removed:` and `media: <path> (<size>)` lines for content, quartz and data."""
    r = _git(root, "status", "--porcelain", "-z", "-uall", "--", *WATCHED)
    lines = []
    for entry in r.stdout.decode("utf-8", "replace").split("\0"):
        if len(entry) < 4:
            continue
        code, path = entry[:2], entry[3:]
        if "D" in code:
            lines.append(f"removed: {path}")
        elif path.startswith("content/media/"):
            mb = (root / path).stat().st_size / 1_000_000
            lines.append(f"media: {path} ({mb:.1f} MB)")
        elif code == "??" or "A" in code:
            lines.append(f"new: {path}")
        else:
            lines.append(f"changed: {path}")
    return lines


def origin_problem(root: Path) -> str | None:
    """None when `origin` exists and is not the Quartz upstream; otherwise the reason."""
    r = _git(root, "remote", "get-url", "origin")
    if r.returncode != 0:
        return "no `origin` remote: create the GitHub repo first (plan Task 11)"
    url = r.stdout.decode().strip()
    up = _git(root, "remote", "get-url", "upstream").stdout.decode().strip()
    if UPSTREAM in url or (up and url == up):
        return f"`origin` points at the Quartz upstream ({url}); refusing to push there"
    return None


def push(root: Path, today: date | None = None) -> tuple[bool, str]:
    """git add -A, commit `publish: <date>` (if anything changed) and push origin v4."""
    for args in (("add", "-A"),):
        r = _git(root, *args)
        if r.returncode != 0:
            return False, r.stderr.decode("utf-8", "replace")
    if _git(root, "diff", "--cached", "--quiet").returncode != 0:
        r = _git(root, "commit", "-q", "-m", f"publish: {(today or date.today()).isoformat()}")
        if r.returncode != 0:
            return False, r.stderr.decode("utf-8", "replace")
    r = _git(root, "push", "origin", "v4")
    if r.returncode != 0:
        return False, r.stderr.decode("utf-8", "replace")
    return True, "pushed to origin v4"
