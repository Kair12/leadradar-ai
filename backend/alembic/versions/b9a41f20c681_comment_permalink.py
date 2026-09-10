"""Store the original comment or message permalink."""

from alembic import op
import sqlalchemy as sa

revision = "b9a41f20c681"
down_revision = "878baded1863"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("comments", sa.Column("url", sa.Text(), nullable=False, server_default=""))


def downgrade():
    op.drop_column("comments", "url")
