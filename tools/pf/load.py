"""Read records and skill notes from a content/ folder, and validate them."""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import yaml

from .model import (AREAS, DEPTHS, FOCUSES, KINDS, STATUSES, VISIBILITIES, Proof, Record,
                    Requirement, Skill, SkillUse)

RECORD_DIRS = ("projects", "roles")
GENERATED = ("index.md", "projects/index.md")
WIKILINK = re.compile(r"\[\[([^\]|#]*)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")


class FrontmatterError(ValueError):
    pass


def read_frontmatter(path: Path) -> tuple[dict, str]:
    """Return (frontmatter dict, body) for a Markdown file. No frontmatter gives ({}, text)."""
    text = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        raise FrontmatterError("frontmatter has no closing ---")
    try:
        data = yaml.safe_load(text[4:end]) or {}
    except yaml.YAMLError as e:
        raise FrontmatterError(f"bad YAML: {e}") from e
    if not isinstance(data, dict):
        raise FrontmatterError("frontmatter is not a mapping")
    body = text[end + 4:].lstrip("\n")
    return data, body


def skill_name(value) -> str:
    """Accept both `Skill` and `[[Skill]]`."""
    s = str(value).strip()
    if s.startswith("[[") and s.endswith("]]"):
        s = s[2:-2]
    return s


def _tuple(value) -> tuple:
    if value is None:
        return ()
    if isinstance(value, (list, tuple)):
        return tuple(value)
    return (value,)


def _opt_str(value) -> str | None:
    if value is None or value == "":
        return None
    return str(value).strip()


def _lines(value) -> str:
    """A YAML block string, or a list of lines, as one newline-joined string."""
    if isinstance(value, (list, tuple)):
        return "\n".join(str(x).strip() for x in value if str(x).strip())
    return str(value or "").strip()


def _is_url(item: str) -> bool:
    return item.startswith(("http://", "https://"))


def _skill_files(content: Path) -> list[Path]:
    return sorted((content / "skills").glob("*.md"))


def _record_files(content: Path) -> list[Path]:
    files: list[Path] = []
    for d in RECORD_DIRS:
        files += [p for p in sorted((content / d).glob("*.md")) if p.name != "index.md"]
    return files


def load_skills(content: Path) -> dict[str, Skill]:
    skills: dict[str, Skill] = {}
    for p in _skill_files(content):
        fm, _ = read_frontmatter(p)
        name = str(fm.get("title") or p.stem).strip()
        skills[name] = Skill(
            name=name,
            path=p,
            area=fm.get("area"),
            claimed=fm.get("claimed"),
            tools=tuple(str(t) for t in _tuple(fm.get("tools"))),
            focus=tuple(_tuple(fm.get("focus"))),
            hours=_opt_str(fm.get("hours")),
            working_toward=bool(fm.get("working_toward")),
        )
    return skills


def _record_from(p: Path, fm: dict) -> Record:
    return Record(
        slug=p.stem,
        path=p,
        kind=fm.get("kind"),
        title=str(fm.get("title") or p.stem),
        visibility=fm.get("visibility", "public"),
        org=str(fm.get("org") or ""),
        date_start=fm.get("date_start"),
        date_end=fm.get("date_end") or None,
        my_part=_lines(fm.get("my_part")),
        skills=tuple(SkillUse(skill_name(s.get("skill")), s.get("depth"))
                     for s in _tuple(fm.get("skills")) if isinstance(s, dict)),
        requirements=tuple(Requirement(str(q.get("id", "")), str(q.get("text", "")),
                                       tuple(str(e) for e in _tuple(q.get("evidence"))),
                                       q.get("status"))
                           for q in _tuple(fm.get("requirements")) if isinstance(q, dict)),
        evidence=tuple(str(e) for e in _tuple(fm.get("evidence"))),
        external_proof=tuple(Proof(str(x.get("proof", "")),
                                   tuple(skill_name(s) for s in _tuple(x.get("skills"))))
                             for x in _tuple(fm.get("external_proof")) if isinstance(x, dict)),
        documented_later=_opt_str(fm.get("documented_later")),
        cover=_opt_str(fm.get("cover")),
        base=_opt_str(fm.get("base")),
        team=_opt_str(fm.get("team")),
    )


def load_records(content: Path) -> list[Record]:
    """Project and role records under content/ (log entries are not records)."""
    records = []
    for p in _record_files(content):
        fm, _ = read_frontmatter(p)
        records.append(_record_from(p, fm))
    return records


def _rel(content: Path, p: Path) -> str:
    return p.relative_to(content).as_posix()


