#!/usr/bin/env bash
set -euo pipefail

PHONE="${1:-09051770091}"
echo "=== SEND OTP TEST to ${PHONE} ==="
RESP=$(curl -sS -X POST https://rubberbazar.com/api/auth/send-otp \
  -H 'Content-Type: application/json' \
  -d "{\"phone\":\"${PHONE}\"}")
echo "$RESP"
echo
sleep 2
echo '=== RECENT API LOGS ==='
pm2 logs lastik-api --lines 50 --nostream 2>/dev/null | tail -40 || true
echo DONE
