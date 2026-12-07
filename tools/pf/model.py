"""Record and skill data model."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Literal

KINDS = ("project", "role")
VISIBILITIES = ("public", "private")
DEPTHS = ("core", "supporting")
STATUSES = ("pending", "verified", "not-met")
AREAS = ("manufacturing", "electrical", "robotics", "software", "systems", "people")
FOCUSES = ("hardware", "process", "data")


@dataclass(frozen=True)
class SkillUse:
    skill: str
    depth: Literal["core", "supporting"]


@dataclass(frozen=True)
class Requirement:
    id: str
    text: str
    evidence: tuple[str, ...]
    status: Literal["pending", "verified", "not-met"]


@dataclass(frozen=True)
class Proof:
    proof: str
    skills: tuple[str, ...]


@dataclass(frozen=True)
class Record:
    slug: str
    path: Path
    kind: Literal["project", "role"]
    title: str
    visibility: Literal["public", "private"]
    org: str
    date_start: date
    date_end: date | None
    my_part: str
    skills: tuple[SkillUse, ...]
    requirements: tuple[Requirement, ...]
    evidence: tuple[str, ...]
    external_proof: tuple[Proof, ...]
    documented_later: str | None
    cover: str | None
    base: str | None
    team: str | None


@dataclass(frozen=True)
class Skill:
    name: str
    path: Path
    area: Literal["manufacturing", "electrical", "robotics", "software", "systems", "people"]
    claimed: int
    tools: tuple[str, ...]
    focus: tuple[Literal["hardware", "process", "data"], ...]
    hours: str | None
    working_toward: bool
