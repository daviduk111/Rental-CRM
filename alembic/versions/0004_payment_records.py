"""Add immutable payment records linked to orders."""
from alembic import op
import sqlalchemy as sa

revision = "0004_payment_records"
down_revision = "0003_postgres_booking_exclusion"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("payments"):
        return
    op.create_table(
        "payments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("order_id", sa.Integer(), sa.ForeignKey("orders.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="paid"),
        sa.Column("method", sa.String(length=30), nullable=False, server_default="cash"),
        sa.Column("reference", sa.String(length=120), nullable=True),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_payments_id", "payments", ["id"])
    op.create_index("ix_payments_order_id", "payments", ["order_id"])
    op.create_index("ix_payments_status", "payments", ["status"])


def downgrade():
    bind = op.get_bind()
    if sa.inspect(bind).has_table("payments"):
        op.drop_index("ix_payments_status", table_name="payments")
        op.drop_index("ix_payments_order_id", table_name="payments")
        op.drop_index("ix_payments_id", table_name="payments")
        op.drop_table("payments")
