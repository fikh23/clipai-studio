import json
import subprocess
from pathlib import Path


def get_video_metadata(video_path: str) -> dict:
    path = Path(video_path).resolve()

    if not path.is_file():
        raise FileNotFoundError("File video tidak ditemukan.")

    command = [
        "ffprobe",
        "-v", "error",
        "-show_entries",
        "format=duration,format_name,size:stream=codec_type,codec_name,width,height",
        "-of", "json",
        str(path)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True,
        timeout=120
    )

    data = json.loads(result.stdout)

    video_stream = next(
        (
            stream for stream in data.get("streams", [])
            if stream.get("codec_type") == "video"
        ),
        {}
    )

    audio_stream = next(
        (
            stream for stream in data.get("streams", [])
            if stream.get("codec_type") == "audio"
        ),
        None
    )

    format_data = data.get("format", {})

    return {
        "duration_seconds": float(format_data.get("duration", 0)),
        "format": format_data.get("format_name"),
        "size_bytes": int(format_data.get("size", 0)),
        "width": video_stream.get("width"),
        "height": video_stream.get("height"),
        "video_codec": video_stream.get("codec_name"),
        "audio_codec": audio_stream.get("codec_name") if audio_stream else None,
        "has_audio": audio_stream is not None
    }
