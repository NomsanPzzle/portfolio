from pf.cap import statuses
from pf.generate import (END, START, projects_page, record_block, skill_block, skills_page,
                         write_generated)
from pf.load import load_records, load_skills, read_frontmatter

PENDING = """---
title: Line Follower
kind: project
visibility: public
org: SPEAR
date_start: 2026-09-01
my_part: I tuned the PID loop.
skills:
  - {skill: "Embedded programming", depth: core}
requirements:
  - {id: R1, text: "Follows a 2 cm line", evidence: [], status: pending}
---
"""


def _sts(content):
    skills = load_skills(content)
    return statuses(skills, load_records(content)), skills


def test_skills_page_order_and_hint(content):
    sts, skills = _sts(content)
    page = skills_page(sts, skills)
    assert page.startswith("---\ntitle: Skills\n---\n")
    assert page.index("[[Embedded programming]]") < page.index("[[Mechanical CAD]]")
    assert page.count("1 more record unlocks this") == 1
    working = page.split("## Working toward", 1)[1]
    assert "[[Mechanical CAD]]" in working and "[[Embedded programming]]" not in working
    assert '<div class="pf-bar" data-area="robotics">' in page
    assert "3 · 1" in page


def test_skills_page_widths(content):
    sts, skills = _sts(content)
    page = skills_page(sts, skills)
    cad = page[page.index("[[Mechanical CAD]]"):]
    assert 'class="pf-fill" style="width:60%"' in cad
    assert 'class="pf-locked" style="width:20%"' in cad
    emb = page[page.index("[[Embedded programming]]"):page.index("[[Mechanical CAD]]")]
    assert "pf-locked" not in emb


def test_projects_page_includes_pending_record(content):
    (content / "projects/line-follower.md").write_text(PENDING, encoding="utf-8")
    page = projects_page(load_records(content))
    assert page.startswith("---\ntitle: Projects\n---\n")
    assert page.count('<div class="pf-card">') == 2
    assert page.index("[[line-follower") < page.index("[[robot-arm")  # newest first
    assert "I tuned the PID loop." in page


def test_projects_page_skips_private(content):
    records = load_records(content)
    private = [r.__class__(**{**r.__dict__, "visibility": "private"}) for r in records]
    assert '<div class="pf-card">' not in projects_page(private)


def test_record_block_table(content):
    [r] = load_records(content)
    block = record_block(r)
    assert "## My part" in block and "- I wrote the Arduino code." in block
    assert "| ID | Requirement | Evidence | Status |" in block
    r1 = next(line for line in block.splitlines() if line.startswith("| R1 |"))
    assert "✓" in r1 and "](../media/robot-arm/auto.mp4)" in r1
    r2 = next(line for line in block.splitlines() if line.startswith("| R2 |"))
    assert "…" in r2
    assert "- [[Embedded programming]] (core)" in block
    assert "- [[Mechanical CAD]] (supporting)" in block
    assert "*Documented later: 2026-12-08, from photos, clips and memory.*" in block
    assert "host-provided acrylic arm kit" in block


def test_record_block_gallery(content):
    media = content / "media/robot-arm"
    media.mkdir(parents=True, exist_ok=True)
    (media / "a.jpg").write_bytes(b"x")
    (media / "b.mp4").write_bytes(b"x")
    [r] = load_records(content)
    block = record_block(r)
    assert "![[media/robot-arm/a.jpg]]" in block and "![[media/robot-arm/b.mp4]]" in block


def test_skill_block(content):
    sts, _ = _sts(content)
    cad = next(s for s in sts if s.name == "Mechanical CAD")
    block = skill_block(cad)
    assert "Level 3 of 5 · claimed 4" in block
    assert "1 record, 0 core, no external proof" in block
    assert "1 more record unlocks this" in block
    assert "[[robot-arm]]" in block


def test_write_generated_preserves_hand_text(content):
    root = content.parent
    changed = write_generated(root)
    assert content / "index.md" in changed and content / "projects/index.md" in changed
    rec = (content / "projects/robot-arm.md").read_text(encoding="utf-8")
    assert "Hand-written notes about the arm." in rec
    assert rec.count(START) == 1 and rec.count(END) == 1
    fm, body = read_frontmatter(content / "skills/Embedded programming.md")
    assert fm["tags"] == ["area/robotics"] and "Programming microcontrollers." in body
    fm, _ = read_frontmatter(content / "skills/Mechanical CAD.md")
    assert fm["tags"] == ["area/manufacturing"]
    assert write_generated(root) == []
    assert (content / "projects/robot-arm.md").read_text(encoding="utf-8") == rec
