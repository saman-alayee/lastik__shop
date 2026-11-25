#!/usr/bin/env bash
set -euo pipefail
cd /opt/rubberbazar/backend
ADMIN_PASS="${ADMIN_PASS:?ADMIN_PASS required}" node upsert-admins.js
pm2 restart lastik-api --update-env
sleep 2
curl -sS http://127.0.0.1:3001/api/health
echo
curl -sS -o /dev/null -w 'admin-login:%{http_code}\n' https://rubberbazar.com/admin/login
echo ADMINS_READY
