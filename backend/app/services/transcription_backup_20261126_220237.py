import whisper
from pathlib import Path


MODEL_NAME = "small"

_model = None


def get_whisper_model():
    global _model

    if _model is None:
        print(f"Memuat model Whisper: {MODEL_NAME}")
        _model = whisper.load_model(MODEL_NAME)

    return _model


def transcribe_audio(audio_path: str, language: str = "Indonesian") -> dict:
    path = Path(audio_path).resolve()

    if not path.is_file():
        raise FileNotFoundError("File audio tidak ditemukan.")

    model = get_whisper_model()

    result = model.transcribe(
        str(path),
        language=language,
        task="transcribe",
        fp16=False,
        verbose=False,
        word_timestamps=True
    )

    segments = []
    all_words = []

    for segment in result.get("segments", []):
        words = []

        for word in segment.get("words", []):
            item = {
                "start": float(word["start"]),
                "end": float(word["end"]),
                "text": word["word"].strip()
            }

            words.append(item)
            all_words.append(item)

        segments.append({
            "start": float(segment["start"]),
            "end": float(segment["end"]),
            "text": segment["text"].strip(),
            "words": words
        })

    return {
        "language": result.get("language"),
        "text": result.get("text", "").strip(),
        "segments": segments,
        "words": all_words
    }
