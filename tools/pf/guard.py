"""Leak guard: refuse to publish private data.

Generic rules live here. Rod's real address and birth date are never written in this
public repo: they are read at run time from `<private folder>/guard.yml`, shaped as
`{rule-name: [regex, ...]}`. His phone number is read from `<private folder>/profile.yml`.

Every file `git add -A` would push is scanned (tracked plus untracked, minus git-ignored),
and `guard_history` scans the blobs of commits not yet pushed.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import yaml

IMAGE_EXT = {".jpg", ".jpeg", ".jfif", ".png", ".webp", ".tif", ".tiff", ".heic", ".heif",
             ".avif", ".gif", ".dng", ".bmp"}
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi", ".3gp"}
# Test code and the guard itself hold synthetic leaks on purpose; only text rules skip them.
TEXT_EXEMPT = ("tools/tests/", "tools/pf/guard.py")
# The tools must name the private folder to find it; every other text rule still applies there.
FOLDER_NAME_OK = ("tools/pf/",)

SEP = r"[\s.\-()]*"
PHONE = re.compile(r"(?<!\w)(?:\+?63|0)[\s.\-()]*9\d{2}[\s.\-)]*\d{3}[\s.\-]*\d{4}(?!\w)")
BUILTIN = {
    "street-address": [re.compile(r"(?<![\w/+=])(?:Blk|Lot)\.?\s*\d+")],
    "client-doc": [re.compile(r"CIRS_Phantom_M1_Client_Pack|Internal_Build_Record", re.I)],
}
PRIVATE_VISIBILITY = re.compile(r"^visibility:\s*private\s*$", re.M)
PRIVATE_FOLDER = re.compile(r"portfolio-private", re.I)
EXIF_FLAGS = {0x8825: "GPS", 0x010F: "make", 0x0110: "model"}
TAG_WORDS = ("location", "gps", "make", "model")


def private_dir_for(root: Path) -> Path:
    return root.resolve().parent / "portfolio-private"


def load_private_patterns(private_dir: Path) -> dict[str, list[str]]:
    f = private_dir / "guard.yml"
    if not f.exists():
        return {}
    data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
    return {str(k): [str(x) for x in (v or [])] for k, v in data.items()}


def _profile_phone(private_dir: Path) -> re.Pattern | None:
    """The private profile's phone as its last 10 digits, any separators, no prefix needed."""
    f = private_dir / "profile.yml"
    if not f.exists():
        return None
    data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
    digits = re.sub(r"\D", "", str(data.get("phone") or ""))[-10:]
    if len(digits) < 7:
        return None
    return re.compile(r"(?<!\d)" + SEP.join(digits) + r"(?!\d)")


def _pdf_text(p: Path) -> str:
    if shutil.which("pdftotext"):
        r = subprocess.run(["pdftotext", str(p), "-"], capture_output=True)
        if r.returncode == 0:
            return r.stdout.decode("utf-8", "replace")
    try:
        from pypdf import PdfReader
        return "\n".join(page.extract_text() or "" for page in PdfReader(str(p)).pages)
    except Exception:
        return p.read_bytes().decode("latin-1")


def _plain_text(p: Path) -> str | None:
    """File contents if it looks like text (no NUL bytes), else None."""
    data = p.read_bytes()
    if b"\0" in data[:8192]:
        return None
    return data.decode("utf-8", "replace")


def _image_problem(p: Path) -> str | None:
    try:
        from PIL import Image
        with Image.open(p) as img:
            exif = img.getexif()
    except Exception:
        return "unreadable image (run it through pf media first)"
    found = [name for tag, name in EXIF_FLAGS.items() if tag in exif]
    return ", ".join(found) or None


def _video_problem(p: Path) -> str | None:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags:stream_tags",
                        "-of", "json", str(p)], capture_output=True)
    if r.returncode != 0:
        return "unreadable clip (run it through pf media first)"
    data = json.loads(r.stdout.decode("utf-8", "replace") or "{}")
    tag_sets = [data.get("format", {}).get("tags", {})]
    tag_sets += [s.get("tags", {}) for s in data.get("streams", [])]
    found = sorted({k for tags in tag_sets for k in tags if any(w in k.lower() for w in TAG_WORDS)})
    return ", ".join(found) or None


def _is_repo_root(root: Path) -> bool:
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=root, capture_output=True)
    return r.returncode == 0 and Path(r.stdout.decode().strip()).resolve() == root.resolve()


