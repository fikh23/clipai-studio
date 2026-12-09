from pathlib import Path
import subprocess

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.auth import get_current_user
from app.db.session import get_db
from app.models.clip import Clip
from app.models.project import Project
from app.models.user import User
from app.models.video import Video
from app.services.content_generator import generate_social_content


router = APIRouter(prefix="/clips", tags=["Clips"])


class ClipContentUpdate(BaseModel):
    social_title: str = Field(min_length=1, max_length=200)
    social_description: str = Field(min_length=1)
    social_hashtags: str = Field(min_length=1)


PROJECT_ROOT = Path(__file__).resolve().parents[4]
EXPORT_DIR = (PROJECT_ROOT / "storage" / "exports").resolve()
THUMBNAIL_DIR = (PROJECT_ROOT / "storage" / "thumbnails").resolve()


def get_user_clip(db: Session, clip_id: int, user_id: int):
    return db.scalar(
        select(Clip)
        .join(Video, Clip.video_id == Video.id)
        .join(Project, Video.project_id == Project.id)
        .where(
            Clip.id == clip_id,
            Project.user_id == user_id
        )
    )


def get_clip_file(clip: Clip) -> Path:
    if not clip.storage_path:
        raise HTTPException(
            status_code=404,
            detail="File hasil klip tidak ditemukan."
        )

    file_path = (PROJECT_ROOT / clip.storage_path).resolve()

    if not file_path.is_relative_to(EXPORT_DIR):
        raise HTTPException(
            status_code=403,
            detail="Lokasi file klip tidak valid."
        )

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="File hasil klip tidak tersedia."
        )

    return file_path


def serialize_social_content(clip: Clip):
    return {
        "transcript_text": clip.transcript_text,
        "social_title": clip.social_title,
        "social_description": clip.social_description,
        "social_hashtags": clip.social_hashtags,
        "social_generated_at": (
            clip.social_generated_at.isoformat()
            if clip.social_generated_at else None
        ),
        "has_content": bool(
            clip.social_title
            and clip.social_description
            and clip.social_hashtags
        )
    }


@router.get("/")
def get_my_clips(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    clips = db.scalars(
        select(Clip)
        .join(Video, Clip.video_id == Video.id)
        .join(Project, Video.project_id == Project.id)
        .where(Project.user_id == current_user.id)
        .order_by(Clip.created_at.desc())
    ).all()

    results = []

    for clip in clips:
        results.append({
            "id": clip.id,
            "video_id": clip.video_id,
            "title": clip.title,
            "start_time": clip.start_time,
            "end_time": clip.end_time,
            "duration_seconds": round(
                clip.end_time - clip.start_time, 2
            ),
            "score": clip.score,
            "status": clip.status,
            "created_at": (
                clip.created_at.isoformat()
                if clip.created_at else None
            ),
            "video_filename": clip.video.original_filename,
            "has_file": bool(clip.storage_path),
            **serialize_social_content(clip)
        })

    return {
        "total": len(results),
        "clips": results
    }


@router.post("/{clip_id}/generate-content")
def regenerate_clip_content(
    clip_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    clip = get_user_clip(db, clip_id, current_user.id)

    if clip is None:
        raise HTTPException(
            status_code=404,
            detail="Klip tidak ditemukan."
        )

    if not clip.transcript_text:
        raise HTTPException(
            status_code=400,
            detail=(
                "Transkrip klip belum tersedia. "
                "Konten otomatis tersedia untuk klip yang diproses "
                "setelah fitur ini diaktifkan."
            )
        )

    try:
        content = generate_social_content(
            clip_title=clip.title,
            transcript_text=clip.transcript_text
        )

        clip.social_title = content["social_title"]
        clip.social_description = content["social_description"]
        clip.social_hashtags = content["social_hashtags"]
        clip.social_generated_at = content["social_generated_at"]

        db.commit()
        db.refresh(clip)

    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception:
        db.rollback()
        raise

    return {
        "message": "Konten siap unggah berhasil dibuat.",
        **serialize_social_content(clip)
    }


@router.patch("/{clip_id}/content")
def update_clip_content(
    clip_id: int,
    payload: ClipContentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    clip = get_user_clip(db, clip_id, current_user.id)

    if clip is None:
        raise HTTPException(status_code=404, detail="Klip tidak ditemukan.")

    title = payload.social_title.strip()
    description = payload.social_description.strip()
    hashtags = payload.social_hashtags.strip()

    if not title or not description or not hashtags:
        raise HTTPException(
            status_code=422,
            detail="Judul, deskripsi, dan hashtag tidak boleh kosong."
        )

    clip.social_title = title
    clip.social_description = description
    clip.social_hashtags = hashtags

    db.commit()
    db.refresh(clip)

    return {
        "message": "Konten klip berhasil diperbarui.",
        **serialize_social_content(clip)
    }


@router.get("/{clip_id}/thumbnail")
def get_clip_thumbnail(
    clip_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    clip = get_user_clip(db, clip_id, current_user.id)

    if clip is None:
        raise HTTPException(
            status_code=404,
            detail="Klip tidak ditemukan."
        )

    file_path = get_clip_file(clip)

    THUMBNAIL_DIR.mkdir(parents=True, exist_ok=True)
    thumbnail_path = THUMBNAIL_DIR / f"clip-{clip.id}.jpg"

    if not thumbnail_path.is_file():
        try:
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-ss", "1",
                    "-i", str(file_path),
                    "-frames:v", "1",
                    "-q:v", "2",
                    str(thumbnail_path)
                ],
                check=True,
                capture_output=True,
                timeout=30
            )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            if thumbnail_path.exists():
                thumbnail_path.unlink()

            raise HTTPException(
                status_code=500,
                detail="Gagal membuat thumbnail video."
            )

    return FileResponse(
        path=thumbnail_path,
        media_type="image/jpeg",
        headers={"Cache-Control": "private, max-age=3600"}
    )


@router.get("/{clip_id}/preview")
def preview_clip(
    clip_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    clip = get_user_clip(db, clip_id, current_user.id)

    if clip is None:
        raise HTTPException(
            status_code=404,
            detail="Klip tidak ditemukan."
        )

    file_path = get_clip_file(clip)

    return FileResponse(
        path=file_path,
        media_type="video/mp4",
        headers={
            "Content-Disposition": f'inline; filename="{file_path.name}"'
        }
    )


@router.get("/{clip_id}/download")
def download_clip(
    clip_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    clip = get_user_clip(db, clip_id, current_user.id)

    if clip is None:
        raise HTTPException(
            status_code=404,
            detail="Klip tidak ditemukan."
        )

    file_path = get_clip_file(clip)

    return FileResponse(
        path=file_path,
        media_type="video/mp4",
        filename=f"clip-{clip.id}.mp4"
    )


@router.delete("/{clip_id}")
def delete_clip(
    clip_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    clip = get_user_clip(db, clip_id, current_user.id)

    if clip is None:
        raise HTTPException(
            status_code=404,
            detail="Klip tidak ditemukan."
        )

    file_path = None

    if clip.storage_path:
        candidate = (PROJECT_ROOT / clip.storage_path).resolve()

        if not candidate.is_relative_to(EXPORT_DIR):
            raise HTTPException(
                status_code=403,
                detail="Lokasi file klip tidak valid."
            )

        file_path = candidate

    if file_path and file_path.is_file():
        file_path.unlink()

    db.delete(clip)
    db.commit()

    return {
        "message": "Klip berhasil dihapus.",
        "clip_id": clip_id
    }
