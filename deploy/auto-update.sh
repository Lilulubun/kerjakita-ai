#!/usr/bin/env bash
# Auto-deploy VPS: tarik main, build, naikkan, migrate. Kalau build gagal, container lama tetap jalan.
set -euo pipefail
cd "$(dirname "$0")/.."
git fetch -q origin main
local=$(git rev-parse HEAD)
remote=$(git rev-parse origin/main)
if [ "$local" = "$remote" ]; then exit 0; fi
git reset -q --hard origin/main
docker compose build app
docker compose up -d
docker compose exec -T app python -m migrations.migrate
echo "$(date -Is) deployed $remote"
