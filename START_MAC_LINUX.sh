#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install --upgrade pip
backend/.venv/bin/python -m pip install -r backend/requirements.txt
(cd frontend && npm install)
( cd backend && .venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 ) &
BACKEND_PID=$!
( cd frontend && npm run dev -- --host 127.0.0.1 ) &
FRONTEND_PID=$!
trap 'kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true' EXIT
wait
