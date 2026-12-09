
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.auth import get_current_user
from app.db.session import get_db

from app.models.project import Project
from app.models.video import Video
from app.models.clip import Clip
from app.models.user import User


router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    total_projects = db.scalar(
        select(func.count(Project.id)).where(
            Project.user_id == current_user.id
        )
    ) or 0

    total_videos = db.scalar(
        select(func.count(Video.id))
        .join(Project, Video.project_id == Project.id)
        .where(Project.user_id == current_user.id)
    ) or 0

    total_clips = db.scalar(
        select(func.count(Clip.id))
        .join(Video, Clip.video_id == Video.id)
        .join(Project, Video.project_id == Project.id)
        .where(Project.user_id == current_user.id)
    ) or 0

    recent_projects = db.scalars(
        select(Project)
        .where(Project.user_id == current_user.id)
        .order_by(Project.created_at.desc())
        .limit(5)
    ).all()

    recent_videos = db.scalars(
        select(Video)
        .join(Project, Video.project_id == Project.id)
        .where(Project.user_id == current_user.id)
        .order_by(Video.created_at.desc())
        .limit(10)
    ).all()

    video_ids = [video.id for video in recent_videos]

    clip_counts = {}

    if video_ids:
        clip_results = db.execute(
            select(
                Clip.video_id,
                func.count(Clip.id)
            )
            .where(Clip.video_id.in_(video_ids))
            .group_by(Clip.video_id)
        ).all()

        clip_counts = {
            video_id: count
            for video_id, count in clip_results
        }

    video_data = []

    for video in recent_videos:
        is_completed = video.status == "completed"
        actual_clips = clip_counts.get(video.id, 0)

        video_data.append({
            "id": video.id,
            "project_id": video.project_id,
            "filename": video.original_filename,
            "status": video.status,
            "progress": (
                100 if is_completed else video.progress
            ),
            "processing_stage": (
                "Pemrosesan selesai"
                if is_completed
                else video.processing_stage
            ),
            "total_clips": (
                video.total_clips or actual_clips
                if is_completed
                else video.total_clips
            ),
            "completed_clips": (
                video.completed_clips or actual_clips
                if is_completed
                else video.completed_clips
            ),
            "error_message": video.error_message,
            "created_at": (
                video.created_at.isoformat()
                if video.created_at else None
            )
        })

    return {
        "total_projects": total_projects,
        "total_videos": total_videos,
        "total_clips": total_clips,

        "recent_projects": [
            {
                "id": project.id,
                "name": project.name,
                "description": project.description,
                "status": project.status,
                "created_at": (
                    project.created_at.isoformat()
                    if project.created_at else None
                )
            }
            for project in recent_projects
        ],

        "recent_videos": video_data
    }

