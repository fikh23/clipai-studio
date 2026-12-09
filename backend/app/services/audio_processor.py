import subprocess
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
AUDIO_DIR = PROJECT_ROOT / "storage" / "audio"


def extract_audio(video_path: str) -> dict:
    source = Path(video_path).resolve()

    if not source.is_file():
        raise FileNotFoundError("File video tidak ditemukan.")

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    audio_filename = f"{source.stem}_audio.wav"
    destination = AUDIO_DIR / audio_filename

    command = [
        "ffmpeg",
        "-y",
        "-i", str(source),
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-c:a", "pcm_s16le",
        str(destination)
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=600
        )

        if result.returncode != 0:
            raise RuntimeError("FFmpeg gagal mengekstrak audio.")

        if not destination.is_file() or destination.stat().st_size == 0:
            raise RuntimeError("File audio gagal dibuat.")

        return {
            "audio_path": str(destination),
            "filename": destination.name,
            "size_bytes": destination.stat().st_size,
            "format": "wav",
            "sample_rate": 16000,
            "channels": 1
        }

    except Exception:
        if destination.exists():
            destination.unlink()
        raise
