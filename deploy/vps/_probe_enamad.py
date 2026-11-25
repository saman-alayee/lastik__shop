from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from ubuntu_ssh import run

cmd = r"""
python3 - <<'PY'
import urllib.request
urls = [
  'https://trustseal.enamad.ir/logo.aspx?id=8888992&Code=OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L',
  'https://Trustseal.eNamad.ir/logo.aspx?id=8888992&Code=OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L',
]
refs = [
  'https://rubberbazar.com/',
  'https://www.rubberbazar.com/',
  'https://rubberbazar.ir/',
  'https://www.rubberbazar.ir/',
]
for url in urls:
  for ref in refs:
    req = urllib.request.Request(url, headers={
      'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
      'Referer': ref,
      'Accept': 'image/avif,image/webp,image/apng,image/*,*/*;q=0.8',
    })
    try:
      with urllib.request.urlopen(req, timeout=20) as r:
        print(r.status, r.headers.get('Content-Type'), len(r.read()), 'REF', ref, 'URL', url[:40])
    except Exception as e:
      print('ERR', e, 'REF', ref)
  print('---')
# trust page
req = urllib.request.Request(
  'https://trustseal.enamad.ir/?id=8888992&Code=OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L',
  headers={'User-Agent':'Mozilla/5.0','Referer':'https://rubberbazar.com/'},
)
try:
  with urllib.request.urlopen(req, timeout=20) as r:
    body = r.read(1200).decode('utf-8','replace')
    print('PAGE', r.status, r.headers.get('Content-Type'))
    print(body[:800])
except Exception as e:
  print('PAGE_ERR', e)
PY
"""
code, out, err = run(cmd, timeout=90)
print(out)
if err.strip():
    print(err, file=sys.stderr)
raise SystemExit(code)
