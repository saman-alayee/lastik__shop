#!/usr/bin/env bash
set -u
echo '=== INDEX ==='
ls -la /var/www/rubberbazar/index.html
ls /var/www/rubberbazar/_nuxt 2>/dev/null | wc -l
echo '=== HTML SNIP ==='
head -c 900 /var/www/rubberbazar/index.html
echo
echo '=== CURL ==='
curl -sS -m 10 https://rubberbazar.com/ | wc -c
curl -sS -m 10 -I https://rubberbazar.com/ | head -25
echo '=== WWW ==='
curl -sS -m 10 -o /dev/null -w 'www:%{http_code}\n' https://www.rubberbazar.com/ || true
echo '=== API ==='
curl -sS -m 8 https://rubberbazar.com/api/health || true
echo
echo '=== SAMPLE ASSET ==='
JS=$(ls /var/www/rubberbazar/_nuxt/*.js 2>/dev/null | head -1 || true)
echo "asset=$JS"
if [ -n "${JS:-}" ]; then
  BN=$(basename "$JS")
  curl -sS -m 8 -o /dev/null -w "asset_http:%{http_code} size:%{size_download}\n" "https://rubberbazar.com/_nuxt/$BN"
fi
echo '=== NGINX ==='
ls /etc/nginx/sites-enabled/
grep -nE 'root |server_name|location |try_files|proxy_pass' /etc/nginx/sites-enabled/* 2>/dev/null | head -60
echo '=== DISK/MEM ==='
df -h / | tail -1
free -h | head -2
echo '=== DNS ==='
getent hosts rubberbazar.com www.rubberbazar.com || true
echo DONE
