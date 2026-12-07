"""Evidence cap: shown level = min(claimed, cap)."""
from __future__ import annotations

from dataclasses import dataclass

from .model import Record, Skill

HINT = "1 more record unlocks this"


@dataclass(frozen=True)
class SkillStatus:
    name: str
    area: str
    claimed: int
    cap: int
    shown: int
    record_count: int
    core_count: int
    has_proof: bool
    locked_hint: str | None
    records: tuple[str, ...]
    focus: tuple[str, ...] = ()
    tools: tuple[str, ...] = ()
    hours: str | None = None


def is_eligible(r: Record) -> bool:
    """A public project or role with at least one piece of evidence."""
    if r.visibility != "public" or r.kind not in ("project", "role"):
        return False
    return bool(r.evidence) or any(q.status == "verified" or q.evidence for q in r.requirements)


def _uses(r: Record, skill: str, depth: str | None = None) -> bool:
    return any(u.skill == skill and (depth is None or u.depth == depth) for u in r.skills)


def _proves(r: Record, skill: str) -> bool:
    return any(skill in p.skills for p in r.external_proof)


def cap_for(skill: str, records: list[Record]) -> int:
    eligible = [r for r in records if is_eligible(r) and _uses(r, skill)]
    core = [r for r in eligible if _uses(r, skill, "core")]
    if len(core) >= 2 and any(_proves(r, skill) for r in core):
        return 5
    if len(core) >= 2:
        return 4
    if eligible:
        return 3
    return 2


def statuses(skills: dict[str, Skill], records: list[Record]) -> list[SkillStatus]:
    out = []
    for name, s in skills.items():
        eligible = [r for r in records if is_eligible(r) and _uses(r, name)]
        cap = cap_for(name, records)
        shown = min(s.claimed, cap)
        out.append(SkillStatus(
            name=name, area=s.area, claimed=s.claimed, cap=cap, shown=shown,
            record_count=len(eligible),
            core_count=sum(_uses(r, name, "core") for r in eligible),
            has_proof=any(_proves(r, name) for r in eligible),
            locked_hint=HINT if s.claimed > shown else None,
            records=tuple(r.slug for r in eligible),
            focus=tuple(s.focus), tools=tuple(s.tools), hours=s.hours,
        ))
    out.sort(key=lambda st: (-st.shown, -st.record_count, st.name))
    return out
