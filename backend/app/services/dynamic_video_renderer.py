import bisect
import subprocess
import uuid

from pathlib import Path

import cv2

from app.services.smart_camera_v2 import analyze_dynamic_camera


PROJECT_ROOT = Path(__file__).resolve().parents[3]
EXPORT_DIR = PROJECT_ROOT / "storage" / "exports"

OUTPUT_WIDTH = 720
OUTPUT_HEIGHT = 1280


def interpolate_focus(focus_data, current_time):
    times = [item["time"] for item in focus_data]

    index = bisect.bisect_right(times, current_time)

    if index <= 0:
        return focus_data[0]

    if index >= len(focus_data):
        return focus_data[-1]

    previous = focus_data[index - 1]
    following = focus_data[index]

    interval = following["time"] - previous["time"]

    if interval <= 0:
        return previous

    ratio = (current_time - previous["time"]) / interval

    result = {}

    for key in ("focus_x", "focus_y", "zoom"):
        result[key] = (
            previous[key]
            + ratio * (following[key] - previous[key])
        )

    return result


def calculate_crop(frame, focus):
    height, width = frame.shape[:2]

    target_ratio = OUTPUT_WIDTH / OUTPUT_HEIGHT

    if width / height > target_ratio:
        base_height = height
        base_width = int(height * target_ratio)
    else:
        base_width = width
        base_height = int(width / target_ratio)

    zoom = max(1.0, min(1.15, float(focus["zoom"])))

    crop_width = max(1, int(base_width / zoom))
    crop_height = max(1, int(base_height / zoom))

    crop_width = min(crop_width, width)
    crop_height = min(crop_height, height)

    center_x = int(float(focus["focus_x"]) * width)
    center_y = int(float(focus["focus_y"]) * height)

    x1 = center_x - crop_width // 2
    y1 = center_y - crop_height // 2

    x1 = max(0, min(x1, width - crop_width))
    y1 = max(0, min(y1, height - crop_height))

    x2 = x1 + crop_width
    y2 = y1 + crop_height

    cropped = frame[y1:y2, x1:x2]

    return cv2.resize(
        cropped,
        (OUTPUT_WIDTH, OUTPUT_HEIGHT),
        interpolation=cv2.INTER_LANCZOS4
    )


def render_dynamic_clip(
    video_path: str,
    start_time: float,
    end_time: float,
    output_name: str
) -> dict:

    source = Path(video_path).resolve()

    if not source.is_file():
        raise FileNotFoundError("Video sumber tidak ditemukan.")

    duration = end_time - start_time

    if duration < 30 or duration > 60:
        raise ValueError(
            "Durasi klip harus antara 30 sampai 60 detik."
        )

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    safe_name = Path(output_name).stem

    if not safe_name:
        raise ValueError("Nama file output tidak valid.")

    destination = EXPORT_DIR / f"{safe_name}.mp4"

    if destination.resolve() == source:
        raise ValueError("File output tidak boleh menimpa video sumber.")

    temp_name = f".{uuid.uuid4().hex}_silent.mp4"
    temp_path = EXPORT_DIR / temp_name

    capture = cv2.VideoCapture(str(source))

    if not capture.isOpened():
        raise RuntimeError("Video sumber gagal dibuka.")

    fps = capture.get(cv2.CAP_PROP_FPS)

    if fps <= 0:
        capture.release()
        raise RuntimeError("FPS video tidak valid.")

    # Analisis fokus pada rentang video yang diminta.
    analysis = analyze_dynamic_camera(
        str(source),
        start_time=start_time,
        end_time=end_time
    )

    focus_data = analysis["focus_data"]

    if not focus_data:
        capture.release()
        raise RuntimeError("Data fokus AI tidak tersedia.")

    codec = cv2.VideoWriter_fourcc(*"mp4v")

    writer = cv2.VideoWriter(
        str(temp_path),
        codec,
        fps,
        (OUTPUT_WIDTH, OUTPUT_HEIGHT)
    )

    if not writer.isOpened():
        capture.release()
        raise RuntimeError("VideoWriter gagal dibuat.")

    total_frames = round(duration * fps)
    processed_frames = 0

    try:
        capture.set(
            cv2.CAP_PROP_POS_MSEC,
            start_time * 1000
        )

        for frame_index in range(total_frames):
            success, frame = capture.read()

            if not success:
                break

            current_time = frame_index / fps

            focus = interpolate_focus(
                focus_data,
                current_time
            )

            output_frame = calculate_crop(frame, focus)

            writer.write(output_frame)
            processed_frames += 1

    finally:
        capture.release()
        writer.release()

    try:
        if processed_frames == 0:
            raise RuntimeError("Tidak ada frame yang berhasil dirender.")

        if processed_frames < total_frames:
            raise RuntimeError(
                f"Frame tidak lengkap: {processed_frames}/{total_frames}"
            )

        command = [
            "ffmpeg",
            "-y",
            "-i", str(temp_path),
            "-ss", str(start_time),
            "-i", str(source),
            "-t", str(duration),
            "-map", "0:v:0",
            "-map", "1:a?",
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "22",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "160k",
            "-movflags", "+faststart",
            str(destination)
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=1800
        )

        if result.returncode != 0:
            raise RuntimeError(
                f"FFmpeg gagal: {result.stderr[-2000:]}"
            )

        if not destination.is_file() or destination.stat().st_size == 0:
            raise RuntimeError("File hasil render tidak valid.")

        return {
            "filename": destination.name,
            "storage_path": str(destination.relative_to(PROJECT_ROOT)),
            "size_bytes": destination.stat().st_size,
            "duration_seconds": duration,
            "width": OUTPUT_WIDTH,
            "height": OUTPUT_HEIGHT,
            "fps": fps,
            "processed_frames": processed_frames
        }

    except Exception:
        if destination.exists():
            destination.unlink()
        raise

    finally:
        if temp_path.exists():
            temp_path.unlink()
