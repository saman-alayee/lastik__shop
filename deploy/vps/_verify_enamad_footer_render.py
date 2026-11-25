from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from ubuntu_ssh import run

cmd = r"""
python3 <<'PY'
from pathlib import Path
# Find footer component usage of enamad html / v-html
for f in sorted(Path('/var/www/rubberbazar/_nuxt').glob('*.js')):
    t = f.read_text('utf-8', 'replace')
    if 'footer-enamad' in t or 'innerHTML' in t and 'trustseal' in t:
        pass
    hits = []
    if 'پشتیبانی' in t and ('trustseal' in t or 'ENAMAD' in t or 'v-html' in t or 'innerHTML' in t):
        hits.append('support+enamadish')
    if 'innerHTML' in t and 'OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L' in t:
        hits.append('innerHTML+code')
    if 'پشتیبانی' in t and 'innerHTML' in t:
        hits.append('support+innerHTML')
    if not hits and 'OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L' not in t and 'پشتیبانی' not in t:
        continue
    if 'پشتیبانی' in t or 'OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L' in t:
        if 'AppFooter' in t or 'پشتیبانی' in t or 'footer-social' in t or 'ما را دنبال کنید' in t:
            print('FILE', f.name, 'hits', hits, 'size', f.stat().st_size)
            # show around پشتیبانی
            i = t.find('پشتیبانی')
            if i >= 0:
                print('AROUND_SUPPORT', t[max(0,i-100):i+500])
            j = t.find('innerHTML')
            if j >= 0 and 'OfVsxk' in t[max(0,j-200):j+200]:
                print('AROUND_INNER', t[max(0,j-120):j+200])
            # search for mt-5 near enamad
            k = t.find('mt-5')
            while k >= 0 and k < len(t):
                window = t[k:k+180]
                if 'innerHTML' in window or 'Ow' in window:
                    print('MT5', window)
                    break
                k = t.find('mt-5', k+1)
PY
echo '--- logo status ---'
curl -sS -o /dev/null -w '%{http_code}\n' -A 'Mozilla/5.0' -e 'https://rubberbazar.com/' 'https://trustseal.enamad.ir/logo.aspx?id=8888992&Code=OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L'
ls -la /var/www/rubberbazar/enamad.png
"""
code, out, err = run(cmd, timeout=60)
print(out)
if err.strip():
    print(err, file=sys.stderr)
raise SystemExit(code)
