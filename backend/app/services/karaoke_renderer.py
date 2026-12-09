import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def render_karaoke(
    video_path: str,
    words: list[dict],
    output_path: str,
    segments: list[dict] | None = None,
) -> dict:
    source = Path(video_path).resolve()
    destination = Path(output_path).resolve()

    if not source.is_file():
        raise FileNotFoundError("Video sumber tidak ditemukan.")

    if destination.exists():
        raise FileExistsError("File output sudah ada.")

    destination.parent.mkdir(parents=True, exist_ok=True)

    capture = cv2.VideoCapture(str(source))
    if not capture.isOpened():
        raise RuntimeError("Video gagal dibuka.")

    fps = capture.get(cv2.CAP_PROP_FPS)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))

    if fps <= 0 or total_frames <= 0:
        capture.release()
        raise RuntimeError("Metadata video tidak valid.")

    font_paths = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
    ]
    font_path = next(
        (p for p in font_paths if Path(p).is_file()), None
    )
    font = (
        ImageFont.truetype(font_path, 38)
        if font_path else ImageFont.load_default()
    )

    # Berikan durasi minimum agar kata bertimestamp pendek
    # atau nol tetap dapat ditampilkan sebagai subtitle.
    MIN_WORD_DURATION = 0.14

    valid_words = sorted(
        [
            {
                "start": float(item["start"]),
                "end": max(
                    float(item["end"]),
                    float(item["start"]) + MIN_WORD_DURATION
                ),
                "text": str(item["text"]).strip(),
            }
            for item in words
            if str(item.get("text", "")).strip()
        ],
        key=lambda item: item["start"],
    )

    if not valid_words:
        capture.release()
        raise ValueError("Tidak ada timestamp kata yang valid.")

    # Gunakan batas kalimat asli Whisper.
    groups = []

    if segments:
        for segment in segments:
            group_words = sorted(
                [
                    {
                        "start": float(word["start"]),
                        "end": max(
                            float(word["end"]),
                            float(word["start"]) + MIN_WORD_DURATION
                        ),
                        "text": str(word["text"]).strip(),
                    }
                    for word in segment.get("words", [])
                    if str(word.get("text", "")).strip()
                ],
                key=lambda item: item["start"],
            )

            if group_words:
                groups.append({
                    "start": float(segment["start"]),
                    "end": max(
                        float(segment["end"]),
                        max(word["end"] for word in group_words)
                    ),
                    "words": group_words,
                })

    # Fallback jika data segment tidak tersedia.
    if not groups:
        current = []

        for word in valid_words:
            if current:
                previous = current[-1]
                if (
                    word["start"] - previous["end"] > 0.65
                    or len(current) >= 8
                ):
                    groups.append({
                        "start": current[0]["start"],
                        "end": current[-1]["end"],
                        "words": current,
                    })
                    current = []

            current.append(word)

        if current:
            groups.append({
                "start": current[0]["start"],
                "end": current[-1]["end"],
                "words": current,
            })

    groups.sort(key=lambda item: item["start"])

    # Layout dihitung sekali per kalimat.
    layout_draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    space_width = layout_draw.textbbox(
        (0, 0), " ", font=font
    )[2]
    line_height = layout_draw.textbbox(
        (0, 0), "Ag", font=font, stroke_width=2
    )[3]

    for group in groups:
        lines = []
        current_line = []
        current_width = 0

        for word in group["words"]:
            word_width = layout_draw.textbbox(
                (0, 0), word["text"],
                font=font, stroke_width=2
            )[2]

            needed = word_width + (
                space_width if current_line else 0
            )

            if current_line and current_width + needed > width - 70:
                lines.append(current_line)
                current_line = []
                current_width = 0
                needed = word_width

            current_line.append(word)
            current_width += needed

        if current_line:
            lines.append(current_line)

        group["lines"] = lines

    def draw_karaoke(frame, group, current_time):
        image = Image.fromarray(
            cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        )
        draw = ImageDraw.Draw(image)

        visible_words = [
            word for word in group["words"]
            if word["start"] <= current_time
        ]

        if not visible_words:
            return frame

        visible_lines = []
        current_line = []
        current_width = 0

        for word in visible_words:
            word_width = draw.textbbox(
                (0, 0), word["text"],
                font=font, stroke_width=2
            )[2]

            needed = word_width + (
                space_width if current_line else 0
            )

            if current_line and current_width + needed > width - 70:
                visible_lines.append(current_line)
                current_line = []
                current_width = 0
                needed = word_width

            current_line.append(word)
            current_width += needed

        if current_line:
            visible_lines.append(current_line)

        lines = visible_lines[-2:]

        y = height - 115 - (
            len(lines) * line_height + (len(lines) - 1) * 8
        )

        active_word = None
        for word in visible_words:
            if word["start"] <= current_time < word["end"]:
                active_word = word
                break

        if active_word is None:
            active_word = visible_words[-1]

        for line in lines:
            widths = [
                draw.textbbox(
                    (0, 0), word["text"],
                    font=font, stroke_width=2
                )[2]
                for word in line
            ]

            total_width = sum(widths) + space_width * (len(line) - 1)
            x = (width - total_width) // 2

            for word, word_width in zip(line, widths):
                color = (
                    "#FACC15"
                    if word is active_word
                    else "#FFFFFF"
                )

                draw.text(
                    (x, y),
                    word["text"],
                    font=font,
                    fill=color,
                    stroke_width=2,
                    stroke_fill="#000000"
                )

                x += word_width + space_width

            y += line_height + 8

        return cv2.cvtColor(
            np.array(image),
            cv2.COLOR_RGB2BGR
        )

    temp_path = destination.with_name(
        f"_{destination.stem}_silent.mp4"
    )

    if temp_path.exists():
        capture.release()
        raise FileExistsError("File sementara sudah ada.")

    writer = cv2.VideoWriter(
        str(temp_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height),
    )

    if not writer.isOpened():
        capture.release()
        raise RuntimeError("VideoWriter gagal dibuat.")

    frame_index = 0
    group_index = 0

    try:
        while True:
            success, frame = capture.read()
            if not success:
                break

            current_time = frame_index / fps

            while (
                group_index < len(groups)
                and current_time >= groups[group_index]["end"]
            ):
                group_index += 1

            if group_index < len(groups):
                group = groups[group_index]

                if (
                    group["start"] <= current_time < group["end"]
                ):
                    frame = draw_karaoke(
                        frame, group, current_time
                    )

            writer.write(frame)
            frame_index += 1

    finally:
        capture.release()
        writer.release()

    try:
        if frame_index != total_frames:
            raise RuntimeError(
                f"Frame tidak lengkap: {frame_index}/{total_frames}"
            )

        command = [
            "ffmpeg", "-y",
            "-i", str(temp_path),
            "-i", str(source),
            "-map", "0:v:0",
            "-map", "1:a?",
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "22",
            "-pix_fmt", "yuv420p",
            "-c:a", "copy",
            "-movflags", "+faststart",
            str(destination),
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=1800,
        )

        if result.returncode != 0:
            raise RuntimeError(result.stderr[-2000:])

        return {
            "filename": destination.name,
            "storage_path": str(destination),
            "size_bytes": destination.stat().st_size,
            "duration_seconds": frame_index / fps,
            "width": width,
            "height": height,
            "fps": fps,
            "processed_frames": frame_index,
            "word_count": len(valid_words),
            "sentence_count": len(groups),
        }

    except Exception:
        destination.unlink(missing_ok=True)
        raise

    finally:
        temp_path.unlink(missing_ok=True)
