from pathlib import Path


def format_srt_time(seconds: float) -> str:
    milliseconds = round(seconds * 1000)

    hours = milliseconds // 3_600_000
    milliseconds %= 3_600_000

    minutes = milliseconds // 60_000
    milliseconds %= 60_000

    secs = milliseconds // 1000
    milliseconds %= 1000

    return (
        f"{hours:02}:"
        f"{minutes:02}:"
        f"{secs:02},"
        f"{milliseconds:03}"
    )


def generate_srt(
    segments: list[dict],
    clip_start: float,
    clip_end: float,
    output_path: str
) -> dict:
    destination = Path(output_path).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)

    entries = []

    for segment in segments:
        start = float(segment["start"])
        end = float(segment["end"])
        text = segment.get("text", "").strip()

        if not text or end <= clip_start or start >= clip_end:
            continue

        local_start = max(start, clip_start) - clip_start
        local_end = min(end, clip_end) - clip_start

        if local_end <= local_start:
            continue

        entries.append(
            f"{len(entries) + 1}\n"
            f"{format_srt_time(local_start)} --> "
            f"{format_srt_time(local_end)}\n"
            f"{text}\n"
        )

    destination.write_text("\n".join(entries), encoding="utf-8")

    return {
        "filename": destination.name,
        "storage_path": str(destination),
        "subtitle_count": len(entries),
        "size_bytes": destination.stat().st_size
    }


def generate_word_srt(
    words: list[dict],
    clip_start: float,
    clip_end: float,
    output_path: str
) -> dict:
    destination = Path(output_path).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)

    entries = []

    for word in words:
        start = float(word["start"])
        end = float(word["end"])
        text = word.get("text", "").strip()

        if not text or end <= clip_start or start >= clip_end:
            continue

        local_start = max(start, clip_start) - clip_start
        local_end = min(end, clip_end) - clip_start

        if local_end <= local_start:
            continue

        entries.append(
            f"{len(entries) + 1}\n"
            f"{format_srt_time(local_start)} --> "
            f"{format_srt_time(local_end)}\n"
            f"{text}\n"
        )

    destination.write_text("\n".join(entries), encoding="utf-8")

    return {
        "filename": destination.name,
        "storage_path": str(destination),
        "subtitle_count": len(entries),
        "size_bytes": destination.stat().st_size
    }
