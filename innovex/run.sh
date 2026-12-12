#!/usr/bin/env bash
# One-command local start: builds the frontend and serves everything on http://localhost:8000
set -e
cd "$(dirname "$0")"
[ -f .env ] && set -a && . ./.env && set +a
export INNOVEX_ENV=${INNOVEX_ENV:-development}
if [ ! -f backend/static/index.html ]; then (cd frontend && npm install && npm run build); fi
cd backend
python3 -m pip install -q -r requirements.txt
exec python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000
