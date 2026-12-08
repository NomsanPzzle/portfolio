import subprocess
from pathlib import Path

from PIL import Image

from pf.guard import guard

# Synthetic values only: real private patterns live in the private folder, never in this repo.
PRIVATE = {"street-address": ["Fakewoods Subd"], "birth-date": ["January 1, 2000", "2000-01-01"]}


def write(root: Path, rel: str, text: str) -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def rules(violations, rel):
    return {v.split(": ", 1)[1] for v in violations if v.startswith(rel + ":")}


def test_clean_tree_passes(content):
    assert guard(content.parent, PRIVATE) == []


def test_phone_formats(content):
    root = content.parent
    for i, phone in enumerate(["+63 900 123 4567", "09001234567", "0900-123-4567"]):
        write(root, f"content/log/p{i}.md", f"call me {phone}\n")
    write(root, "content/log/date.md", "built 2026-12-08, 1600 px, 720p\n")
    v = guard(root, PRIVATE)
    for i in range(3):
        assert "phone" in rules(v, f"content/log/p{i}.md"), v
    assert rules(v, "content/log/date.md") == set()


def test_street_and_birthdate(content):
    root = content.parent
    write(root, "data/profile-public.yml", "address: Blk 12 Lot 3\n")
    write(root, "content/log/a.md", "lives in fakewoods subd\n")
    write(root, "content/log/b.md", "born January 1, 2000\n")
    write(root, "content/log/c.md", "I learned a lot from this build.\n")
    v = guard(root, PRIVATE)
    assert "street-address" in rules(v, "data/profile-public.yml")
    assert "street-address" in rules(v, "content/log/a.md")
    assert "birth-date" in rules(v, "content/log/b.md")
    assert rules(v, "content/log/c.md") == set()


def test_client_doc_reference(content):
    root = content.parent
    write(root, "content/log/x.md", "see CIRS_Phantom_M1_Client_Pack.pdf\n")
    write(root, "content/media/ph/Internal_Build_Record.txt", "notes\n")
    v = guard(root, PRIVATE)
    assert "client-doc" in rules(v, "content/log/x.md")
    assert "client-doc" in rules(v, "content/media/ph/Internal_Build_Record.txt")


def test_private_visibility_and_folder(content):
    root = content.parent
    write(root, "content/projects/secret.md", "---\ntitle: S\nvisibility: private\n---\n")
    write(root, "content/log/y.md", "copied from R:/Claude/portfolio-private/roles/x.md\n")
    v = guard(root, PRIVATE)
    assert "private-visibility" in rules(v, "content/projects/secret.md")
    assert "private-folder" in rules(v, "content/log/y.md")


def _gps_jpeg(path: Path) -> None:
    img = Image.new("RGB", (64, 64), "red")
    exif = Image.Exif()
    exif[0x010F] = "Apple"
    exif[0x8825] = {1: "N", 2: (14.0, 19.0, 12.0), 3: "E", 4: (120.0, 56.0, 24.0)}
    img.save(path, format="JPEG", exif=exif)


def test_gps_photo_flagged(content):
    root = content.parent
    d = root / "content/media/robot-arm"
    d.mkdir(parents=True, exist_ok=True)
    _gps_jpeg(d / "phone.jpg")
    Image.new("RGB", (64, 64), "blue").save(d / "clean.jpg")
    v = guard(root, PRIVATE)
    assert "media-metadata" in rules(v, "content/media/robot-arm/phone.jpg"), v
    assert rules(v, "content/media/robot-arm/clean.jpg") == set()


def test_gps_clip_flagged(content):
    root = content.parent
    d = root / "content/media/robot-arm"
    d.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=64x64:d=0.2",
                    "-metadata", "location=+14.32+120.94/", "-movflags", "use_metadata_tags",
                    "-y", str(d / "clip.mp4")], check=True)
    v = guard(root, PRIVATE)
    assert "media-metadata" in rules(v, "content/media/robot-arm/clip.mp4"), v


