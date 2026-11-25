#!/usr/bin/env bash
set -euo pipefail

echo '=== HEALTH ==='
curl -sS http://127.0.0.1:3001/api/health
echo
curl -sS -o /dev/null -w 'home:%{http_code} time:%{time_total}\n' https://rubberbazar.com/
curl -sS -o /dev/null -w 'shop:%{http_code}\n' https://rubberbazar.com/shop
curl -sS -o /dev/null -w 'contact:%{http_code}\n' https://rubberbazar.com/contact
curl -sS -o /dev/null -w 'logo-dark:%{http_code} size:%{size_download}\n' https://rubberbazar.com/logo-full-dark.png
curl -sS -o /dev/null -w 'bale:%{http_code} size:%{size_download}\n' https://rubberbazar.com/images/social/bale.png
curl -sS -o /dev/null -w 'warehouse:%{http_code} size:%{size_download}\n' https://rubberbazar.com/images/tire/hero-warehouse.jpg
curl -sS -o /dev/null -w 'api-products:%{http_code}\n' 'https://rubberbazar.com/api/products?limit=3'
curl -sS -o /dev/null -w 'api-makes:%{http_code}\n' https://rubberbazar.com/api/vehicles/makes

echo '=== TITLE / BRAND ==='
curl -sS https://rubberbazar.com/ | tr '\n' ' ' | grep -oE '<title>[^<]+</title>' | head -1 || true
if curl -sS https://rubberbazar.com/ | grep -q 'لاستیک بازار کلان'; then
  echo 'KALAN_STILL_PRESENT'
else
  echo 'NO_KALAN_OK'
fi

echo '=== SMS CHECK ==='
cd /opt/rubberbazar/backend
python3 <<'PY'
import os, re, urllib.request, urllib.parse
from pathlib import Path

env = {}
for line in Path('.env').read_text(encoding='utf-8', errors='replace').splitlines():
    line = line.strip()
    if not line or line.startswith('#') or '=' not in line:
        continue
    k, v = line.split('=', 1)
    env[k.strip()] = v.strip().strip('"').strip("'")

keys = [
    'SMS_PROVIDER',
    'MELIPAYAMAK_USERNAME',
    'MELIPAYAMAK_PASSWORD',
    'MELIPAYAMAK_API_KEY',
    'MELIPAYAMAK_SENDER',
    'MELIPAYAMAK_OTP_BODY_ID',
    'MELIPAYAMAK_CUSTOMER_BODY_ID',
    'MELIPAYAMAK_ADMIN_BODY_ID',
    'MELIPAYAMAK_ADMIN_PHONES',
    'OTP_DEV_MODE',
]
for k in keys:
    v = env.get(k, '')
    if not v:
        print(f'{k}=MISSING')
    elif k in ('MELIPAYAMAK_PASSWORD', 'MELIPAYAMAK_API_KEY'):
        print(f'{k}=SET(len={len(v)})')
    else:
        print(f'{k}={v}')

user = env.get('MELIPAYAMAK_USERNAME', '')
cred = env.get('MELIPAYAMAK_API_KEY') or env.get('MELIPAYAMAK_PASSWORD', '')
print('provider', env.get('SMS_PROVIDER'))
print('otp_dev_mode', env.get('OTP_DEV_MODE'))
if not user or not cred:
    print('SMS_STATUS NOT_CONFIGURED')
else:
    data = urllib.parse.urlencode({'username': user, 'password': cred}).encode()
    req = urllib.request.Request(
        'https://api.payamak-panel.com/post/Users.asmx/GetUserCredit2',
        data=data,
        method='POST',
    )
    req.add_header('Content-Type', 'application/x-www-form-urlencoded')
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            body = r.read().decode('utf-8', 'replace')
        m = re.search(r'>([-+]?(?:\d+\.?\d*|\.\d+))<', body)
        credit = m.group(1) if m else 'PARSE_FAIL'
        print('SMS_CREDIT_RIALS', credit)
        print('SMS_CREDIT_RAW', body[:180].replace('\n', ' '))
        if credit == '-1':
            print('SMS_STATUS AUTH_FAIL')
        elif credit == 'PARSE_FAIL':
            print('SMS_STATUS PARSE_FAIL')
        else:
            c = float(credit)
            print('SMS_CREDIT_TOMAN', int(c / 10))
            print('SMS_STATUS', 'OK')
            if c < 500000:
                print('SMS_WARN LOW_CREDIT')
    except Exception as e:
        print('SMS_CREDIT_ERROR', type(e).__name__, e)
        print('SMS_STATUS ERROR')
PY

echo '=== API PRODUCTS SAMPLE ==='
curl -sS 'http://127.0.0.1:3001/api/products?limit=2' | python3 -c 'import sys,json; d=json.load(sys.stdin); print("success", d.get("success")); print("count", len((d.get("data") or {}).get("products") or [])); print("first", (((d.get("data") or {}).get("products") or [{}])[0].get("name") or "")[:80])'

echo '=== PM2 ==='
pm2 jlist | python3 -c 'import sys,json; d=json.load(sys.stdin); p=d[0]; print(p["name"], p["pm2_env"]["status"], "restarts", p["pm2_env"].get("restart_time"))'
echo TEST_DONE
