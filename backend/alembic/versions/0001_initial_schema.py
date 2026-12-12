"""initial schema: volunteers, reports, events, registrations

Revision ID: 0001
Revises:
Create Date: 2026-11-13
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "volunteers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("country", sa.String(length=80), nullable=False),
        sa.Column("city", sa.String(length=80), nullable=False),
        sa.Column("skills", sa.String(length=300), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_volunteers")),
        sa.UniqueConstraint("email", name=op.f("uq_volunteers_email")),
    )

    op.create_table(
        "events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("city", sa.String(length=80), nullable=False),
        sa.Column("country", sa.String(length=80), nullable=False),
        sa.Column("event_date", sa.Date(), nullable=False),
        sa.Column("lat", sa.Float(), nullable=True),
        sa.Column("lng", sa.Float(), nullable=True),
        sa.Column("capacity", sa.Integer(), nullable=False),
        sa.CheckConstraint("capacity >= 1", name=op.f("ck_events_capacity_positive")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_events")),
    )

    op.create_table(
        "reports",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=30), nullable=False),
        sa.Column("city", sa.String(length=80), nullable=False),
        sa.Column("country", sa.String(length=80), nullable=False),
        sa.Column("lat", sa.Float(), nullable=True),
        sa.Column("lng", sa.Float(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("assigned_volunteer_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('Open', 'In Progress', 'Resolved')",
                           name=op.f("ck_reports_status_valid")),
        sa.CheckConstraint(
            "category IN ('Waste', 'Air', 'Water', 'Green space', 'Other')",
            name=op.f("ck_reports_category_valid")),
        sa.CheckConstraint("lat IS NULL OR (lat BETWEEN -90 AND 90)",
                           name=op.f("ck_reports_lat_range")),
        sa.CheckConstraint("lng IS NULL OR (lng BETWEEN -180 AND 180)",
                           name=op.f("ck_reports_lng_range")),
        sa.CheckConstraint(
            "(lat IS NULL AND lng IS NULL) OR (lat IS NOT NULL AND lng IS NOT NULL)",
            name=op.f("ck_reports_coords_together")),
        sa.ForeignKeyConstraint(
            ["assigned_volunteer_id"], ["volunteers.id"],
            name=op.f("fk_reports_assigned_volunteer_id_volunteers"),
            ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_reports")),
    )
    op.create_index(op.f("ix_reports_status"), "reports", ["status"])
    op.create_index(op.f("ix_reports_assigned_volunteer_id"), "reports",
                    ["assigned_volunteer_id"])

    op.create_table(
        "registrations",
        sa.Column("event_id", sa.Integer(), nullable=False),
        sa.Column("volunteer_id", sa.Integer(), nullable=False),
        sa.Column("registered_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["event_id"], ["events.id"],
            name=op.f("fk_registrations_event_id_events"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["volunteer_id"], ["volunteers.id"],
            name=op.f("fk_registrations_volunteer_id_volunteers"),
            ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("event_id", "volunteer_id",
                                name=op.f("pk_registrations")),
    )
    op.create_index(op.f("ix_registrations_volunteer_id"), "registrations",
                    ["volunteer_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_registrations_volunteer_id"), table_name="registrations")
    op.drop_table("registrations")
    op.drop_index(op.f("ix_reports_assigned_volunteer_id"), table_name="reports")
    op.drop_index(op.f("ix_reports_status"), table_name="reports")
    op.drop_table("reports")
    op.drop_table("events")
    op.drop_table("volunteers")
