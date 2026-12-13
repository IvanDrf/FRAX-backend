"""Index filtered catalog pages and likes per factor."""

from alembic import op

revision = "841b3c2f726d"
down_revision = "950c17013489"


def upgrade() -> None:
    op.create_index("ix_factors_status_weight_id", "risk_factors", ["publication_status", "weight", "id"])
    op.create_index("ix_likes_factor_user", "likes", ["risk_factor_id", "user_id"])


def downgrade() -> None:
    op.drop_index("ix_likes_factor_user", table_name="likes")
    op.drop_index("ix_factors_status_weight_id", table_name="risk_factors")
