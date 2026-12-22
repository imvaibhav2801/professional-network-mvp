"""Add object storage keys to media rows."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0002_media_object_keys"
down_revision = "0001_safe_baseline"
branch_labels = None
depends_on = None

def upgrade():
    inspector = inspect(op.get_bind())
    for table in ("profile_avatars", "post_media"):
        columns = {c["name"] for c in inspector.get_columns(table)}
        if "object_key" not in columns:
            op.add_column(table, sa.Column("object_key", sa.String(length=500), nullable=True))

def downgrade():
    # Keep object references during downgrade to avoid orphaning external objects.
    pass
