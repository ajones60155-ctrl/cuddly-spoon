#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [[ ! -f .env ]]; then
  echo "Missing .env. Create it first."
  exit 1
fi

provider="$(grep -E '^BTC_BROADCAST_PROVIDER=' .env | head -n1 | cut -d'=' -f2- | tr '[:upper:]' '[:lower:]')"
provider="${provider:-none}"

if [[ "$provider" == "binance" ]]; then
  required_vars=(
    BINANCE_API_KEY
    BINANCE_API_SECRET
  )
else
  required_vars=(
    CRYPTO_SEND_API_URL
    CRYPTO_SEND_API_KEY
    CRYPTO_SEND_FROM_WALLET
  )
fi

for var_name in "${required_vars[@]}"; do
  if ! grep -Eq "^${var_name}=" .env; then
    echo "Missing ${var_name} in .env"
    exit 1
  fi
  value="$(grep -E "^${var_name}=" .env | head -n1 | cut -d'=' -f2-)"
  if [[ -z "${value// }" ]]; then
    echo "${var_name} is empty in .env"
    exit 1
  fi
done

api_url="$(grep -E '^CRYPTO_SEND_API_URL=' .env | head -n1 | cut -d'=' -f2-)"
api_key="$(grep -E '^CRYPTO_SEND_API_KEY=' .env | head -n1 | cut -d'=' -f2-)"

if [[ "$provider" != "binance" ]]; then
  if [[ "$api_url" == *"dashboard/settings"* ]] || [[ "$api_url" == *"/dashboard"* ]] || [[ "$api_url" == *"invite?code="* ]]; then
    echo "CRYPTO_SEND_API_URL appears to be a website/invite link, not a payout API endpoint."
    echo "Use a machine API URL (for example: https://api.your-provider.com/v1/payouts/send)."
    exit 1
  fi
fi

# Reject common Bitcoin WIF private key formats to avoid dangerous misconfiguration
if [[ "$provider" != "binance" ]]; then
  if [[ "$api_key" =~ ^[5KL][1-9A-HJ-NP-Za-km-z]{50,51}$ ]]; then
    echo "CRYPTO_SEND_API_KEY looks like a raw Bitcoin private key (WIF)."
    echo "Do NOT use private keys here. Use your provider's API token/key instead."
    exit 1
  fi
fi

echo "Starting app with live wallet settings..."
docker compose up -d --build

echo "Checking health..."
curl -sS -m 8 http://localhost:3000/health || true

echo "Done. Open: http://localhost:3000/auth"
