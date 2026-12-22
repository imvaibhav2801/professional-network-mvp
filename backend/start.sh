#!/usr/bin/env bash
set -euo pipefail
# Run this as the Render web service start command from the backend root.
alembic upgrade head
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-10000}"
