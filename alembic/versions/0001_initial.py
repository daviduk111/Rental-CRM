"""Create RentalCRM schema and users table.

Revision ID: 0001_initial
Revises:
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def _has_table(name):
    return inspect(op.get_bind()).has_table(name)


def upgrade():
    if not _has_table("tools"):
        op.create_table(
            "tools",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("brand", sa.String(), nullable=True),
            sa.Column("name", sa.String(), nullable=True),
            sa.Column("price_per_day", sa.Float(), nullable=True),
            sa.Column("description", sa.String(), nullable=True),
            sa.Column("specs", sa.Text(), nullable=True),
            sa.Column("image_url", sa.String(), nullable=True),
            sa.Column("is_available", sa.Boolean(), nullable=False, server_default=sa.true()),
        )
        op.create_index("ix_tools_id", "tools", ["id"])
    if not _has_table("clients"):
        op.create_table(
            "clients",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("full_name", sa.String(), nullable=False),
            sa.Column("phone", sa.String(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        )
        op.create_index("ix_clients_id", "clients", ["id"])
        op.create_index("ix_clients_phone", "clients", ["phone"], unique=True)
    if not _has_table("orders"):
        op.create_table(
            "orders",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("client_id", sa.Integer(), sa.ForeignKey("clients.id")),
            sa.Column("tool_id", sa.Integer(), sa.ForeignKey("tools.id")),
            sa.Column("days", sa.Integer(), nullable=True),
            sa.Column("rental_start", sa.DateTime(), server_default=sa.func.now()),
            sa.Column("rental_end", sa.DateTime(), nullable=False),
            sa.Column("total_cost", sa.Float(), nullable=True),
            sa.Column("is_closed", sa.Boolean(), nullable=False, server_default=sa.false()),
        )
        op.create_index("ix_orders_id", "orders", ["id"])
    if not _has_table("reviews"):
        op.create_table(
            "reviews",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_name", sa.String(), nullable=False),
            sa.Column("comment", sa.String(), nullable=False),
            sa.Column("rating", sa.Integer(), server_default="5"),
            sa.Column("tool_id", sa.Integer(), sa.ForeignKey("tools.id"), nullable=True),
        )
        op.create_index("ix_reviews_id", "reviews", ["id"])
    if not _has_table("users"):
        op.create_table(
            "users",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("username", sa.String(length=100), nullable=False),
            sa.Column("password_hash", sa.String(length=255), nullable=False),
            sa.Column("role", sa.String(length=20), nullable=False, server_default="staff"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        )
        op.create_index("ix_users_id", "users", ["id"])
        op.create_index("ix_users_username", "users", ["username"], unique=True)
        op.create_index("ix_users_role", "users", ["role"])


def downgrade():
    if _has_table("users"):
        op.drop_index("ix_users_username", table_name="users")
        op.drop_index("ix_users_role", table_name="users")
        op.drop_index("ix_users_id", table_name="users")
        op.drop_table("users")
    if _has_table("reviews"):
        op.drop_index("ix_reviews_id", table_name="reviews")
        op.drop_table("reviews")
    if _has_table("orders"):
        op.drop_index("ix_orders_id", table_name="orders")
        op.drop_table("orders")
    if _has_table("clients"):
        op.drop_index("ix_clients_phone", table_name="clients")
        op.drop_index("ix_clients_id", table_name="clients")
        op.drop_table("clients")
    if _has_table("tools"):
        op.drop_index("ix_tools_id", table_name="tools")
        op.drop_table("tools")
