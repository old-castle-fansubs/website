import json
import os
import subprocess
from fractions import Fraction
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from oc_website.models import ProjectRelease

VIDEO_CODECS = {
    "h264": "H.264",
    "hevc": "H.265",
    "av1": "AV1",
    "mpeg2video": "MPEG-2",
    "mpeg4": "MPEG-4 Part 2",
    "vp9": "VP9",
}
AUDIO_CODECS = {
    "aac": "AAC",
    "flac": "FLAC",
    "opus": "Opus",
    "ac3": "AC-3",
    "eac3": "E-AC-3",
    "mp3": "MP3",
    "mp2": "MP2",
    "vorbis": "Vorbis",
    "pcm_s16le": "PCM",
    "pcm_s24le": "PCM",
}
SUBTITLE_CODECS = {
    "ass": "ASS",
    "ssa": "SSA",
    "subrip": "SRT",
    "hdmv_pgs_subtitle": "PGS",
    "dvd_subtitle": "VobSub",
}
CHANNELS = {1: "1.0", 2: "2.0", 6: "5.1", 8: "7.1"}


def probe(path: Path) -> dict[str, Any]:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            "-show_chapters",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def _frame_rate(text: str) -> str | None:
    try:
        rate = Fraction(text)
    except (ValueError, ZeroDivisionError):
        return None
    if not rate:
        return None
    return f"{float(rate):.3f}".rstrip("0").rstrip(".")


def _bit_depth(stream: dict[str, Any]) -> int | None:
    if stream.get("bits_per_raw_sample"):
        return int(stream["bits_per_raw_sample"])
    pix_fmt = stream.get("pix_fmt", "")
    if pix_fmt.endswith(("10le", "10be")):
        return 10
    if pix_fmt.endswith(("12le", "12be")):
        return 12
    if pix_fmt:
        return 8
    return None


def describe_file(info: dict[str, Any]) -> dict[str, Any]:
    """Reduce one file's ffprobe output to what the release page shows."""
    video, audio, subtitles, fonts = [], [], [], 0
    for stream in info.get("streams", []):
        kind = stream.get("codec_type")
        name = stream.get("codec_name", "")
        tags = stream.get("tags", {})
        if kind == "video" and not stream.get("disposition", {}).get(
            "attached_pic"
        ):
            video.append(
                {
                    "codec": VIDEO_CODECS.get(name, name.upper()),
                    "profile": stream.get("profile"),
                    "bit_depth": _bit_depth(stream),
                    "width": stream.get("width"),
                    "height": stream.get("height"),
                    "aspect": stream.get("display_aspect_ratio"),
                    "frame_rate": _frame_rate(stream.get("avg_frame_rate", "")),
                    "scan": (
                        "progressive"
                        if stream.get("field_order", "progressive")
                        in ("progressive", "unknown")
                        else "interlaced"
                    ),
                }
            )
        elif kind == "audio":
            channels = stream.get("channels")
            audio.append(
                {
                    "codec": AUDIO_CODECS.get(name, name.upper()),
                    "channels": CHANNELS.get(channels, str(channels or "")),
                    "sample_rate": int(stream.get("sample_rate") or 0) or None,
                    "language": tags.get("language"),
                    "title": tags.get("title"),
                }
            )
        elif kind == "subtitle":
            subtitles.append(
                {
                    "format": SUBTITLE_CODECS.get(name, name.upper()),
                    "language": tags.get("language"),
                    "title": tags.get("title"),
                }
            )
        elif kind == "attachment" and (
            tags.get("mimetype", "").startswith(("font/", "application/x-font"))
            or tags.get("filename", "").lower().endswith((".ttf", ".otf"))
        ):
            fonts += 1
    fmt = info.get("format", {})
    return {
        "container": (
            "Matroska"
            if "matroska" in fmt.get("format_name", "")
            else fmt.get("format_long_name") or fmt.get("format_name")
        ),
        "video": video,
        "audio": audio,
        "subtitles": subtitles,
        "chapters": bool(info.get("chapters")),
        "fonts": fonts,
        "duration": float(fmt.get("duration") or 0),
    }


def _unique(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen, out = set(), []
    for item in items:
        key = json.dumps(item, sort_keys=True)
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def summarize(files: list[dict[str, Any]]) -> dict[str, Any]:
    """Merge per-file descriptions into one for the release."""
    if not files:
        return {}
    return {
        "container": files[0]["container"],
        "video": _unique([v for f in files for v in f["video"]]),
        "audio": _unique([a for f in files for a in f["audio"]]),
        "subtitles": _unique([s for f in files for s in f["subtitles"]]),
        "chapters": any(f["chapters"] for f in files),
        "fonts": max(f["fonts"] for f in files),
        "duration": round(sum(f["duration"] for f in files)),
    }


class Command(BaseCommand):
    help = (
        "Fill in file sizes and media info of releases from the release "
        "files found by name under the given directory."
    )

    def add_arguments(self, parser) -> None:
        parser.add_argument("directory", type=Path)
        parser.add_argument(
            "--project", help="Only releases of the project with this slug."
        )

    def handle(
        self, directory: Path, project: str | None = None, **options
    ) -> None:
        if not directory.is_dir():
            raise CommandError(f"{directory} is not a directory")
        paths: dict[str, Path] = {}
        for root, _dirs, names in os.walk(directory):
            for name in names:
                paths.setdefault(name, Path(root) / name)

        releases = ProjectRelease.objects.prefetch_related("files")
        if project:
            releases = releases.filter(project__slug=project)
        for release in releases:
            self._scan(release, paths)

    @transaction.atomic
    def _scan(self, release: ProjectRelease, paths: dict[str, Path]) -> None:
        files = list(release.files.all())
        found = [(f, paths.get(Path(f.file_name).name)) for f in files]
        missing = [f.file_name for f, path in found if path is None]
        descriptions = []
        for file, path in found:
            if path is None:
                continue
            description = describe_file(probe(path))
            file.size = path.stat().st_size
            file.duration = description["duration"] or None
            file.save(update_fields=["size", "duration"])
            descriptions.append(description)
        if missing:
            self.stderr.write(
                f"{release}: {len(missing)} of {len(files)} files not found"
            )
            return
        release.size = sum(f.size for f in files)
        release.media_info = summarize(descriptions)
        release.save(update_fields=["size", "media_info"])
        self.stdout.write(f"{release}: {len(files)} files")
