import shutil
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def content(tmp_path: Path) -> Path:
    """A writable copy of the basic fixture's content/ folder."""
    root = tmp_path / "site"
    shutil.copytree(FIXTURES / "basic", root)
    return root / "content"


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {path}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


PROFILE = """name: Test Person
email: test@example.com
linkedin: https://www.linkedin.com/in/test-person/
education: []
summaries: {hardware: I build robots.}
certifications: []
"""


def git(cwd: Path, *args: str) -> str:
    import subprocess
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout


@pytest.fixture
def site_repo(tmp_path: Path) -> Path:
    """The basic fixture as a git repo on branch v4 with a bare `origin` and an `upstream`."""
    root = tmp_path / "site"
    shutil.copytree(FIXTURES / "basic", root)
    (root / "data").mkdir()
    (root / "data/profile-public.yml").write_text(PROFILE, encoding="utf-8")
    (root / "quartz/static").mkdir(parents=True)
    (root / ".gitignore").write_text("docs/\nout/\npublic/\n", encoding="utf-8")
    git(tmp_path, "init", "-q", "--bare", "-b", "v4", "origin.git")
    git(root, "init", "-q", "-b", "v4")
    git(root, "config", "user.name", "Test")
    git(root, "config", "user.email", "test@example.com")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    git(root, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(root, "remote", "add", "upstream", "https://github.com/jackyzha0/quartz.git")
    return root
