#!/usr/bin/env bash
# CineTrack deploy/update script. Run on the server from the repository root.
set -euo pipefail

cd "$(dirname "$0")/.."

if [ ! -f backend/.env ]; then
  echo "backend/.env is missing. Copy deploy/env.production.example to backend/.env and fill it in." >&2
  exit 1
fi

if grep -q "replace-with-a-random-64-char-secret\|your_token_here" backend/.env; then
  echo "backend/.env still contains placeholder values (SECRET_KEY / POISKKINO_API_KEY)." >&2
  exit 1
fi

echo "==> Pulling latest code"
git pull --ff-only

echo "==> Building images"
docker compose build

echo "==> Applying database migrations"
docker compose run --rm backend alembic upgrade head

echo "==> Starting services"
docker compose up -d --remove-orphans

echo "==> Status"
docker compose ps

echo "==> Waiting for the backend healthcheck"
for _ in $(seq 1 30); do
  if docker compose exec -T backend python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).status == 200 else 1)" 2>/dev/null; then
    echo "Backend is healthy."
    exit 0
  fi
  sleep 2
done

echo "Backend did not become healthy in time." >&2
docker compose logs --tail=50 backend >&2
exit 1
