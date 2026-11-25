from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from ubuntu_ssh import run

cmd = r"""
python3 <<'PY'
from pathlib import Path
needle = "referrerpolicy='origin' target='_blank' href='https://trustseal.enamad.ir/?id=8888992"
for f in Path('/var/www/rubberbazar/_nuxt').glob('*.js'):
    t = f.read_text('utf-8', 'replace')
    if needle not in t and 'Code=OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L' not in t:
        continue
    print('FILE', f.name)
    i = t.find("trustseal.enamad.ir/?id=8888992")
    print(t[max(0, i - 80): i + 420])
    snippet = t[max(0, i - 80): i + 420]
    print('has_noopener_in_snippet', 'noopener' in snippet)
    print('has_noreferrer_in_snippet', 'noreferrer' in snippet)
    print('has_aria_in_snippet', 'aria-label' in snippet)
    print('has_class_footer_enamad', 'footer-enamad' in t)
    break
else:
    print('NOT_FOUND')
PY
"""
code, out, err = run(cmd, timeout=60)
print(out)
if err.strip():
    print(err, file=sys.stderr)
raise SystemExit(code)
