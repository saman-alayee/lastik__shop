from __future__ import annotations

import os
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
from ubuntu_ssh import run

cmd = r"""
python3 <<'PY'
import urllib.request, urllib.error

url = 'https://trustseal.enamad.ir/logo.aspx?id=8888992&Code=OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L'
# compare with a random older public seal if known - skip
headers_sets = [
  {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Referer': 'https://rubberbazar.com/',
    'Accept': 'image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8',
    'Sec-Fetch-Dest': 'image',
    'Sec-Fetch-Mode': 'no-cors',
    'Sec-Fetch-Site': 'cross-site',
    'Origin': 'https://rubberbazar.com',
  },
  {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Referer': 'https://rubberbazar.com',
    'Accept': 'image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8',
    'Sec-Fetch-Dest': 'image',
    'Sec-Fetch-Mode': 'no-cors',
    'Sec-Fetch-Site': 'cross-site',
  },
]
for i,h in enumerate(headers_sets):
  try:
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=20) as r:
      print('OK', i, r.status, r.headers.get('Content-Type'), len(r.read(64)))
  except urllib.error.HTTPError as e:
    print('HTTP', i, e.code, e.read(120))
  except Exception as e:
    print('ERR', i, e)

# Check if ANY logo.aspx works (enamad homepage asset)
for test in [
  'https://trustseal.enamad.ir/logo.aspx?id=1&Code=1',
]:
  try:
    with urllib.request.urlopen(urllib.request.Request(test, headers={'User-Agent':'Mozilla/5.0','Referer':'https://enamad.ir/'}), timeout=15) as r:
      print('testOK', r.status)
  except urllib.error.HTTPError as e:
    print('testHTTP', e.code, e.read(80))
  except Exception as e:
    print('testERR', e)
PY
"""
code, out, err = run(cmd, timeout=60)
print(out)
if err.strip():
    print(err, file=sys.stderr)
raise SystemExit(code)
