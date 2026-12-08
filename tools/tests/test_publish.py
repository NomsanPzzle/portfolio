from pf.__main__ import main
from pf.publish import summary

from .conftest import git


def run(root, *args):
    return main(["--root", str(root), "--private", str(root.parent / "private"), *args])


def commits(root):
    return int(git(root, "rev-list", "--count", "HEAD").strip())


def test_publish_without_yes_pushes_nothing(site_repo, capsys):
    before = commits(site_repo)
    assert run(site_repo, "publish") == 0
    out = capsys.readouterr().out
    assert "Nothing pushed. Rerun with --yes after Rod approves." in out
    assert "new: content/index.md" in out
    assert commits(site_repo) == before
    assert git(site_repo.parent / "origin.git", "branch") == ""


def test_publish_blocked_by_guard(site_repo, capsys):
    p = site_repo / "content/projects/robot-arm.md"
    p.write_text(p.read_text(encoding="utf-8") + "\nCall +63 900 123 4567\n", encoding="utf-8")
    before = commits(site_repo)
    assert run(site_repo, "publish", "--yes") == 1
    assert commits(site_repo) == before
    assert git(site_repo.parent / "origin.git", "branch") == ""


def test_publish_yes_pushes_to_origin(site_repo):
    assert run(site_repo, "publish", "--yes") == 0
    assert "v4" in git(site_repo.parent / "origin.git", "branch")
    assert git(site_repo, "log", "-1", "--format=%s").startswith("publish: ")


def test_publish_never_adds_docs(site_repo):
    (site_repo / "docs").mkdir()
    (site_repo / "docs/x.md").write_text("career notes\n", encoding="utf-8")
    assert run(site_repo, "publish", "--yes") == 0
    assert "docs/x.md" not in git(site_repo, "ls-files")


def test_publish_refuses_without_origin(site_repo, capsys):
    git(site_repo, "remote", "remove", "origin")
    assert run(site_repo, "publish", "--yes") == 1
    assert "origin" in capsys.readouterr().out


def test_summary_lists_media_with_size(site_repo):
    media = site_repo / "content/media/robot-arm"
    media.mkdir(parents=True, exist_ok=True)
    (media / "auto mode.mp4").write_bytes(b"x" * 1_200_000)
    lines = summary(site_repo)
    assert "media: content/media/robot-arm/auto mode.mp4 (1.2 MB)" in lines


def test_summary_includes_unpushed_commits(site_repo):
    # nothing pushed yet: every committed file under content/ counts as new
    assert "new: content/projects/robot-arm.md" in summary(site_repo)
    git(site_repo, "push", "-q", "origin", "v4")
    assert summary(site_repo) == []
    (site_repo / "content/log/2026-12.md").write_text("- edited\n", encoding="utf-8")
    git(site_repo, "commit", "-q", "-am", "local edit")
    assert summary(site_repo) == ["changed: content/log/2026-12.md"]


# --- review fix pass ---

def test_publish_blocked_by_phone_in_unpushed_history(site_repo):
    p = site_repo / "content/projects/robot-arm.md"
    clean = p.read_text(encoding="utf-8")
    p.write_text(clean + "\nCall +63 900 123 4567\n", encoding="utf-8")
    git(site_repo, "commit", "-q", "-am", "oops")
    p.write_text(clean, encoding="utf-8")  # fixed in the tree, still in history
    assert run(site_repo, "publish", "--yes") == 1
    assert git(site_repo.parent / "origin.git", "branch") == ""


def test_history_scan_only_covers_unpushed_commits(site_repo):
    p = site_repo / "content/projects/robot-arm.md"
    clean = p.read_text(encoding="utf-8")
    git(site_repo, "push", "-q", "origin", "v4")
    p.write_text(clean + "\nCall +63 900 123 4567\n", encoding="utf-8")
    git(site_repo, "commit", "-q", "-am", "oops")
    p.write_text(clean, encoding="utf-8")
    git(site_repo, "commit", "-q", "-am", "fix")
    pushed = git(site_repo.parent / "origin.git", "rev-parse", "v4")
    assert run(site_repo, "publish", "--yes") == 1
    assert git(site_repo.parent / "origin.git", "rev-parse", "v4") == pushed


def test_publish_refuses_off_v4(site_repo, capsys):
    git(site_repo, "checkout", "-q", "-b", "other")
    assert run(site_repo, "publish", "--yes") == 1
    assert "v4" in capsys.readouterr().out
    assert git(site_repo.parent / "origin.git", "branch") == ""


def test_summary_covers_whole_repo(site_repo):
    git(site_repo, "push", "-q", "origin", "v4")
    (site_repo / "README.md").write_text("hello\n", encoding="utf-8")
    assert "new: README.md" in summary(site_repo)
