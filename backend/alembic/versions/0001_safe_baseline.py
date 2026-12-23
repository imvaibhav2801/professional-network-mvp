"""Adopt existing Crosslore schema and create missing tables safely.

For an existing database, this baseline creates only tables that are absent.
It does not drop or rewrite existing tables/data. Future schema changes should
be added as explicit Alembic revisions.
"""
from alembic import op
from app.db import Base
import app.models  # noqa: F401

revision = "0001_safe_baseline"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    Base.metadata.create_all(bind=op.get_bind(), checkfirst=True)

def downgrade():
    # Baseline downgrade intentionally does not drop application tables.
    pass
