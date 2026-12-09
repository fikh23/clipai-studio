import subprocess
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
EXPORT_DIR = PROJECT_ROOT / "storage" / "exports"


def render_clip(
    video_path: str,
    start_time: float,
    end_time: float,
    output_name: str
) -> dict:
    source = Path(video_path).resolve()

    if not source.is_file():
        raise FileNotFoundError("Video sumber tidak ditemukan.")

    duration = end_time - start_time

    if start_time < 0 or duration < 1:
        raise ValueError("Waktu pemotongan video tidak valid.")

    if duration < 30 or duration > 60:
        raise ValueError("Durasi klip harus antara 30 sampai 60 detik.")

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    safe_name = Path(output_name).stem
    destination = EXPORT_DIR / f"{safe_name}.mp4"

    command = [
        "ffmpeg",
        "-y",
        "-ss", str(start_time),
        "-i", str(source),
        "-t", str(duration),
        "-map", "0:v:0",
        "-map", "0:a?",
        "-vf",
        "scale=720:1280:force_original_aspect_ratio=increase,"
        "crop=720:1280",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "128k",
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
            raise RuntimeError(
                f"FFmpeg gagal memproses video: {result.stderr[-2000:]}"
            )

        if not destination.is_file() or destination.stat().st_size == 0:
            raise RuntimeError("File klip gagal dibuat.")

        return {
            "filename": destination.name,
            "storage_path": str(destination.relative_to(PROJECT_ROOT)),
            "size_bytes": destination.stat().st_size,
            "duration_seconds": duration,
            "width": 720,
            "height": 1280
        }

    except Exception:
        if destination.exists():
            destination.unlink()
        raise
