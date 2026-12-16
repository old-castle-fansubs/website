"""Turn a release's scanned media info into rows for its info table."""

from typing import Any

LANGUAGE_NAMES = {
    "jpn": "Japanese",
    "eng": "English",
    "pol": "Polish",
    "rum": "Romanian",
    "ron": "Romanian",
    "ita": "Italian",
    "fre": "French",
    "fra": "French",
    "ger": "German",
    "deu": "German",
    "spa": "Spanish",
    "por": "Portuguese",
    "dut": "Dutch",
    "nld": "Dutch",
    "en": "English",
    "pl": "Polish",
    "ro": "Romanian",
    "it": "Italian",
    "fr": "French",
    "de": "German",
    "es": "Spanish",
    "pt": "Portuguese",
    "nl": "Dutch",
}
NAMED_ASPECTS = {"4:3": 4 / 3, "16:9": 16 / 9}


def _unique(values) -> list:
    out = []
    for value in values:
        if value and value not in out:
            out.append(value)
    return out


def language_name(code: str | None) -> str | None:
    if not code or code == "und":
        return None
    return LANGUAGE_NAMES.get(code.lower(), code)


def aspect_name(video: dict[str, Any]) -> str | None:
    """Name the display aspect, snapping near-misses to 4:3 or 16:9."""
    text = video.get("aspect")
    try:
        width, height = (int(part) for part in text.split(":"))
        ratio = width / height
    except (AttributeError, ValueError, ZeroDivisionError):
        if not video.get("width") or not video.get("height"):
            return None
        ratio = video["width"] / video["height"]
    for name, value in NAMED_ASPECTS.items():
        if abs(ratio - value) / value < 0.04:
            return name
    return f"{ratio:.2f}:1"


def duration_name(seconds: float) -> str:
    minutes = round(seconds / 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours} h {minutes} min" if hours else f"{minutes} min"


def media_rows(
    info: dict[str, Any], episode_count: int
) -> list[tuple[str, str]]:
    """Rows of (label, value) describing a release, for archivists."""
    if not info:
        return []
    rows: list[tuple[str, str]] = []
    videos = info.get("video", [])
    if videos:
        codecs = _unique(
            " ".join(
                filter(
                    None,
                    [
                        v.get("codec"),
                        v.get("profile"),
                        f"{v['bit_depth']}-bit" if v.get("bit_depth") else None,
                    ],
                )
            )
            for v in videos
        )
        resolutions = _unique(
            f"{v['width']}×{v['height']}"
            for v in videos
            if v.get("width") and v.get("height")
        )
        aspects = _unique(aspect_name(v) for v in videos)
        rates = _unique(
            f"{v['frame_rate']} fps" for v in videos if v.get("frame_rate")
        )
        rows.append(("Video", ", ".join(codecs)))
        picture = " · ".join(
            filter(
                None,
                [
                    ", ".join(resolutions)
                    + (f" ({', '.join(aspects)})" if aspects else ""),
                    ", ".join(rates),
                ],
            )
        )
        if picture:
            rows.append(("Picture", picture))
    audio = info.get("audio", [])
    if audio:
        formats = _unique(
            " ".join(filter(None, [a.get("codec"), a.get("channels")]))
            for a in audio
        )
        audio_languages = _unique(language_name(a.get("language")) for a in audio)
        rows.append(
            (
                "Audio",
                ", ".join(audio_languages + formats)
                if not audio_languages
                else f"{', '.join(audio_languages)} · {', '.join(formats)}",
            )
        )
    subtitles = info.get("subtitles", [])
    if subtitles:
        # The languages are shown with their flags by the template.
        formats = _unique(s.get("format") for s in subtitles)
        rows.append(("Subtitles", f"{', '.join(formats)}, softsubbed"))
    extras = []
    if info.get("chapters"):
        extras.append("chapters")
    if info.get("fonts"):
        extras.append(
            f"{info['fonts']} embedded font{'s' if info['fonts'] != 1 else ''}"
        )
    container = info.get("container")
    if container:
        rows.append(
            (
                "Container",
                (container + (" (.mkv)" if container == "Matroska" else ""))
                + (f" · {', '.join(extras)}" if extras else ""),
            )
        )
    if info.get("duration"):
        runtime = duration_name(info["duration"])
        if episode_count > 1:
            runtime += (
                f" · about {duration_name(info['duration'] / episode_count)}"
                " per episode"
            )
        rows.append(("Runtime", runtime))
    return rows