# --- review fix pass: everything `git add -A` would push is scanned ---

def test_whole_tree_is_scanned(content):
    root = content.parent
    write(root, "README.md", "ring +63 900 123 4567\n")
    write(root, "quartz/components/x.tsx", "const n = '0900 123 4567'\n")
    write(root, ".github/notes", "no extension: 09001234567\n")
    _gps_jpeg(root / "snap.jpg")
    v = guard(root, PRIVATE)
    assert "phone" in rules(v, "README.md"), v
    assert "phone" in rules(v, "quartz/components/x.tsx"), v
    assert "phone" in rules(v, ".github/notes"), v
    assert "media-metadata" in rules(v, "snap.jpg"), v


def test_test_code_is_exempt_from_text_rules(content):
    root = content.parent
    write(root, "tools/tests/x.py", "PHONE = '+63 900 123 4567'\n")
    assert rules(guard(root, PRIVATE), "tools/tests/x.py") == set()


def test_git_ignored_files_are_not_scanned(site_repo):
    write(site_repo, "docs/notes.md", "call +63 900 123 4567\n")
    write(site_repo, "README.md", "call +63 900 123 4567\n")  # untracked but not ignored
    v = guard(site_repo, PRIVATE, private_dir=site_repo.parent / "private")
    assert rules(v, "docs/notes.md") == set()
    assert "phone" in rules(v, "README.md"), v


def test_more_phone_formats(content):
    root = content.parent
    for i, phone in enumerate(["+63-900-123-4567", "(0900) 123 4567", "0900.123.4567",
                               "+63 (900) 123 4567"]):
        write(root, f"content/log/q{i}.md", f"text {phone} text\n")
    write(root, "content/log/hash.md", "sha512-ab09001234567cd and id 1209001234567890\n")
    v = guard(root, PRIVATE)
    for i in range(4):
        assert "phone" in rules(v, f"content/log/q{i}.md"), v
    assert rules(v, "content/log/hash.md") == set()


def test_profile_phone_digits_without_prefix(content, tmp_path):
    root = content.parent
    private = tmp_path / "private"
    write(private, "profile.yml", "phone: \"+63 900 765 4321\"\ncity: Testville\n")
    write(root, "content/log/bare.md", "text me at 900 765 4321\n")
    write(root, "content/log/other.md", "part 900 765 4322\n")
    v = guard(root, PRIVATE, private_dir=private)
    assert "phone" in rules(v, "content/log/bare.md"), v
    assert rules(v, "content/log/other.md") == set()


def test_media_metadata_checked_everywhere(content):
    root = content.parent
    d = root / "content/media/robot-arm"
    d.mkdir(parents=True, exist_ok=True)
    _gps_jpeg(d / "phone.jfif")
    _gps_jpeg(root / "content/projects/inline.jpg")
    (d / "raw.dng").write_bytes(b"\x13\x37 not an image " * 20)
    v = guard(root, PRIVATE)
    assert "media-metadata" in rules(v, "content/media/robot-arm/phone.jfif"), v
    assert "media-metadata" in rules(v, "content/projects/inline.jpg"), v
    assert "media-metadata" in rules(v, "content/media/robot-arm/raw.dng"), v


def test_base64_is_not_an_address(content):
    root = content.parent
    write(root, "quartz/util/map.json", '{"x": "tkbWwLo+vNcnRBl/Lot97KVV0wg"}\n')
    assert rules(guard(root, PRIVATE), "quartz/util/map.json") == set()


def test_tool_code_may_name_the_private_folder(content):
    root = content.parent
    write(root, "tools/pf/x.py", 'DEFAULT = "portfolio-private"\n')
    write(root, "tools/pf/y.py", 'CALL = "+63 900 123 4567"\n')
    v = guard(root, PRIVATE)
    assert rules(v, "tools/pf/x.py") == set()
    assert "phone" in rules(v, "tools/pf/y.py"), v
