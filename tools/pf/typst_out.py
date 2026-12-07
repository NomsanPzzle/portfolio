"""Résumé and portfolio PDFs through Typst.

Each document is a fixed Typst template plus the data as JSON inside a raw block,
so record text is never parsed as Typst markup and needs no escaping.
"""
from __future__ import annotations

import json
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import yaml

from .cap import SkillStatus
from .generate import _dates
from .model import Record

AREA_COLORS = {"manufacturing": "#3b82f6", "electrical": "#22c55e", "robotics": "#a78bfa",
               "software": "#ec4899", "systems": "#f59e0b", "people": "#14b8a6"}
STATUS_WORD = {"verified": "verified", "pending": "pending", "not-met": "not met"}


@dataclass
class Profile:
    name: str
    email: str
    linkedin: str
    education: list[dict] = field(default_factory=list)
    summaries: dict[str, str] = field(default_factory=dict)
    certifications: list[str] = field(default_factory=list)
    phone: str | None = None
    city: str | None = None


def load_profile(public_path: Path, private_path: Path | None) -> Profile:
    data = yaml.safe_load(public_path.read_text(encoding="utf-8")) or {}
    data.pop("phone", None)  # the public file never supplies these
    data.pop("city", None)
    if private_path is not None and private_path.exists():
        data.update(yaml.safe_load(private_path.read_text(encoding="utf-8")) or {})
    keys = Profile.__dataclass_fields__
    return Profile(**{k: v for k, v in data.items() if k in keys})


def _contact(p: Profile) -> list[str]:
    out = [p.email, p.linkedin.removeprefix("https://").removeprefix("www.").rstrip("/")]
    out += [x for x in (p.phone, p.city) if x]
    return out


def _embed(data: dict) -> str:
    text = json.dumps(data, ensure_ascii=False, indent=1).replace("`", "\\u0060")
    text = text.replace("AutoCAD Fusion", "Autodesk Fusion")
    return f"#let d = json(bytes(```json\n{text}\n```.text))\n"


def _lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def _by_name(sts: list[SkillStatus]) -> dict[str, SkillStatus]:
    return {st.name: st for st in sts}


def _core(r: Record) -> list[str]:
    return [u.skill for u in r.skills if u.depth == "core"]


def _top_skills(sts: list[SkillStatus], focus: str, n: int = 12) -> list[SkillStatus]:
    return sorted(sts, key=lambda st: (focus not in st.focus, -st.shown, -st.record_count, st.name))[:n]


def _top_projects(records: list[Record], sts: list[SkillStatus], focus: str, n: int = 3) -> list[Record]:
    by = _by_name(sts)

    def key(r: Record):
        core = [by[s] for s in _core(r) if s in by]
        return (-sum(focus in st.focus for st in core), -sum(st.shown for st in core),
                -r.date_start.toordinal(), r.slug)
    return sorted((r for r in records if r.kind == "project"), key=key)[:n]


def _detail(st: SkillStatus) -> str:
    return " · ".join(x for x in (", ".join(st.tools), st.hours or "") if x)


RESUME_TEMPLATE = r"""
#set document(date: none)
#set page(paper: "a4", margin: (x: 1.4cm, y: 1.2cm))
#set text(font: ("Segoe UI", "Arial", "Libertinus Serif"), size: 9.2pt)
#set par(leading: 0.45em, spacing: 0.6em)
#set list(spacing: 0.35em, indent: 0.4em)
#let accent = rgb("#1f4e79")
#let muted = luma(90)
#let section(t) = block(width: 100%, above: 10pt, below: 5pt, inset: (bottom: 2pt),
  stroke: (bottom: 0.6pt + accent), text(size: 10pt, weight: "bold", fill: accent, upper(t)))
#align(center)[
  #text(size: 17pt, weight: "bold", d.name) \
  #text(size: 8.8pt, d.contact.join("  ·  "))
]
#d.summary
#for sec in d.sections {
  section(sec.title)
  if sec.kind == "entries" {
    for e in sec.items {
      grid(columns: (1fr, auto), column-gutter: 8pt,
        [#text(weight: "bold", e.title)#if e.org != "" [ · #e.org]],
        text(fill: muted, e.dates))
      if e.line != "" { block(above: 3pt, below: 3pt, e.line) }
      if e.bullets.len() > 0 { list(..e.bullets) }
      if e.skills.len() > 0 { text(size: 8.3pt, fill: muted, e.skills.join(" · ")) }
      v(2pt)
    }
  } else if sec.kind == "skills" {
    grid(columns: (1fr, 1fr), column-gutter: 12pt, row-gutter: 5pt,
      ..sec.items.map(s => [#text(weight: "bold", s.name) #text(fill: accent, s.dots)#if s.detail != "" [ \ #text(size: 8.3pt, fill: muted, s.detail)]]))
  } else {
    list(..sec.items)
  }
}
"""

