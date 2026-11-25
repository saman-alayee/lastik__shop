#!/bin/bash
set -euo pipefail
cd /opt/rubberbazar/frontend

# Swap if missing (2GB RAM hosts need it for Nuxt build)
if ! swapon --show | grep -q .; then
  fallocate -l 2G /swapfile || dd if=/dev/zero of=/swapfile bs=1M count=2048
  chmod 600 /swapfile
  mkswap /swapfile
  swapon /swapfile
  grep -q '/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

export NODE_OPTIONS=--max-old-space-size=1536
export NUXT_IGNORE_LOCK=1
export NUXT_TELEMETRY_DISABLED=1
export CI=true

# Avoid interactive telemetry prompt on fresh hosts
mkdir -p ~/.config/nuxt
printf 'false\n' > ~/.config/nuxt/telemetry.json 2>/dev/null || true

npm ci --no-fund --no-audit
npx nuxi telemetry disable || true
npx nuxi build
test -f .output/public/index.html

rm -rf /var/www/rubberbazar/*
cp -a .output/public/. /var/www/rubberbazar/
if [ -d public/images ] && [ ! -d /var/www/rubberbazar/images ]; then
  cp -a public/images /var/www/rubberbazar/
fi

ls /var/www/rubberbazar | head
echo FRONTEND_BUILD_OK
