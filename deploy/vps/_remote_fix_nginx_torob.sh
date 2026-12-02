#!/bin/bash
set -euo pipefail
rm -f /etc/nginx/sites-enabled/rubberbazar.conf
python3 - <<'PY'
from pathlib import Path
p = Path('/etc/nginx/sites-available/rubberbazar')
text = p.read_text(encoding='utf-8')
block = """
    # Torob Product API v3 + XML feed
    location ^~ /torob_api/ {
        limit_req zone=api_limit burst=40 nodelay;
        proxy_pass http://127.0.0.1:3001;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 60s;
    }

    location ^~ /torob/ {
        limit_req zone=api_limit burst=40 nodelay;
        proxy_pass http://127.0.0.1:3001;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 60s;
    }
"""
if 'location ^~ /torob_api/' in text:
    print('torob locations already present')
else:
    needle = '    location /uploads/ {'
    if needle not in text:
        raise SystemExit('uploads location not found')
    text = text.replace(needle, block + '\n' + needle, 1)
    p.write_text(text, encoding='utf-8')
    print('torob locations inserted')
PY

nginx -t
systemctl reload nginx
echo NGINX_OK

curl -sS -o /tmp/torob-api.json -w 'api_local=%{http_code}\n' \
  -X POST http://127.0.0.1:3001/torob_api/v3/products \
  -H 'Content-Type: application/json' \
  -H 'Host: rubberbazar.com' \
  --data '{"page":1,"sort":"date_added_desc"}'
head -c 220 /tmp/torob-api.json; echo

curl -sS -o /tmp/torob-feed.xml -w 'feed_https=%{http_code}\n' \
  https://127.0.0.1/torob/feed.xml \
  -H 'Host: rubberbazar.com' \
  --resolve rubberbazar.com:443:127.0.0.1 -k
head -c 180 /tmp/torob-feed.xml; echo

curl -sS -o /tmp/torob-api-https.json -w 'api_https=%{http_code}\n' \
  -X POST https://127.0.0.1/torob_api/v3/products \
  -H 'Host: rubberbazar.com' \
  --resolve rubberbazar.com:443:127.0.0.1 -k \
  -H 'Content-Type: application/json' \
  --data '{"page":1,"sort":"date_added_desc"}'
head -c 220 /tmp/torob-api-https.json; echo
echo TOROB_NGINX_SMOKE_OK
