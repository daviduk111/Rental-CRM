"""Normalize nullable inventory state flags from legacy SQLite databases."""
from alembic import op
import sqlalchemy as sa

revision = "0002_normalize_inventory_flags"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(sa.text("UPDATE tools SET is_available = 1 WHERE is_available IS NULL"))
    op.execute(sa.text("UPDATE orders SET is_closed = 0 WHERE is_closed IS NULL"))
    with op.batch_alter_table("tools") as batch:
        batch.alter_column("is_available", existing_type=sa.Boolean(), nullable=False)
    with op.batch_alter_table("orders") as batch:
        batch.alter_column("is_closed", existing_type=sa.Boolean(), nullable=False)


def downgrade():
    with op.batch_alter_table("orders") as batch:
        batch.alter_column("is_closed", existing_type=sa.Boolean(), nullable=True)
    with op.batch_alter_table("tools") as batch:
        batch.alter_column("is_available", existing_type=sa.Boolean(), nullable=True)
