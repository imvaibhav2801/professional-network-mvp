"""Ensure profile discovery columns exist on adopted legacy databases."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0003_profile_discovery_columns"
down_revision = "0002_media_object_keys"
branch_labels = None
depends_on = None

def upgrade():
    columns = {c["name"] for c in inspect(op.get_bind()).get_columns("profiles")}
    if "latitude" not in columns:
        op.add_column("profiles", sa.Column("latitude", sa.Float(), nullable=True))
    if "longitude" not in columns:
        op.add_column("profiles", sa.Column("longitude", sa.Float(), nullable=True))
    if "nearby_discovery_enabled" not in columns:
        op.add_column("profiles", sa.Column("nearby_discovery_enabled", sa.Boolean(), nullable=False, server_default=sa.false()))

def downgrade():
    # Preserve profile discovery data on downgrade; no destructive reversal.
    pass
