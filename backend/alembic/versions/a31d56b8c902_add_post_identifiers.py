"""Add optional platform post identifiers."""
import sqlalchemy as sa
from alembic import op

revision = "a31d56b8c902"
down_revision = "9e5852fbb8d8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("classification_jobs", sa.Column("social_network", sa.String(), nullable=True))
    op.add_column("classification_jobs", sa.Column("post_id", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("classification_jobs", "post_id")
    op.drop_column("classification_jobs", "social_network")