def _files(root: Path) -> list[tuple[str, Path]]:
    """What `git add -A` would push: tracked plus untracked, minus git-ignored.
    Outside a git repo, every file except .git/."""
    if _is_repo_root(root):
        r = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=root,
                           capture_output=True, check=True)
        rels = sorted({x for x in r.stdout.decode("utf-8", "replace").split("\0") if x})
        return [(rel, root / rel) for rel in rels if (root / rel).is_file()]
    return [(p.relative_to(root).as_posix(), p) for p in sorted(root.rglob("*"))
            if p.is_file() and ".git" not in p.relative_to(root).parts]


class _Rules:
    def __init__(self, private_patterns: dict[str, list[str]] | None, private_dir: Path):
        if private_patterns is None:
            private_patterns = load_private_patterns(private_dir)
        self.text: dict[str, list[re.Pattern]] = {k: list(v) for k, v in BUILTIN.items()}
        for rule, pats in private_patterns.items():
            self.text.setdefault(rule, []).extend(re.compile(x, re.I) for x in pats)
        self.phones = [PHONE] + [x for x in [_profile_phone(private_dir)] if x]
        self.private_resolved = private_dir.resolve()


def _check(rel: str, p: Path, rules: _Rules) -> set[str]:
    """Rule names one file breaks. `rel` is its repo path, `p` where its bytes are now."""
    hits: set[str] = set()
    if any(pat.search(rel) for pat in rules.text.get("client-doc", [])):
        hits.add("client-doc")
    if p.resolve().is_relative_to(rules.private_resolved):
        hits.add("private-folder")
    ext = p.suffix.lower()
    if ext in IMAGE_EXT or ext in VIDEO_EXT:
        if _image_problem(p) if ext in IMAGE_EXT else _video_problem(p):
            hits.add("media-metadata")
        return hits
    if rel.startswith(TEXT_EXEMPT):
        return hits
    text = _pdf_text(p) if ext == ".pdf" else _plain_text(p)
    if text is None:
        return hits
    if any(ph.search(text) for ph in rules.phones):
        hits.add("phone")
    for rule, pats in rules.text.items():
        if any(pat.search(text) for pat in pats):
            hits.add(rule)
    if ext == ".md" and PRIVATE_VISIBILITY.search(text):
        hits.add("private-visibility")
    if PRIVATE_FOLDER.search(text) and not rel.startswith(FOLDER_NAME_OK):
        hits.add("private-folder")
    return hits


def guard(root: Path, private_patterns: dict[str, list[str]] | None = None,
          private_dir: Path | None = None) -> list[str]:
    """Return "<relative path>: <rule>" violations for everything that could be published."""
    rules = _Rules(private_patterns, private_dir or private_dir_for(root))
    out: set[str] = set()
    for rel, p in _files(root):
        out |= {f"{rel}: {h}" for h in _check(rel, p, rules)}
    return sorted(out)


def guard_history(root: Path, revs: list[str], private_patterns: dict[str, list[str]] | None = None,
                  private_dir: Path | None = None) -> list[str]:
    """Scan every blob added or changed by the commits `git log <revs>` lists.
    Returns "<path> (commit history): <rule>" violations."""
    rules = _Rules(private_patterns, private_dir or private_dir_for(root))
    r = subprocess.run(["git", "-c", "log.showRoot=true", "log", "--format=", "--raw", "--no-abbrev",
                        "--no-renames", "-r", "-z", *revs], cwd=root, capture_output=True)
    if r.returncode != 0:
        return [f"(commit history): unreadable ({r.stderr.decode('utf-8', 'replace').strip()})"]
    tokens = [t.strip("\n") for t in r.stdout.decode("utf-8", "replace").split("\0")]
    blobs: dict[str, str] = {}
    for meta, path in zip(tokens, tokens[1:]):
        fields = meta.split()
        if meta.startswith(":") and len(fields) >= 5 and set(fields[3]) != {"0"}:
            blobs.setdefault(fields[3], path)
    out: set[str] = set()
    with tempfile.TemporaryDirectory() as tmp:
        for sha, rel in blobs.items():
            data = subprocess.run(["git", "cat-file", "blob", sha], cwd=root, capture_output=True,
                                  check=True)
            p = Path(tmp) / sha / Path(rel).name
            p.parent.mkdir()
            p.write_bytes(data.stdout)
            out |= {f"{rel} (commit history): {h}" for h in _check(rel, p, rules)}
    return sorted(out)
