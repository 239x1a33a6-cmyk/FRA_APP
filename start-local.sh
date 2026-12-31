#!/bin/bash
# Starts the whole app on this computer. Press Ctrl+C to stop it.
# First time only: see the setup steps in each folder's .env.example.
cd "$(dirname "$0")" || exit 1

if ! docker info > /dev/null 2>&1; then
    echo "Please open Docker Desktop first, then run this again."
    exit 1
fi

trap 'kill 0' EXIT # stop all three servers together

(cd backend && docker compose up -d --quiet-pull) || exit 1
(cd ai-service && docker compose up -d --quiet-pull) || exit 1

(cd ai-service && exec .venv/bin/uvicorn app.main:app --port 8000) &
(cd backend && exec node server.js) &
(cd frontend && exec npx vite --port 3000 --strictPort) &

echo "Open http://localhost:3000 (press Ctrl+C here to stop)"
wait
