"""Set live Zibal merchant on production and smoke-test gateway request."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from ubuntu_ssh import run

MERCHANT = "6b0696271cabe83c9f903141"
CALLBACK = "https://rubberbazar.com/api/payments/zibal/callback"

cmd = rf"""
set -euo pipefail
ENV=/opt/rubberbazar/backend/.env
test -f "$ENV"

python3 - <<'PY'
from pathlib import Path
p = Path('/opt/rubberbazar/backend/.env')
lines = p.read_text(encoding='utf-8').splitlines()
kv = {{
  'ZIBAL_MERCHANT': '{MERCHANT}',
  'ZIBAL_CALLBACK_URL': '{CALLBACK}',
}}
seen = set()
out = []
for line in lines:
  if not line or line.lstrip().startswith('#') or '=' not in line:
    out.append(line)
    continue
  key = line.split('=', 1)[0].strip()
  if key in kv:
    out.append(f'{{key}}={{kv[key]}}')
    seen.add(key)
  else:
    out.append(line)
for key, val in kv.items():
  if key not in seen:
    out.append(f'{{key}}={{val}}')
text = '\n'.join(out) + '\n'
p.write_text(text, encoding='utf-8')
print('ENV_UPDATED')
for key in kv:
  for line in text.splitlines():
    if line.startswith(key + '='):
      print(line)
      break
PY

pm2 restart lastik-api --update-env
sleep 2
pm2 show lastik-api | sed -n '1,25p'
curl -sS http://127.0.0.1:3001/api/health || true
echo

# Direct Zibal request smoke test (1000 rial min is 1000; use 10000 rial = 1000 toman)
python3 - <<'PY'
import json, urllib.request
body = json.dumps({{
  'merchant': '{MERCHANT}',
  'amount': 10000,
  'callbackUrl': '{CALLBACK}',
  'description': 'rubberbazar smoke test',
  'orderId': 'SMOKE-TEST',
}}).encode()
req = urllib.request.Request(
  'https://gateway.zibal.ir/v1/request',
  data=body,
  headers={{'Content-Type': 'application/json'}},
  method='POST',
)
with urllib.request.urlopen(req, timeout=30) as r:
  data = json.loads(r.read().decode())
print('ZIBAL_REQUEST', json.dumps(data, ensure_ascii=False))
if data.get('result') == 100 and data.get('trackId'):
  print('PAYMENT_URL', f"https://gateway.zibal.ir/start/{{data['trackId']}}")
  print('ZIBAL_LIVE_OK')
else:
  print('ZIBAL_LIVE_FAIL')
  raise SystemExit(2)
PY
"""

code, out, err = run(cmd, timeout=120)
sys.stdout.write(out)
if err.strip():
    sys.stderr.write(err)
raise SystemExit(code)
