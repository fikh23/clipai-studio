import whisper
from pathlib import Path

# Konfigurasi model
MODEL_NAME = "medium"
LANGUAGE = "id"

_model = None


def get_whisper_model():
    global _model

    if _model is None:
        print(f"Memuat model Whisper: {MODEL_NAME}")
        _model = whisper.load_model(MODEL_NAME)

    return _model


def transcribe_audio(
    audio_path: str,
    language: str = LANGUAGE
) -> dict:
    path = Path(audio_path).resolve()

    if not path.is_file():
        raise FileNotFoundError(
            f"File audio tidak ditemukan: {path}"
        )

    model = get_whisper_model()

    print("Memulai proses transkripsi...")
    print(f"Bahasa: {language}")

    result = model.transcribe(
        str(path),
        language=language,
        task="transcribe",
        fp16=False,
        verbose=False,
        word_timestamps=True,

        # Membantu konsistensi hasil pengenalan
        temperature=0.0,
        condition_on_previous_text=True,
    )

    segments = []
    all_words = []

    for segment in result.get("segments", []):
        words = []

        for word in segment.get("words", []):
            start = word.get("start")
            end = word.get("end")
            text = word.get("word", "").strip()

            if start is None or end is None or not text:
                continue

            item = {
                "start": float(start),
                "end": float(end),
                "text": text
            }

            words.append(item)
            all_words.append(item)

        segments.append({
            "start": float(segment["start"]),
            "end": float(segment["end"]),
            "text": segment.get("text", "").strip(),
            "words": words
        })

    full_text = result.get("text", "").strip()

    print("Transkripsi selesai.")
    print(f"Jumlah segmen: {len(segments)}")
    print(f"Jumlah kata: {len(all_words)}")

    return {
        "language": result.get("language"),
        "text": full_text,
        "segments": segments,
        "words": all_words
    }
