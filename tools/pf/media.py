"""Web copies of photos and clips, with all metadata stripped. Originals are never touched."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

LONG_SIDE = 1600
CLIP_HEIGHT = 720
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".tif", ".tiff", ".bmp"}


class ClipTooLong(Exception):
    def __init__(self, seconds: float):
        super().__init__(f"clip is {seconds:.1f} s; upload it as an unlisted YouTube video and link it")
        self.seconds = seconds


def _run(args: list) -> None:
    r = subprocess.run([str(a) for a in args], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"{args[0]} failed: {r.stderr.decode('utf-8', 'replace')[-800:]}")


def _save_web_jpeg(img, out: Path) -> None:
    from PIL import ImageOps
    img = ImageOps.exif_transpose(img).convert("RGB")
    img.thumbnail((LONG_SIDE, LONG_SIDE))
    img.save(out, "JPEG", quality=85, optimize=True)  # no exif= argument: metadata is dropped


def process_image(src: Path, dst_dir: Path, name: str) -> Path:
    """JPEG, longest side at most 1600 px, upright, no metadata."""
    from PIL import Image
    dst_dir.mkdir(parents=True, exist_ok=True)
    out = dst_dir / f"{name}.jpg"
    try:
        with Image.open(src) as img:
            _save_web_jpeg(img, out)
    except Exception:
        # formats Pillow cannot read (e.g. HEIC): let FFmpeg decode it, then finish with Pillow
        with tempfile.TemporaryDirectory() as tmp:
            png = Path(tmp) / "frame.png"
            _run(["ffmpeg", "-v", "error", "-i", src, "-frames:v", "1", "-map_metadata", "-1", "-y", png])
            with Image.open(png) as img:
                _save_web_jpeg(img, out)
    return out


def duration(src: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", str(src)], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe could not read {src}")
    return float(r.stdout.decode().strip())


def process_clip(src: Path, dst_dir: Path, name: str, max_seconds: int = 30) -> Path:
    """H.264 MP4, at most 720 p tall, no audio, no metadata, fast start."""
    seconds = duration(src)
    if seconds > max_seconds:
        raise ClipTooLong(seconds)
    dst_dir.mkdir(parents=True, exist_ok=True)
    out = dst_dir / f"{name}.mp4"
    _run(["ffmpeg", "-v", "error", "-i", src,
          "-vf", f"scale=-2:'min({CLIP_HEIGHT},ih)'",
          "-c:v", "libx264", "-crf", "28", "-preset", "slow", "-pix_fmt", "yuv420p",
          "-an", "-map_metadata", "-1", "-map_metadata:s:v", "-1",
          "-movflags", "+faststart", "-y", out])
    return out


def process(srcs: list[Path], dst_dir: Path, name: str | None = None) -> list[Path]:
    """Process several files; `name` becomes name, name-2, name-3 …; else the source stem."""
    outs = []
    for i, src in enumerate(srcs, start=1):
        base = (name if i == 1 else f"{name}-{i}") if name else src.stem.lower().replace(" ", "-")
        if src.suffix.lower() in IMAGE_EXT:
            outs.append(process_image(src, dst_dir, base))
        else:
            outs.append(process_clip(src, dst_dir, base))
    return outs
