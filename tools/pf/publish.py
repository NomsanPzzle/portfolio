"""What would be published, and the gated push."""
from __future__ import annotations

import subprocess
from datetime import date
from pathlib import Path

UPSTREAM = "jackyzha0/quartz"


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, capture_output=True)


def _has_origin_v4(root: Path) -> bool:
    return _git(root, "rev-parse", "--verify", "-q", "origin/v4").returncode == 0


def unpushed_revs(root: Path) -> list[str]:
    """`git log` arguments for the commits a push of v4 would send."""
    if _has_origin_v4(root):
        return ["HEAD", "--not", "origin/v4"]
    return ["HEAD", "--not", "--remotes=upstream"]


def branch_problem(root: Path) -> str | None:
    """None when the checked-out branch is v4; otherwise the reason."""
    name = _git(root, "symbolic-ref", "-q", "--short", "HEAD").stdout.decode().strip()
    if name != "v4":
        return f"current branch is {name or '(detached HEAD)'}, not v4: switch to v4 first"
    return None


def _unpushed(root: Path) -> dict[str, str]:
    """Committed but not on origin/v4 yet: {path: "new" | "changed" | "removed"}."""
    if not _has_origin_v4(root):
        files = _git(root, "ls-files", "-z").stdout.decode("utf-8", "replace")
        return {p: "new" for p in files.split("\0") if p}
    out = _git(root, "diff", "--name-status", "-z", "origin/v4", "HEAD")
    parts = out.stdout.decode("utf-8", "replace").split("\0")
    changes, i = {}, 0
    while i < len(parts) - 1:
        code = parts[i]
        if code.startswith(("R", "C")):  # rename/copy: old path, then new path
            changes[parts[i + 1]] = "removed"
            changes[parts[i + 2]] = "new"
            i += 3
            continue
        changes[parts[i + 1]] = {"A": "new", "D": "removed"}.get(code[:1], "changed")
        i += 2
    return changes


def _uncommitted(root: Path) -> dict[str, str]:
    r = _git(root, "status", "--porcelain", "-z", "-uall")
    changes = {}
    entries = iter(r.stdout.decode("utf-8", "replace").split("\0"))
    for entry in entries:
        if len(entry) < 4:
            continue
        code, path = entry[:2], entry[3:]
        if code[0] in "RC":  # rename/copy: the old path follows
            changes[next(entries, "")] = "removed"
        changes[path] = "removed" if "D" in code else "new" if code == "??" or "A" in code else "changed"
    return changes


def summary(root: Path) -> list[str]:
    """What publish would send beyond origin/v4: unpushed commits plus uncommitted changes, as
    `new:`, `changed:`, `removed:` and `media: <path> (<size>)` lines for the whole repo."""
    changes = _unpushed(root)
    for path, kind in _uncommitted(root).items():
        changes[path] = "new" if changes.get(path) == "new" and kind != "removed" else kind
    lines = []
    for path in sorted(changes):
        kind = changes[path]
        if kind != "removed" and path.startswith("content/media/") and (root / path).exists():
            lines.append(f"media: {path} ({(root / path).stat().st_size / 1_000_000:.1f} MB)")
        else:
            lines.append(f"{kind}: {path}")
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
