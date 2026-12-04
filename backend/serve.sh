#!/bin/sh
set -eu
if [ "${PATHFORWARD_AUTO_MIGRATE:-0}" = "1" ]; then
  python -m alembic upgrade head
fi
exec python -m uvicorn main:app --host 0.0.0.0 --port "${PORT:-8000}" --no-access-log --no-proxy-headers
