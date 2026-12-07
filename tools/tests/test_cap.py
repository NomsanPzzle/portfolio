from datetime import date
from pathlib import Path

from pf.cap import cap_for, is_eligible, statuses
from pf.model import Proof, Record, Requirement, Skill, SkillUse

S = "Embedded programming"


def rec(slug="r", depth="core", skill=S, visibility="public", evidence=("media/r/a.jpg",),
        reqs=(), proof=()):
    return Record(slug=slug, path=Path(f"{slug}.md"), kind="project", title=slug,
                  visibility=visibility, org="", date_start=date(2026, 1, 1), date_end=None,
                  my_part="I did it.", skills=(SkillUse(skill, depth),), requirements=tuple(reqs),
                  evidence=tuple(evidence), external_proof=tuple(proof), documented_later=None,
                  cover=None, base=None, team=None)


def skill(name=S, claimed=2, area="robotics"):
    return Skill(name=name, path=Path(f"{name}.md"), area=area, claimed=claimed, tools=(),
                 focus=(), hours=None, working_toward=False)


def test_free_levels():
    [st] = statuses({S: skill(claimed=2)}, [])
    assert (st.cap, st.shown, st.locked_hint) == (2, 2, None)


def test_claim_above_cap_shows_hint():
    [st] = statuses({S: skill(claimed=4)}, [])
    assert (st.cap, st.shown) == (2, 2)
    assert st.locked_hint == "1 more record unlocks this"


def test_level3_needs_one_eligible():
    assert cap_for(S, [rec(depth="supporting")]) == 3


def test_level4_needs_two_core():
    assert cap_for(S, [rec("a"), rec("b")]) == 4
    assert cap_for(S, [rec("a"), rec("b", depth="supporting")]) == 3


def test_level5_needs_proof_naming_skill():
    cert = Proof("MMU certificate", ())
    assert cap_for(S, [rec("a", proof=[cert]), rec("b")]) == 4
    sumo = Proof("Sumo 2nd place", (S,))
    assert cap_for(S, [rec("a", proof=[sumo]), rec("b")]) == 5


def test_pending_only_record_not_eligible():
    r = rec(evidence=(), reqs=[Requirement("R1", "x", (), "pending")])
    assert not is_eligible(r)
    assert cap_for(S, [r]) == 2


def test_verified_requirement_or_requirement_evidence_counts():
    assert is_eligible(rec(evidence=(), reqs=[Requirement("R1", "x", (), "verified")]))
    assert is_eligible(rec(evidence=(), reqs=[Requirement("R1", "x", ("a.jpg",), "pending")]))


def test_private_never_counts():
    assert cap_for(S, [rec("a", visibility="private"), rec("b", visibility="private")]) == 2


def test_status_counts_and_proof():
    [st] = statuses({S: skill(claimed=5)}, [rec("a", proof=[Proof("p", (S,))]), rec("b", depth="supporting")])
    assert (st.cap, st.shown, st.record_count, st.core_count, st.has_proof) == (3, 3, 2, 1, True)
    assert st.records == ("a", "b")
    assert st.locked_hint == "1 more record unlocks this"


def test_sort_order():
    skills = {n: skill(n, claimed=c) for n, c in [("Zeta", 3), ("Alpha", 2), ("Beta", 3), ("Gamma", 1)]}
    records = [rec("a", skill="Zeta"), rec("b", skill="Beta", depth="supporting"),
               rec("c", skill="Beta", depth="supporting")]
    names = [st.name for st in statuses(skills, records)]
    # shown desc (3,3,2,1), then record_count desc (Beta 2 > Zeta 1), then name
    assert names == ["Beta", "Zeta", "Alpha", "Gamma"]


def test_status_carries_focus_tools_hours():
    s = Skill(name=S, path=Path("x.md"), area="robotics", claimed=2, tools=("Arduino",),
              focus=("hardware",), hours="100+ h", working_toward=False)
    [st] = statuses({S: s}, [])
    assert (st.focus, st.tools, st.hours) == (("hardware",), ("Arduino",), "100+ h")
