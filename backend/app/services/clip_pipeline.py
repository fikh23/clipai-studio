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
from app.services.content_generator import generate_social_content


PROJECT_ROOT = Path(__file__).resolve().parents[3]
EXPORT_DIR = PROJECT_ROOT / "storage" / "exports"


def update_progress(
    db,
    video_id: int,
    progress: int,
    stage: str,
    status: str = "processing",
    error_message: str | None = None,
    total_clips: int | None = None,
    completed_clips: int | None = None
):
    video = db.get(Video, video_id)

    if video is None:
        return

    video.progress = max(0, min(100, progress))
    video.processing_stage = stage
    video.status = status
    video.error_message = error_message

    if total_clips is not None:
        video.total_clips = total_clips

    if completed_clips is not None:
        video.completed_clips = completed_clips

    db.commit()


def process_video_pipeline(video_id: int) -> None:
    db = SessionLocal()
    audio_path = None
    successful_count = 0
    total_clips = 0

    try:
        video = db.get(Video, video_id)

        if video is None:
            raise ValueError("Video tidak ditemukan.")

        project = db.get(Project, video.project_id)

        if project is None:
            raise ValueError("Proyek video tidak ditemukan.")

        video.status = "processing"
        video.progress = 0
        video.processing_stage = "Menyiapkan video"
        video.error_message = None
        video.total_clips = 0
        video.completed_clips = 0

        project.status = "processing"
        db.commit()

        source_path = (PROJECT_ROOT / video.storage_path).resolve()

        if not source_path.is_file():
            raise FileNotFoundError(
                "File video sumber tidak ditemukan."
            )

        update_progress(
            db, video_id, 5, "Memeriksa video"
        )

        metadata = get_video_metadata(str(source_path))

        if not metadata.get("has_audio"):
            raise ValueError(
                "Video tidak memiliki audio untuk ditranskripsi."
            )

        update_progress(
            db, video_id, 10, "Mengekstrak audio"
        )

        audio_result = extract_audio(str(source_path))
        audio_path = Path(audio_result["audio_path"])

        update_progress(
            db, video_id, 20, "Mentranskripsi audio"
        )

        transcription = transcribe_audio(str(audio_path))

        segments = transcription.get("segments", [])
        words = transcription.get("words", [])

        if not segments:
            raise ValueError(
                "Transkripsi tidak menghasilkan segmen."
            )

        update_progress(
            db, video_id, 40, "Menganalisis highlight"
        )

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

        highlights = highlights[:5]
        total_clips = len(highlights)

        EXPORT_DIR.mkdir(parents=True, exist_ok=True)

        update_progress(
            db,
            video_id,
            50,
            "Menyiapkan rendering klip",
            total_clips=total_clips,
            completed_clips=0
        )

        print(
            f"Ditemukan {total_clips} kandidat highlight "
            f"untuk Video ID {video_id}."
        )

        for index, highlight in enumerate(highlights, start=1):
            dynamic_path = None
            final_path = None
            saved = False
            job_id = uuid4().hex

            clip_stage = (
                f"Merender klip {index} dari {total_clips}"
            )

            current_progress = 50 + int(
                ((index - 1) / total_clips) * 45
            )

            update_progress(
                db,
                video_id,
                current_progress,
                clip_stage,
                total_clips=total_clips,
                completed_clips=successful_count
            )

            try:
                start_time = float(highlight["start_time"])
                end_time = float(highlight["end_time"])

                dynamic_result = render_dynamic_clip(
                    video_path=str(source_path),
                    start_time=start_time,
                    end_time=end_time,
                    output_name=f"{job_id}_dynamic"
                )

                dynamic_path = (
                    PROJECT_ROOT / dynamic_result["storage_path"]
                ).resolve()

                if not dynamic_path.is_file():
                    raise FileNotFoundError(
                        "Hasil rendering kamera dinamis tidak ditemukan."
                    )

                local_words = []

                for word in words:
                    word_start = float(word["start"])
                    word_end = float(word["end"])
                    word_text = str(
                        word.get("text", "")
                    ).strip()

                    if not word_text:
                        continue

                    if (
                        word_end <= start_time
                        or word_start >= end_time
                    ):
                        continue

                    local_start = (
                        max(word_start, start_time) - start_time
                    )

                    local_end = (
                        min(word_end, end_time) - start_time
                    )

                    if local_end > local_start:
                        local_words.append({
                            "start": local_start,
                            "end": local_end,
                            "text": word_text
                        })

                if not local_words:
                    raise ValueError(
                        "Timestamp kata tidak tersedia "
                        "untuk subtitle karaoke."
                    )

                local_segments = []

                for segment in segments:
                    segment_start = float(segment["start"])
                    segment_end = float(segment["end"])

                    if (
                        segment_end <= start_time
                        or segment_start >= end_time
                    ):
                        continue

                    local_start = (
                        max(segment_start, start_time) - start_time
                    )

                    local_end = (
                        min(segment_end, end_time) - start_time
                    )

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

                render_karaoke(
                    video_path=str(dynamic_path),
                    words=local_words,
                    segments=local_segments,
                    output_path=str(final_path)
                )

                output_path = final_path.resolve()

                if not output_path.is_file():
                    raise FileNotFoundError(
                        "File hasil subtitle karaoke tidak ditemukan."
                    )

                final_relative_path = str(
                    output_path.relative_to(PROJECT_ROOT)
                )

                transcript_text = " ".join(
                    word["text"] for word in local_words
                ).strip()

                social_content = generate_social_content(
                    clip_title=highlight["title"],
                    transcript_text=transcript_text
                )

                clip = Clip(
                    video_id=video.id,
                    title=highlight["title"],
                    start_time=start_time,
                    end_time=end_time,
                    score=float(highlight["score"]),
                    storage_path=final_relative_path,
                    status="completed",
                    transcript_text=transcript_text,
                    **social_content
                )

                db.add(clip)
                db.commit()

                saved = True
                successful_count += 1

                print(
                    f"Klip {index} berhasil: Clip ID {clip.id} "
                    f"({start_time:.2f}s - {end_time:.2f}s)"
                )

            except Exception as clip_error:
                db.rollback()

                print(
                    f"Klip {index} gagal untuk Video ID {video_id}: "
                    f"{clip_error}"
                )

            finally:
                if dynamic_path and dynamic_path.exists():
                    dynamic_path.unlink(missing_ok=True)

                if not saved and final_path and final_path.exists():
                    final_path.unlink(missing_ok=True)

            clip_progress = 50 + int(
                (index / total_clips) * 45
            )

            update_progress(
                db,
                video_id,
                clip_progress,
                f"Selesai {index} dari {total_clips} klip",
                total_clips=total_clips,
                completed_clips=successful_count
            )

        video = db.get(Video, video_id)
        project = db.get(Project, video.project_id)

        if successful_count > 0:
            video.status = "completed"
            video.progress = 100
            video.processing_stage = "Pemrosesan selesai"
            video.error_message = None
            project.status = "completed"
        else:
            video.status = "failed"
            video.processing_stage = "Pemrosesan gagal"
            video.error_message = (
                "Tidak ada klip yang berhasil dibuat."
            )
            project.status = "failed"

        video.total_clips = total_clips
        video.completed_clips = successful_count

        db.commit()

        print(
            f"Pipeline selesai untuk Video ID {video_id}. "
            f"Berhasil: {successful_count}/{total_clips} klip."
        )

    except Exception as error:
        db.rollback()

        video = db.get(Video, video_id)

        if video is not None:
            video.status = "failed"
            video.processing_stage = "Pemrosesan gagal"
            video.error_message = str(error)

            project = db.get(Project, video.project_id)

            if project is not None:
                project.status = "failed"

            db.commit()

        print(
            f"Pipeline gagal untuk video {video_id}: {error}"
        )

    finally:
        if audio_path and audio_path.exists():
            audio_path.unlink(missing_ok=True)

        db.close()
