"""auth: users table, reports.owner_id, volunteers.user_id

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-26
"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("username", sa.String(length=30), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=10), server_default="user",
                  nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(),
                  nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("role IN ('user', 'admin')",
                           name=op.f("ck_users_role_valid")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
        sa.UniqueConstraint("username", name=op.f("uq_users_username")),
    )

    # reports.owner_id -> users.id
    op.add_column("reports", sa.Column("owner_id", sa.Integer(), nullable=True))
    op.create_index(op.f("ix_reports_owner_id"), "reports", ["owner_id"])
    op.create_foreign_key(op.f("fk_reports_owner_id_users"), "reports", "users",
                          ["owner_id"], ["id"], ondelete="SET NULL")

    # volunteers.user_id -> users.id (UNIQUE: бір аккаунтқа бір профиль)
    op.add_column("volunteers", sa.Column("user_id", sa.Integer(), nullable=True))
    op.create_unique_constraint(op.f("uq_volunteers_user_id"), "volunteers",
                                ["user_id"])
    op.create_foreign_key(op.f("fk_volunteers_user_id_users"), "volunteers",
                          "users", ["user_id"], ["id"], ondelete="SET NULL")


def downgrade() -> None:
    op.drop_constraint(op.f("fk_volunteers_user_id_users"), "volunteers",
                       type_="foreignkey")
    op.drop_constraint(op.f("uq_volunteers_user_id"), "volunteers", type_="unique")
    op.drop_column("volunteers", "user_id")

    op.drop_constraint(op.f("fk_reports_owner_id_users"), "reports",
                       type_="foreignkey")
    op.drop_index(op.f("ix_reports_owner_id"), table_name="reports")
    op.drop_column("reports", "owner_id")

    op.drop_table("users")
