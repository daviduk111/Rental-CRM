"""Prevent overlapping active rentals at the PostgreSQL database level."""
from alembic import op
from sqlalchemy import text

revision = "0003_postgres_booking_exclusion"
down_revision = "0002_normalize_inventory_flags"
branch_labels = None
depends_on = None


def upgrade():
    if op.get_bind().dialect.name != "postgresql":
        return
    op.execute(text("CREATE EXTENSION IF NOT EXISTS btree_gist"))
    op.execute(
        text(
            """
            ALTER TABLE orders
            ADD CONSTRAINT no_overlapping_active_rentals
            EXCLUDE USING gist (
                tool_id WITH =,
                tsrange(rental_start, rental_end, '[)') WITH &&
            ) WHERE (is_closed = false)
            """
        )
    )


def downgrade():
    if op.get_bind().dialect.name == "postgresql":
        op.execute(text("ALTER TABLE orders DROP CONSTRAINT IF EXISTS no_overlapping_active_rentals"))
