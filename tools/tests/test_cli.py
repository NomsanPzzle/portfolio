from pf.__main__ import main

from .conftest import edit


def run(root, *args):
    return main(["--root", str(root), "--private", str(root.parent / "private"), *args])


def test_validate_exit_codes(site_repo, capsys):
    assert run(site_repo, "validate") == 0
    edit(site_repo / "content/projects/robot-arm.md", "kind: project", "kind: hobby")
    assert run(site_repo, "validate") == 1
    assert "projects/robot-arm.md" in capsys.readouterr().out


def test_guard_exit_codes(site_repo, capsys):
    assert run(site_repo, "guard") == 0
    (site_repo / "content/log/2026-12.md").write_text("call 09001234567\n", encoding="utf-8")
    assert run(site_repo, "guard") == 1
    assert "content/log/2026-12.md: phone" in capsys.readouterr().out


def test_build_reports_overclaim(site_repo, capsys):
    assert run(site_repo, "build", "--no-quartz") == 0
    out = capsys.readouterr().out
    assert "over-claimed: Mechanical CAD claimed 4, cap 3" in out
    assert (site_repo / "content/index.md").exists()
    assert (site_repo / "quartz/static/resume.pdf").exists()
    assert (site_repo / "quartz/static/portfolio.pdf").exists()


def test_build_is_stable(site_repo):
    from .conftest import git
    assert run(site_repo, "build", "--no-quartz") == 0
    git(site_repo, "add", "-A")
    git(site_repo, "commit", "-q", "-m", "built")
    assert run(site_repo, "build", "--no-quartz") == 0
    assert git(site_repo, "status", "--porcelain") == ""


def test_build_fails_on_invalid(site_repo, capsys):
    edit(site_repo / "content/projects/robot-arm.md", 'skill: "Embedded programming"', 'skill: "nope"')
    assert run(site_repo, "build", "--no-quartz") == 1
    assert not (site_repo / "content/index.md").exists()


def test_media_private_destination(site_repo, tmp_path):
    from PIL import Image
    src = tmp_path / "IMG 1.jpg"
    Image.new("RGB", (40, 40)).save(src)
    assert run(site_repo, "media", str(src), "--slug", "client-job", "--name", "part", "--private") == 0
    assert (site_repo.parent / "private/media/client-job/part.jpg").exists()
    assert not (site_repo / "content/media/client-job").exists()
    assert run(site_repo, "media", str(src), "--slug", "robot-arm", "--name", "kit") == 0
    assert (site_repo / "content/media/robot-arm/kit.jpg").exists()


def test_full_resume_goes_to_private_out(site_repo):
    (site_repo.parent / "private").mkdir()
    (site_repo.parent / "private/profile.yml").write_text("phone: +63 900 123 4567\n", encoding="utf-8")
    assert run(site_repo, "resume", "--focus", "process", "--full") == 0
    assert (site_repo.parent / "private/out/resume-process-full.pdf").exists()
    assert not list((site_repo / "quartz/static").glob("*.pdf"))