PORTFOLIO_TEMPLATE = r"""
#set document(date: none)
#set page(paper: "a4", margin: 1.6cm)
#set text(font: ("Segoe UI", "Arial", "Libertinus Serif"), size: 10pt)
#set par(leading: 0.5em, spacing: 0.7em)
#let muted = luma(90)
#align(center + horizon)[
  #text(size: 26pt, weight: "bold", d.name) \
  #v(2pt)
  #text(size: 13pt, fill: muted, "Portfolio") \
  #v(10pt)
  #text(d.contact.join("  ·  ")) \
  #v(16pt)
  #block(width: 80%, d.summary)
]
#pagebreak()
#text(size: 16pt, weight: "bold", "Skills")
#v(2pt)
#text(size: 8.5pt, fill: muted, "Self-rated from 1 to 5, capped by the public evidence behind each skill.")
#v(8pt)
#for s in d.skills {
  grid(columns: (5cm, 1fr, 1.4cm), align: horizon, column-gutter: 8pt,
    text(s.name),
    box(width: 100%, height: 7pt, radius: 3pt, fill: luma(225), clip: true,
      box(width: s.shown * 20%, height: 7pt, fill: rgb(s.color))),
    text(fill: muted, str(s.shown) + " / 5"))
  v(4pt)
}
#for p in d.projects {
  pagebreak()
  text(size: 17pt, weight: "bold", p.title)
  linebreak()
  text(fill: muted, p.meta)
  v(6pt)
  if p.cover != none { image(p.cover, width: 100%, height: 7.5cm, fit: "cover") }
  v(4pt)
  text(size: 12pt, weight: "bold", "My part")
  list(..p.my_part)
  if p.facts != "" { text(size: 9pt, style: "italic", fill: muted, p.facts) }
  if p.requirements.len() > 0 {
    v(6pt)
    text(size: 12pt, weight: "bold", "Requirements")
    table(columns: (auto, 1fr, auto, auto), inset: 5pt, stroke: 0.4pt + luma(180),
      table.header([*ID*], [*Requirement*], [*Evidence*], [*Status*]),
      ..p.requirements.map(r => (r.id, r.text, r.evidence, r.status)).flatten())
  }
  v(6pt)
  text(size: 9pt, fill: muted, "Skills: " + p.skills.join(" · "))
}
"""


def resume_typ(p: Profile, sts: list[SkillStatus], records: list[Record],
               focus: Literal["hardware", "process", "data"]) -> str:
    roles = sorted((r for r in records if r.kind == "role"), key=lambda r: r.date_start, reverse=True)
    sections = []
    if roles:
        sections.append({"title": "Experience", "kind": "entries", "items": [
            {"title": r.title, "org": r.org, "dates": _dates(r), "line": "",
             "bullets": _lines(r.my_part), "skills": []} for r in roles]})
    projects = _top_projects(records, sts, focus)
    if projects:
        sections.append({"title": "Projects", "kind": "entries", "items": [
            {"title": r.title, "org": r.org, "dates": _dates(r),
             "line": (_lines(r.my_part) or [""])[0], "bullets": [], "skills": _core(r)}
            for r in projects]})
    skills = _top_skills(sts, focus)
    if skills:
        sections.append({"title": "Skills", "kind": "skills", "items": [
            {"name": st.name, "dots": "●" * st.shown + "○" * (5 - st.shown), "detail": _detail(st)}
            for st in skills]})
    if p.education:
        sections.append({"title": "Education", "kind": "entries", "items": [
            {"title": e.get("degree", ""), "org": e.get("school", ""),
             "dates": f"Expected {e['expected']}" if e.get("expected") else "",
             "line": f"Concentration: {e['concentration']}" if e.get("concentration") else "",
             "bullets": [], "skills": []} for e in p.education]})
    if p.certifications:
        sections.append({"title": "Certifications", "kind": "list", "items": list(p.certifications)})
    data = {"name": p.name, "contact": _contact(p), "summary": p.summaries.get(focus, ""),
            "sections": sections}
    return _embed(data) + RESUME_TEMPLATE


def portfolio_typ(p: Profile, sts: list[SkillStatus], records: list[Record]) -> str:
    projects = sorted((r for r in records if r.kind == "project" and r.visibility == "public"),
                      key=lambda r: r.date_start, reverse=True)
    content = projects[0].path.parent.parent if projects else None

    def cover(r: Record) -> str | None:
        if r.cover and content is not None and (content / r.cover).exists():
            return "/content/" + r.cover
        return None

    def facts(r: Record) -> str:
        bits = [f"Team: {r.team}" if r.team else "", f"Built on: {r.base}" if r.base else "",
                f"Documented later: {r.documented_later}" if r.documented_later else ""]
        return " · ".join(b for b in bits if b)

    data = {
        "name": p.name, "contact": _contact(p), "summary": p.summaries.get("hardware", ""),
        "skills": [{"name": st.name, "shown": st.shown, "color": AREA_COLORS.get(st.area, "#888888")}
                   for st in sts[:12]],
        "projects": [{
            "title": r.title, "meta": f"{r.org} · {_dates(r)}", "cover": cover(r),
            "my_part": _lines(r.my_part), "facts": facts(r),
            "requirements": [{"id": q.id, "text": q.text,
                              "evidence": ", ".join(Path(e).name for e in q.evidence) or "—",
                              "status": STATUS_WORD.get(q.status, q.status)} for q in r.requirements],
            "skills": [u.skill for u in r.skills]} for r in projects],
    }
    return _embed(data) + PORTFOLIO_TEMPLATE


def compile_typ(src: str, out_pdf: Path, root: Path | None = None) -> None:
    """Write src to a temp .typ inside root (so /content/... image paths resolve) and compile it."""
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(root) / "out" if root else Path(tmp)
        work.mkdir(parents=True, exist_ok=True)
        typ = work / f"_pf_{out_pdf.stem}.typ"
        typ.write_text(src, encoding="utf-8")
        try:
            r = subprocess.run(["typst", "compile", "--root", str(root or tmp), str(typ), str(out_pdf)],
                               capture_output=True)
        finally:
            typ.unlink(missing_ok=True)
    if r.returncode != 0:
        raise RuntimeError("typst failed:\n" + r.stderr.decode("utf-8", "replace")[-1500:])
