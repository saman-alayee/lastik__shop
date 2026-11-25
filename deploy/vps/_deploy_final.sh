#!/usr/bin/env bash
set -euo pipefail
export NUXT_TELEMETRY_DISABLED=1

echo '=== FRONTEND BUILD ==='
cd /opt/rubberbazar/frontend
npm run generate
rsync -a --delete .output/public/ /var/www/rubberbazar/
chown -R www-data:www-data /var/www/rubberbazar

echo '=== UPSERT ADMINS ==='
cd /opt/rubberbazar/backend
ADMIN_PASS="${ADMIN_PASS:?ADMIN_PASS required}" node upsert-admins.js

echo '=== RESTART API ==='
pm2 restart lastik-api --update-env
sleep 2
curl -sS http://127.0.0.1:3001/api/health
echo
curl -sS -o /dev/null -w 'home:%{http_code}\n' https://rubberbazar.com/
curl -sS -o /dev/null -w 'admin-login:%{http_code}\n' https://rubberbazar.com/admin/login
echo DEPLOY_FINAL_OK
