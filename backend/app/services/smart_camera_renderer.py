import subprocess
from bisect import bisect_right
from pathlib import Path

import cv2

from app.services.smart_camera import analyze_camera_focus


PROJECT_ROOT = Path(__file__).resolve().parents[3]
EXPORT_DIR = PROJECT_ROOT / "storage" / "exports"


def interpolate_focus(data, times, current_time):
    index = bisect_right(times, current_time)

    if index <= 0:
        return data[0]

    if index >= len(data):
        return data[-1]

    left = data[index - 1]
    right = data[index]

    span = right["time"] - left["time"]

    if span <= 0:
        return left

    ratio = (current_time - left["time"]) / span

    return {
        "focus_x": left["focus_x"] + (
            right["focus_x"] - left["focus_x"]
        ) * ratio,
        "focus_y": left["focus_y"] + (
            right["focus_y"] - left["focus_y"]
        ) * ratio,
        "zoom": left["zoom"] + (
            right["zoom"] - left["zoom"]
        ) * ratio
    }


def render_smart_camera(video_path: str, output_name: str) -> dict:
    source = Path(video_path).resolve()

    if not source.is_file():
        raise FileNotFoundError("Video sumber tidak ditemukan.")

    analysis = analyze_camera_focus(str(source))
    focus_data = analysis["focus_data"]

    if not focus_data:
        raise RuntimeError("Data fokus kamera kosong.")

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    safe_name = Path(output_name).stem
    destination = EXPORT_DIR / f"{safe_name}.mp4"
    temporary = EXPORT_DIR / f"{safe_name}_silent.mp4"

    capture = cv2.VideoCapture(str(source))

    if not capture.isOpened():
        raise RuntimeError("Video gagal dibuka.")

    fps = capture.get(cv2.CAP_PROP_FPS)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))

    if fps <= 0 or width <= 0 or height <= 0:
        capture.release()
        raise RuntimeError("Informasi video tidak valid.")

    writer = cv2.VideoWriter(
        str(temporary),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height)
    )

    if not writer.isOpened():
        capture.release()
        raise RuntimeError("VideoWriter gagal dibuat.")

    times = [item["time"] for item in focus_data]
    frame_index = 0

    try:
        while True:
            success, frame = capture.read()

            if not success:
                break

            current_time = frame_index / fps

            focus = interpolate_focus(
                focus_data,
                times,
                current_time
            )

            zoom = max(1.0, min(1.4, focus["zoom"]))

            crop_width = max(2, int(width / zoom))
            crop_height = max(2, int(height / zoom))

            center_x = int(focus["focus_x"] * width)
            center_y = int(focus["focus_y"] * height)

            x1 = max(
                0,
                min(width - crop_width, center_x - crop_width // 2)
            )
            y1 = max(
                0,
                min(height - crop_height, center_y - crop_height // 2)
            )

            cropped = frame[
                y1:y1 + crop_height,
                x1:x1 + crop_width
            ]

            rendered = cv2.resize(
                cropped,
                (width, height),
                interpolation=cv2.INTER_LANCZOS4
            )

            writer.write(rendered)
            frame_index += 1

    finally:
        capture.release()
        writer.release()

    if frame_index == 0 or not temporary.exists():
        raise RuntimeError("Frame video gagal dirender.")

    command = [
        "ffmpeg",
        "-y",
        "-i", str(temporary),
        "-i", str(source),
        "-map", "0:v:0",
        "-map", "1:a?",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "128k",
        "-shortest",
        "-movflags", "+faststart",
        str(destination)
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=1800
        )

        if result.returncode != 0:
            raise RuntimeError(result.stderr[-2000:])

        if not destination.exists() or destination.stat().st_size == 0:
            raise RuntimeError("Video hasil render tidak ditemukan.")

    finally:
        if temporary.exists():
            temporary.unlink()

    return {
        "filename": destination.name,
        "storage_path": str(destination.relative_to(PROJECT_ROOT)),
        "size_bytes": destination.stat().st_size,
        "duration_seconds": frame_index / fps,
        "width": width,
        "height": height,
        "frames_rendered": frame_index
    }
