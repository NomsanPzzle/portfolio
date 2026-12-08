from datetime import date

from pf.load import load_records, load_skills, validate
from pf.model import SkillUse

from .conftest import edit


def test_load_project_fields(content):
    records = load_records(content)
    assert len(records) == 1
    r = records[0]
    assert r.slug == "robot-arm"
    assert r.kind == "project"
    assert r.date_start == date(2026, 6, 28)
    assert r.skills[0] == SkillUse("Embedded programming", "core")
    assert r.skills[1] == SkillUse("Mechanical CAD", "supporting")
    assert r.requirements[0].status == "verified"
    assert r.requirements[0].evidence == ("media/robot-arm/auto.mp4",)
    assert r.team == "5"
    assert validate(content) == []


def test_load_skills(content):
    skills = load_skills(content)
    assert set(skills) == {"Embedded programming", "Mechanical CAD"}
    cad = skills["Mechanical CAD"]
    assert cad.area == "manufacturing" and cad.claimed == 4 and cad.working_toward
    assert cad.tools == ("Autodesk Fusion", "Autodesk Inventor")


def test_unknown_skill_is_error(content):
    edit(content / "projects/robot-arm.md", 'skill: "Embedded programming"', 'skill: "arduino c++"')
    errors = validate(content)
    assert any("projects/robot-arm.md" in e and "arduino c++" in e for e in errors), errors


def test_wikilink_in_log_to_unknown_skill_is_error(content):
    (content / "log/2026-12.md").write_text("- 2026-12-02 · tried · [[Nope]]\n", encoding="utf-8")
    errors = validate(content)
    assert any("log/2026-12.md" in e and "Nope" in e for e in errors), errors


def test_claimed_out_of_range_or_missing(content):
    f = content / "skills/Mechanical CAD.md"
    edit(f, "claimed: 4", "claimed: 6")
    errors = validate(content)
    assert len(errors) == 1 and "skills/Mechanical CAD.md" in errors[0], errors
    edit(f, "claimed: 6\n", "")
    errors = validate(content)
    assert len(errors) == 1 and "skills/Mechanical CAD.md" in errors[0], errors


def test_bad_enum_values(content):
    f = content / "projects/robot-arm.md"
    for old, new in [("kind: project", "kind: hobby"), ("depth: core", "depth: main"), ("status: verified", "status: done")]:
        original = f.read_text(encoding="utf-8")
        edit(f, old, new)
        errors = validate(content)
        assert any("projects/robot-arm.md" in e and new.split(": ")[1] in e for e in errors), (new, errors)
        f.write_text(original, encoding="utf-8")


def test_private_record_in_public_content_is_error(content):
    edit(content / "projects/robot-arm.md", "visibility: public", "visibility: private")
    errors = validate(content)
    assert any("private record inside public content" in e for e in errors), errors


# --- review fix pass ---

def test_my_part_as_yaml_list_joins_lines(content):
    edit(content / "projects/robot-arm.md",
         "my_part: |\n  I wrote the Arduino code.\n  I modeled the gripper.\n",
         "my_part:\n  - I wrote the Arduino code.\n  - I modeled the gripper.\n")
    r = load_records(content)[0]
    assert r.my_part == "I wrote the Arduino code.\nI modeled the gripper."
    assert validate(content) == []


def test_evidence_must_exist(content):
    edit(content / "projects/robot-arm.md", "evidence: []\nexternal",
         'evidence: ["photo of white gripper", "https://youtu.be/x"]\nexternal')
    edit(content / "projects/robot-arm.md", 'evidence: [], status: pending',
         'evidence: ["media/robot-arm/missing.jpg"], status: pending')
    errors = validate(content)
    assert any("projects/robot-arm.md" in e and "photo of white gripper" in e for e in errors), errors
    assert any("media/robot-arm/missing.jpg" in e for e in errors), errors
    assert not any("youtu.be" in e for e in errors), errors
