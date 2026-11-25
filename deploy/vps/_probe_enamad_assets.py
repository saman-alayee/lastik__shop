from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from ubuntu_ssh import run

cmd = r"""
python3 <<'PY'
import urllib.request
cands = [
  'https://enamad.ir/content/images/enamad.png',
  'https://enamad.ir/Images/enamad.png',
  'https://www.enamad.ir/content/images/enamad.png',
  'https://enamad.ir/favicon.ico',
]
for u in cands:
  try:
    req=urllib.request.Request(u, headers={'User-Agent':'Mozilla/5.0','Referer':'https://rubberbazar.com/'})
    with urllib.request.urlopen(req, timeout=15) as r:
      data=r.read(32)
      print(r.status, r.headers.get('Content-Type'), len(data), data[:8], u)
  except Exception as e:
    print('ERR', e, u)
PY
"""
code, out, err = run(cmd, timeout=90)
print(out)
if err.strip():
    print(err, file=sys.stderr)
raise SystemExit(code)
