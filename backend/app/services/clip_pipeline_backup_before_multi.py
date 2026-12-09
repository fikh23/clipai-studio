from pathlib import Path
from uuid import uuid4

from app.db.session import SessionLocal
from app.models.project import Project
from app.models.video import Video
from app.models.clip import Clip

from app.services.video_processor import get_video_metadata
from app.services.audio_processor import extract_audio
from app.services.transcription import transcribe_audio
from app.services.highlight_detector import detect_highlights
from app.services.dynamic_video_renderer import render_dynamic_clip
from app.services.karaoke_renderer import render_karaoke


PROJECT_ROOT = Path(__file__).resolve().parents[3]
EXPORT_DIR = PROJECT_ROOT / "storage" / "exports"


def process_video_pipeline(video_id: int) -> None:
    db = SessionLocal()
    audio_path = None
    dynamic_path = None

    try:
        video = db.get(Video, video_id)

        if video is None:
            raise ValueError("Video tidak ditemukan.")

        project = db.get(Project, video.project_id)

        if project is None:
            raise ValueError("Proyek video tidak ditemukan.")

        video.status = "processing"
        project.status = "processing"
        db.commit()

        source_path = (PROJECT_ROOT / video.storage_path).resolve()

        if not source_path.is_file():
            raise FileNotFoundError("File video sumber tidak ditemukan.")

        metadata = get_video_metadata(str(source_path))

        if not metadata.get("has_audio"):
            raise ValueError("Video tidak memiliki audio untuk ditranskripsi.")

        audio_result = extract_audio(str(source_path))
        audio_path = Path(audio_result["audio_path"])

        transcription = transcribe_audio(str(audio_path))

        segments = transcription.get("segments", [])
        words = transcription.get("words", [])

        if not segments:
            raise ValueError("Transkripsi tidak menghasilkan segmen.")

        highlights = detect_highlights(
            segments,
            min_duration=30,
            max_duration=60,
            limit=5
        )

        if not highlights:
            raise ValueError(
                "Tidak ditemukan kandidat klip berdurasi 30–60 detik."
            )

        # Pilih satu kandidat dengan skor tertinggi untuk pengujian awal.
        best_clip = max(highlights, key=lambda item: item["score"])

        start_time = float(best_clip["start_time"])
        end_time = float(best_clip["end_time"])

        job_id = uuid4().hex

        dynamic_result = render_dynamic_clip(
            video_path=str(source_path),
            start_time=start_time,
            end_time=end_time,
            output_name=f"{job_id}_dynamic"
        )

        dynamic_path = (
            PROJECT_ROOT / dynamic_result["storage_path"]
        ).resolve()

        # Ubah timestamp kata dari waktu video asli ke waktu lokal klip.
        local_words = []

        for word in words:
            word_start = float(word["start"])
            word_end = float(word["end"])
            word_text = str(word.get("text", "")).strip()

            if not word_text:
                continue

            if word_end <= start_time or word_start >= end_time:
                continue

            local_start = max(word_start, start_time) - start_time
            local_end = min(word_end, end_time) - start_time

            if local_end > local_start:
                local_words.append({
                    "start": local_start,
                    "end": local_end,
                    "text": word_text
                })

        if not local_words:
            raise ValueError(
                "Timestamp kata tidak tersedia untuk subtitle karaoke."
            )

        # Pertahankan batas kalimat asli dari Whisper.
        local_segments = []

        for segment in segments:
            segment_start = float(segment["start"])
            segment_end = float(segment["end"])

            if segment_end <= start_time or segment_start >= end_time:
                continue

            local_start = max(segment_start, start_time) - start_time
            local_end = min(segment_end, end_time) - start_time

            segment_words = [
                word for word in local_words
                if word["start"] >= local_start - 0.05
                and word["end"] <= local_end + 0.05
            ]

            if segment_words:
                local_segments.append({
                    "start": local_start,
                    "end": local_end,
                    "words": segment_words
                })

        final_name = f"{job_id}_final.mp4"
        final_path = EXPORT_DIR / final_name

        karaoke_result = render_karaoke(
            video_path=str(dynamic_path),
            words=local_words,
            segments=local_segments,
            output_path=str(final_path)
        )

        final_relative_path = str(
            Path(karaoke_result["storage_path"])
            .resolve()
            .relative_to(PROJECT_ROOT)
        )

        clip = Clip(
            video_id=video.id,
            title=best_clip["title"],
            start_time=start_time,
            end_time=end_time,
            score=float(best_clip["score"]),
            storage_path=final_relative_path,
            status="completed"
        )

        db.add(clip)

        video.status = "completed"
        project.status = "completed"

        db.commit()

        print(
            f"Pipeline selesai. Video ID: {video_id}, "
            f"Clip ID: {clip.id}"
        )

    except Exception as error:
        db.rollback()

        video = db.get(Video, video_id)

        if video is not None:
            video.status = "failed"

            project = db.get(Project, video.project_id)

            if project is not None:
                project.status = "failed"

            db.commit()

        print(f"Pipeline gagal untuk video {video_id}: {error}")

    finally:
        if audio_path and audio_path.exists():
            audio_path.unlink(missing_ok=True)

        if dynamic_path and dynamic_path.exists():
            dynamic_path.unlink(missing_ok=True)

        db.close()
