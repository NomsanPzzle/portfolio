"""pf: portfolio tools. Run from R:\\Claude\\portfolio\\tools as `python -m pf <command>`."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from . import publish as pub
from .cap import statuses
from .generate import write_generated
from .guard import guard, guard_history, private_dir_for
from .load import load_records, load_skills, validate
from .media import ClipTooLong, process
from .typst_out import compile_typ, load_profile, portfolio_typ, resume_typ

DEFAULT_ROOT = Path(__file__).resolve().parents[2]
NOTHING_PUSHED = "Nothing pushed. Rerun with --yes after Rod approves."


def _validate(root: Path) -> int:
    errors = validate(root / "content")
    for e in errors:
        print(f"invalid: {e}")
    return 1 if errors else 0


def _guard(root: Path, private: Path) -> int:
    violations = guard(root, None, private)
    for v in violations:
        print(f"leak: {v}")
    return 1 if violations else 0


def _inputs(root: Path):
    content = root / "content"
    records = load_records(content)
    return statuses(load_skills(content), records), records


def _resume(root: Path, private: Path, focus: str, full: bool) -> Path:
    public_profile = root / "data" / "profile-public.yml"
    sts, records = _inputs(root)
    if full:
        profile = load_profile(public_profile, private / "profile.yml")
        records = records + (load_records(private) if private.is_dir() else [])
        out = private / "out" / f"resume-{focus}-full.pdf"
    else:
        profile = load_profile(public_profile, None)
        out = root / ("quartz/static/resume.pdf" if focus == "hardware" else f"out/resume-{focus}.pdf")
    compile_typ(resume_typ(profile, sts, records, focus), out, root=root)
    return out


def _portfolio(root: Path) -> Path:
    sts, records = _inputs(root)
    out = root / "quartz/static/portfolio.pdf"
    compile_typ(portfolio_typ(load_profile(root / "data/profile-public.yml", None), sts, records), out, root=root)
    return out


def _build(root: Path, private: Path, quartz: bool) -> int:
    if _validate(root):
        print("build stopped: fix the records above")
        return 1
    for p in write_generated(root):
        print(f"generated: {p.relative_to(root).as_posix()}")
    for st in statuses(load_skills(root / "content"), load_records(root / "content")):
        if st.claimed > st.cap:
            print(f"over-claimed: {st.name} claimed {st.claimed}, cap {st.cap}")
    try:
        print(f"pdf: {_resume(root, private, 'hardware', False).relative_to(root).as_posix()}")
        print(f"pdf: {_portfolio(root).relative_to(root).as_posix()}")
    except (RuntimeError, FileNotFoundError) as e:
        print(f"build stopped: PDF step failed: {e}")
        return 1
    if _guard(root, private):
        print("build stopped: private data would be published")
        return 1
    if quartz:
        r = subprocess.run(["node", "quartz/bootstrap-cli.mjs", "build"], cwd=root)
        if r.returncode != 0:
            print("build stopped: Quartz build failed")
            return 1
    print("build ok")
    return 0


def _media(root: Path, private: Path, srcs: list[str], slug: str, name: str | None, is_private: bool) -> int:
    dst = (private / "media" / slug) if is_private else (root / "content" / "media" / slug)
    try:
        for out in process([Path(s) for s in srcs], dst, name):
            print(f"media: {out}")
    except ClipTooLong as e:
        print(f"too long: {e}")
        return 1
    return 0


def _publish(root: Path, private: Path, yes: bool) -> int:
    if _build(root, private, quartz=False):
        return 1
    problem = pub.branch_problem(root)
    if problem:
        print(f"publish stopped: {problem}")
        return 1
    leaks = guard_history(root, pub.unpushed_revs(root), None, private)
    for v in leaks:
        print(f"leak: {v}")
    if leaks:
        print("publish stopped: private data is in commits not pushed yet; rewrite those commits first")
        return 1
    lines = pub.summary(root)
    print("Would publish:" if lines else "Nothing new to publish.")
    for line in lines:
        print(f"  {line}")
    if not yes:
        print(NOTHING_PUSHED)
        return 0
    problem = pub.origin_problem(root)
    if problem:
        print(f"publish stopped: {problem}")
        return 1
    ok, msg = pub.push(root)
    print(msg)
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="pf", description="Rod's portfolio tools")
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="the portfolio repo")
    ap.add_argument("--private", type=Path, default=None, help="the private folder (default: next to the repo)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate")
    sub.add_parser("guard")
    b = sub.add_parser("build")
    b.add_argument("--no-quartz", action="store_true")
    m = sub.add_parser("media")
    m.add_argument("src", nargs="+")
    m.add_argument("--slug", required=True)
    m.add_argument("--name")
    m.add_argument("--private", dest="is_private", action="store_true")
    r = sub.add_parser("resume")
    r.add_argument("--focus", choices=("hardware", "process", "data"), default="hardware")
    r.add_argument("--full", action="store_true")
    sub.add_parser("portfolio")
    p = sub.add_parser("publish")
    p.add_argument("--yes", action="store_true")
    a = ap.parse_args(argv)

    root = a.root.resolve()
    private = (a.private or private_dir_for(root)).resolve()
    if a.cmd == "validate":
        return _validate(root)
    if a.cmd == "guard":
        return _guard(root, private)
    if a.cmd == "build":
        return _build(root, private, quartz=not a.no_quartz)
    if a.cmd == "media":
        return _media(root, private, a.src, a.slug, a.name, a.is_private)
    if a.cmd == "resume":
        print(f"pdf: {_resume(root, private, a.focus, a.full)}")
        return 0
    if a.cmd == "portfolio":
        print(f"pdf: {_portfolio(root)}")
        return 0
    if a.cmd == "publish":
        return _publish(root, private, a.yes)
    return 2


if __name__ == "__main__":
    sys.exit(main())