def _validate_skill(fm: dict) -> list[str]:
    errs = []
    if not fm.get("title"):
        errs.append("missing title")
    if fm.get("area") not in AREAS:
        errs.append(f"area {fm.get('area')!r} is not one of {', '.join(AREAS)}")
    c = fm.get("claimed")
    if c is None:
        errs.append("missing claimed (1 to 5)")
    elif isinstance(c, bool) or not isinstance(c, int) or not 1 <= c <= 5:
        errs.append(f"claimed {c!r} is not a whole number from 1 to 5")
    for f in _tuple(fm.get("focus")):
        if f not in FOCUSES:
            errs.append(f"focus {f!r} is not one of {', '.join(FOCUSES)}")
    return errs


def _validate_record(fm: dict, known: set[str], content: Path) -> list[str]:
    errs = []
    if not fm.get("title"):
        errs.append("missing title")
    if fm.get("kind") not in KINDS:
        errs.append(f"kind {fm.get('kind')!r} is not one of {', '.join(KINDS)}")
    vis = fm.get("visibility", "public")
    if vis not in VISIBILITIES:
        errs.append(f"visibility {vis!r} is not one of {', '.join(VISIBILITIES)}")
    elif vis == "private":
        errs.append("private record inside public content (move it to the private folder)")
    for key in ("date_start", "date_end"):
        v = fm.get(key)
        if v is None and key == "date_end":
            continue
        if not isinstance(v, date):
            errs.append(f"{key} {v!r} is not a YYYY-MM-DD date")
    if not _lines(fm.get("my_part")):
        errs.append("missing my_part")
    for s in _tuple(fm.get("skills")):
        if not isinstance(s, dict):
            errs.append(f"skills item {s!r} is not {{skill, depth}}")
            continue
        name = skill_name(s.get("skill"))
        if name not in known:
            errs.append(f"unknown skill {name!r} (no skill note with that title)")
        if s.get("depth") not in DEPTHS:
            errs.append(f"depth {s.get('depth')!r} for {name!r} is not core or supporting")
    for q in _tuple(fm.get("requirements")):
        if not isinstance(q, dict):
            errs.append(f"requirements item {q!r} is not {{id, text, evidence, status}}")
            continue
        for e in _tuple(q.get("evidence")):
            if not _is_url(str(e)) and not (content / str(e)).is_file():
                errs.append(f"requirement {q.get('id')!r} evidence {str(e)!r} is not a file under "
                            f"content/ or an https:// link")
        if q.get("status") not in STATUSES:
            errs.append(f"requirement {q.get('id')!r} status {q.get('status')!r} "
                        f"is not one of {', '.join(STATUSES)}")
    for e in _tuple(fm.get("evidence")):
        if not _is_url(str(e)) and not (content / str(e)).is_file():
            errs.append(f"evidence {str(e)!r} is not a file under content/ or an https:// link")
    for x in _tuple(fm.get("external_proof")):
        if not isinstance(x, dict) or not x.get("proof"):
            errs.append(f"external_proof item {x!r} is not {{proof, skills}}")
            continue
        for s in _tuple(x.get("skills")):
            if skill_name(s) not in known:
                errs.append(f"external_proof names unknown skill {skill_name(s)!r}")
    return errs


def _link_ok(target: str, content: Path, known: set[str], pages: set[str]) -> bool:
    if target in known or target in pages:
        return True
    return (content / target).exists() or (content / f"{target}.md").exists()


def validate(content: Path) -> list[str]:
    """Return "<relative path>: <problem>" strings; empty means valid."""
    errors: list[str] = []
    parsed: dict[Path, dict] = {}
    for p in sorted(content.rglob("*.md")):
        try:
            parsed[p] = read_frontmatter(p)[0]
        except FrontmatterError as e:
            errors.append(f"{_rel(content, p)}: {e}")

    known = set()
    for p in _skill_files(content):
        if p in parsed:
            fm = parsed[p]
            known.add(str(fm.get("title") or p.stem).strip())
            errors += [f"{_rel(content, p)}: {e}" for e in _validate_skill(fm)]

    for p in _record_files(content):
        if p in parsed:
            errors += [f"{_rel(content, p)}: {e}" for e in _validate_record(parsed[p], known, content)]

    pages = {p.stem for p in parsed} | {_rel(content, p)[:-3] for p in parsed}
    for p in parsed:
        rel = _rel(content, p)
        if rel in GENERATED:
            continue
        text = p.read_text(encoding="utf-8-sig")
        for m in WIKILINK.finditer(text):
            target = m.group(1).strip()
            if target and not _link_ok(target, content, known, pages):
                errors.append(f"{rel}: link [[{target}]] matches no skill or page")
    return errors
