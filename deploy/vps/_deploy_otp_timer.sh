#!/usr/bin/env bash
set -euo pipefail
export NUXT_TELEMETRY_DISABLED=1

echo '=== BACKEND BUILD ==='
cd /opt/rubberbazar/backend
npm run build
pm2 restart lastik-api --update-env
sleep 2
curl -sS http://127.0.0.1:3001/api/health
echo

echo '=== FRONTEND BUILD ==='
cd /opt/rubberbazar/frontend
npm run generate
rsync -a --delete .output/public/ /var/www/rubberbazar/
chown -R www-data:www-data /var/www/rubberbazar
echo OTP_TIMER_DEPLOY_OK
