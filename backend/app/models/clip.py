from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Clip(Base):
    __tablename__ = "clips"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    video_id: Mapped[int] = mapped_column(
        ForeignKey("videos.id", ondelete="CASCADE")
    )

    title: Mapped[str] = mapped_column(String(200))
    start_time: Mapped[float] = mapped_column(Float)
    end_time: Mapped[float] = mapped_column(Float)

    score: Mapped[float | None] = mapped_column(Float, nullable=True)

    storage_path: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )

    status: Mapped[str] = mapped_column(String(30), default="pending")

    # Konten siap upload
    transcript_text: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    social_title: Mapped[str | None] = mapped_column(
        String(200), nullable=True
    )

    social_description: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    social_hashtags: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    social_generated_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    video: Mapped["Video"] = relationship(back_populates="clips")
