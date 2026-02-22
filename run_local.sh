#!/usr/bin/env bash
set -euo pipefail

# Helper to run the app locally with a generated SECRET_KEY if none provided.
if [ -z "${SECRET_KEY:-}" ]; then
  export SECRET_KEY=$(openssl rand -hex 32)
  echo "Generated SECRET_KEY"
fi

docker compose up --build -d

echo "App starting; run 'docker exec -it dotnet-codespaces-web-1 pytest -q' to run tests inside container." 