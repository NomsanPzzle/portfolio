import json
import subprocess
from pathlib import Path

import pytest
from PIL import Image

from pf.guard import guard
from pf.media import ClipTooLong, process_clip, process_image


@pytest.fixture
def odd_dir(tmp_path: Path) -> Path:
    d = tmp_path / "De La Salle University-Dasmariñas" / "arm clips"
    d.mkdir(parents=True)
    return d


def probe(p: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(p)],
                       capture_output=True, check=True)
    return json.loads(r.stdout)


def make_clip(dst: Path, seconds: float, size="1920x1080") -> Path:
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc=s={size}:d={seconds}",
                    "-f", "lavfi", "-i", f"sine=d={seconds}", "-metadata", "location=+14.32+120.94/",
                    "-movflags", "use_metadata_tags", "-shortest", "-y", str(dst)], check=True)
    return dst


def test_image_resized_and_stripped(odd_dir):
    src = odd_dir / "IMG 3494.jpg"
    exif = Image.Exif()
    exif[0x010F] = "Apple"
    exif[0x8825] = {1: "N", 2: (14.0, 19.0, 12.0)}
    Image.new("RGB", (3000, 2000), "red").save(src, exif=exif)
    site = odd_dir / "site"
    out = process_image(src, site / "content/media/robot-arm", "gripper-printed")
    assert out == site / "content/media/robot-arm/gripper-printed.jpg"
    with Image.open(out) as img:
        assert img.size[0] == 1600 and img.size[1] in (1066, 1067)
        assert len(img.getexif()) == 0
    assert guard(site, {}) == []


def test_small_image_not_upscaled(odd_dir):
    src = odd_dir / "small.png"
    Image.new("RGB", (400, 300), "blue").save(src)
    out = process_image(src, odd_dir / "out", "small")
    with Image.open(out) as img:
        assert img.size == (400, 300) and img.format == "JPEG"


def test_clip_720p_no_audio(odd_dir):
    src = make_clip(odd_dir / "IMG_3495.mov", 1.0)
    site = odd_dir / "site"
    out = process_clip(src, site / "content/media/robot-arm", "auto-mode")
    assert out.name == "auto-mode.mp4"
    info = probe(out)
    kinds = [s["codec_type"] for s in info["streams"]]
    assert kinds == ["video"]
    v = info["streams"][0]
    assert v["codec_name"] == "h264" and v["height"] == 720 and v["width"] % 2 == 0
    assert guard(site, {}) == []


def test_clip_too_long_raises(odd_dir):
    src = make_clip(odd_dir / "long.mp4", 3.0, size="320x240")
    with pytest.raises(ClipTooLong) as e:
        process_clip(src, odd_dir / "out", "long", max_seconds=2)
    assert e.value.seconds > 2
    assert not (odd_dir / "out" / "long.mp4").exists()


def test_unicode_path_ok(odd_dir):
    src = make_clip(odd_dir / "clase ñandú.mp4", 0.5, size="320x240")
    out = process_clip(src, odd_dir / "salida ñ", "demo")
    assert out.exists() and probe(out)["streams"][0]["height"] == 240


def test_process_names_several_files(odd_dir):
    from pf.media import process
    a, b = odd_dir / "a.png", odd_dir / "IMG 1.png"
    for p in (a, b):
        Image.new("RGB", (50, 50)).save(p)
    out = odd_dir / "out"
    assert [p.name for p in process([a, b], out, "kit-assembly")] == ["kit-assembly.jpg", "kit-assembly-2.jpg"]
    assert [p.name for p in process([b], out)] == ["img-1.jpg"]
