"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-08-04

"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
  op.create_table(
    "interviews",
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("title", sa.String(length=200), nullable=False),
    sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
  )

  op.create_table(
    "transcript_items",
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column(
      "interview_id",
      sa.String(length=36),
      sa.ForeignKey("interviews.id", ondelete="CASCADE"),
      nullable=False,
    ),
    sa.Column("speaker", sa.String(length=100), nullable=False),
    sa.Column("text", sa.Text(), nullable=False),
    sa.Column("is_question", sa.Boolean(), nullable=False, server_default=sa.false()),
    sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
  )
  op.create_index("ix_transcript_items_interview_id", "transcript_items", ["interview_id"])

  op.create_table(
    "generated_answers",
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column(
      "transcript_item_id",
      sa.String(length=36),
      sa.ForeignKey("transcript_items.id", ondelete="CASCADE"),
      nullable=False,
    ),
    sa.Column(
      "interview_id",
      sa.String(length=36),
      sa.ForeignKey("interviews.id", ondelete="CASCADE"),
      nullable=False,
    ),
    sa.Column("answer_text", sa.Text(), nullable=False),
    sa.Column("model", sa.String(length=200), nullable=True),
    sa.Column("mlflow_run_id", sa.String(length=100), nullable=True),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
  )

  op.create_table(
    "resumes",
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("filename", sa.String(length=255), nullable=False),
    sa.Column("content_type", sa.String(length=100), nullable=False),
    sa.Column("raw_text", sa.Text(), nullable=False),
    sa.Column("structured_json", sa.Text(), nullable=True),
    sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.false()),
    sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=False),
  )


def downgrade() -> None:
  op.drop_table("resumes")
  op.drop_table("generated_answers")
  op.drop_index("ix_transcript_items_interview_id", table_name="transcript_items")
  op.drop_table("transcript_items")
  op.drop_table("interviews")
