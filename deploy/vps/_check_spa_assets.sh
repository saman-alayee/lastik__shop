#!/usr/bin/env bash
set -u
HTML=$(curl -sS -m 10 https://rubberbazar.com/)
echo "$HTML" | tr '"' '\n' | grep -E '^/_nuxt/|^/images/' | head -30
echo '=== CHECK FILES ==='
for f in \
  /_nuxt/entry.BZ6Uf5WR.css \
  /_nuxt/CvYgKJ3j.js \
  /images/tire/hero-stock.jpg \
  /logo-full-dark.png
do
  code=$(curl -sS -m 8 -o /dev/null -w '%{http_code}' "https://rubberbazar.com$f" || echo ERR)
  echo "$code $f"
done
echo '=== HTTP REDIRECT ==='
curl -sS -m 8 -o /dev/null -w 'http:%{http_code} redirect:%{redirect_url}\n' http://rubberbazar.com/ || true
echo '=== SW ==='
curl -sS -m 8 -o /dev/null -w 'sw:%{http_code}\n' https://rubberbazar.com/sw.js || true
echo DONE
