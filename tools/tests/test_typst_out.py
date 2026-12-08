from pathlib import Path

import pytest
import yaml
from pypdf import PdfReader

from pf.cap import statuses
from pf.guard import guard
from pf.load import load_records, load_skills
from pf.typst_out import compile_typ, load_profile, portfolio_typ, resume_typ

PUBLIC = {
    "name": "Test Person", "email": "test@example.com",
    "linkedin": "https://www.linkedin.com/in/test-person/",
    "education": [{"degree": "BSECE", "school": "Test University", "expected": "Aug 2028",
                   "concentration": "Microelectronics"}],
    "summaries": {"hardware": "I build robots.", "process": "I build processes.", "data": "I tidy data."},
    "certifications": ["Exchange certificate (2026)"],
}
PRIVATE = {"phone": "+63 900 123 4567", "city": "Testville"}

ROLE = """---
title: Head of Hardware
kind: role
visibility: public
org: S.P.E.A.R
date_start: 2023-03-01
date_end: 2024-08-01
my_part: |
  Led hardware for 8+ robotics projects across training and competition
  Conducted 10+ seminars on electronics, sensors and control systems
skills:
  - {skill: "Mechanical CAD", depth: core}
evidence: ["https://example.com/spear"]
---
"""

PROCESS_SKILL = """---
title: Process design
area: systems
claimed: 2
tools: [AutoCAD Fusion]
focus: [process]
---
"""


@pytest.fixture
def site(content):
    root = content.parent
    (root / "data").mkdir(exist_ok=True)
    (root / "data/profile-public.yml").write_text(yaml.safe_dump(PUBLIC), encoding="utf-8")
    (root.parent / "private").mkdir()
    (root.parent / "private/profile.yml").write_text(yaml.safe_dump(PRIVATE), encoding="utf-8")
    (content / "roles/spear.md").write_text(ROLE, encoding="utf-8")
    (content / "skills/Process design.md").write_text(PROCESS_SKILL, encoding="utf-8")
    return root


def inputs(site):
    content = site / "content"
    sts = statuses(load_skills(content), load_records(content))
    return sts, load_records(content)


def test_public_resume_has_no_phone_or_city(site):
    p = load_profile(site / "data/profile-public.yml", None)
    assert p.phone is None and p.city is None
    src = resume_typ(p, *inputs(site), "hardware")
    assert "test@example.com" in src and "Head of Hardware" in src
    assert "+63" not in src and "Testville" not in src
    (site / "data/resume.typ").write_text(src, encoding="utf-8")
    assert guard(site, {"street-address": ["Testville"]}) == []


def test_full_resume_has_phone(site):
    p = load_profile(site / "data/profile-public.yml", site.parent / "private/profile.yml")
    src = resume_typ(p, *inputs(site), "hardware")
    assert "+63 900 123 4567" in src and "Testville" in src


def test_focus_orders_skills(site):
    p = load_profile(site / "data/profile-public.yml", None)
    sts, records = inputs(site)
    hw = resume_typ(p, sts, records, "hardware")
    pr = resume_typ(p, sts, records, "process")
    assert hw.index("Mechanical CAD") < hw.index("Process design")
    assert pr.index('"Process design"') < pr.index('"Mechanical CAD"')
    assert "I builds processes" not in pr and "I build processes." in pr


def test_fusion_spelling(site):
    p = load_profile(site / "data/profile-public.yml", None)
    src = resume_typ(p, *inputs(site), "process")
    assert "AutoCAD Fusion" not in src and "Autodesk Fusion" in src


def test_resume_compiles_one_page(site, tmp_path):
    p = load_profile(site / "data/profile-public.yml", site.parent / "private/profile.yml")
    out = tmp_path / "resume.pdf"
    compile_typ(resume_typ(p, *inputs(site), "hardware"), out, root=site)
    assert len(PdfReader(str(out)).pages) == 1


def test_portfolio_compiles_with_project_page(site, tmp_path):
    from PIL import Image
    media = site / "content/media/robot-arm"
    media.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (320, 180), "gray").save(media / "cover.jpg")
    arm = site / "content/projects/robot-arm.md"
    arm.write_text(arm.read_text(encoding="utf-8").replace("cover:\n", "cover: media/robot-arm/cover.jpg\n"),
                   encoding="utf-8")
    p = load_profile(site / "data/profile-public.yml", None)
    src = portfolio_typ(p, *inputs(site))
    assert "4-DOF Robot Arm" in src and "Arm runs a taught sequence" in src
    out = tmp_path / "portfolio.pdf"
    compile_typ(src, out, root=site)
    text = "\n".join(pg.extract_text() for pg in PdfReader(str(out)).pages)
    assert "4-DOF Robot Arm" in text and len(PdfReader(str(out)).pages) >= 2
