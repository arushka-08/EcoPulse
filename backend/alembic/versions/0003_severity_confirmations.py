"""reports.severity + report_confirmations (crowd verification)

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-10
"""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Ескі жазбалар "2 - орташа" деп есептеледі (server_default)
    op.add_column("reports", sa.Column("severity", sa.Integer(),
                                       server_default="2", nullable=False))
    op.create_check_constraint(op.f("ck_reports_severity_range"), "reports",
                               "severity BETWEEN 1 AND 5")

    op.create_table(
        "report_confirmations",
        sa.Column("report_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["report_id"], ["reports.id"], ondelete="CASCADE",
                                name=op.f("fk_report_confirmations_report_id_reports")),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE",
                                name=op.f("fk_report_confirmations_user_id_users")),
        sa.PrimaryKeyConstraint("report_id", "user_id",
                                name=op.f("pk_report_confirmations")),
    )
    op.create_index(op.f("ix_report_confirmations_user_id"),
                    "report_confirmations", ["user_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_report_confirmations_user_id"),
                  table_name="report_confirmations")
    op.drop_table("report_confirmations")
    op.drop_constraint(op.f("ck_reports_severity_range"), "reports", type_="check")
    op.drop_column("reports", "severity")
