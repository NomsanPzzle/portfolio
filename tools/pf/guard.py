"""Leak guard: refuse to publish private data.

Generic rules live here. Rod's real address and birth date are never written in this
public repo: they are read at run time from `<private folder>/guard.yml`, shaped as
`{rule-name: [regex, ...]}`.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import yaml

SCAN_DIRS = ("content", "quartz/static", "data", "public")
TEXT_EXT = {".md", ".yml", ".yaml", ".ts", ".tsx", ".html", ".typ", ".txt"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".heic", ".heif"}
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}

PHONE = re.compile(r"(\+63|0)\s?9\d{2}[\s-]?\d{3}[\s-]?\d{4}")
BUILTIN = {
    "street-address": [re.compile(r"\b(?:Blk|Lot)\.?\s*\d+")],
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


def _files(root: Path):
    for d in SCAN_DIRS:
        base = root / d
        if base.is_dir():
            yield from (p for p in sorted(base.rglob("*")) if p.is_file())


def guard(root: Path, private_patterns: dict[str, list[str]] | None = None,
          private_dir: Path | None = None) -> list[str]:
    """Return "<relative path>: <rule>" violations for everything that could be published."""
    private_dir = private_dir or private_dir_for(root)
    if private_patterns is None:
        private_patterns = load_private_patterns(private_dir)
    text_rules: dict[str, list[re.Pattern]] = {k: list(v) for k, v in BUILTIN.items()}
    for rule, pats in private_patterns.items():
        text_rules.setdefault(rule, []).extend(re.compile(x, re.I) for x in pats)

    private_resolved = private_dir.resolve()
    out: set[str] = set()
    for p in _files(root):
        rel = p.relative_to(root).as_posix()
        hits: set[str] = set()
        if any(pat.search(rel) for pat in text_rules.get("client-doc", [])):
            hits.add("client-doc")
        if p.resolve().is_relative_to(private_resolved):
            hits.add("private-folder")
        ext = p.suffix.lower()
        text = None
        if ext in TEXT_EXT:
            text = p.read_text(encoding="utf-8", errors="replace")
        elif ext == ".pdf":
            text = _pdf_text(p)
        if text is not None:
            if PHONE.search(text):
                hits.add("phone")
            for rule, pats in text_rules.items():
                if any(pat.search(text) for pat in pats):
                    hits.add(rule)
            if ext == ".md" and PRIVATE_VISIBILITY.search(text):
                hits.add("private-visibility")
            if PRIVATE_FOLDER.search(text):
                hits.add("private-folder")
        if rel.startswith("content/media/"):
            problem = (_image_problem(p) if ext in IMAGE_EXT
                       else _video_problem(p) if ext in VIDEO_EXT else None)
            if problem:
                hits.add("media-metadata")
        out |= {f"{rel}: {h}" for h in hits}
    return sorted(out)
