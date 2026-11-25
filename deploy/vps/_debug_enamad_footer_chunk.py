from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from ubuntu_ssh import run

cmd = r"""
python3 <<'PY'
from pathlib import Path
for f in Path('/var/www/rubberbazar/_nuxt').glob('*.js'):
    t = f.read_text('utf-8', 'replace')
    if 'footer-enamad' not in t and not ('referrerPolicy' in t and 'enamad' in t.lower()):
        continue
    print('FILE', f.name)
    i = t.find('footer-enamad')
    if i >= 0:
        print(t[max(0, i - 250): i + 500])
    for k in ['referrerpolicy', 'referrerPolicy', 'noopener', 'noreferrer', 'logo.aspx', 'code:']:
        print(k, t.find(k))
PY
"""
code, out, err = run(cmd, timeout=60)
print(out)
if err.strip():
    print(err, file=sys.stderr)
raise SystemExit(code)
