"""add video processing progress

Revision ID: a81f2c9d7e30
Revises: de320b493699
"""

from alembic import op
import sqlalchemy as sa

revision = "a81f2c9d7e30"
down_revision = "de320b493699"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "videos",
        sa.Column(
            "progress",
            sa.Integer(),
            nullable=False,
            server_default="0"
        )
    )

    op.add_column(
        "videos",
        sa.Column(
            "processing_stage",
            sa.String(100),
            nullable=True
        )
    )

    op.add_column(
        "videos",
        sa.Column(
            "error_message",
            sa.Text(),
            nullable=True
        )
    )

    op.add_column(
        "videos",
        sa.Column(
            "total_clips",
            sa.Integer(),
            nullable=False,
            server_default="0"
        )
    )

    op.add_column(
        "videos",
        sa.Column(
            "completed_clips",
            sa.Integer(),
            nullable=False,
            server_default="0"
        )
    )


def downgrade():
    op.drop_column("videos", "completed_clips")
    op.drop_column("videos", "total_clips")
    op.drop_column("videos", "error_message")
    op.drop_column("videos", "processing_stage")
    op.drop_column("videos", "progress")
