"""Deep-debug why Enamad logo.aspx does not load on rubberbazar.com."""
from __future__ import annotations

import os
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
from ubuntu_ssh import run

ID = "8888992"
CODE = "OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L"
LOGO = f"https://trustseal.enamad.ir/logo.aspx?id={ID}&Code={CODE}"
LOGO_MIXED = f"https://Trustseal.eNamad.ir/logo.aspx?id={ID}&Code={CODE}"
PAGE = f"https://trustseal.enamad.ir/?id={ID}&Code={CODE}"


def try_logo(url: str, ref: str | None) -> None:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
        "Accept-Language": "fa-IR,fa;q=0.9,en;q=0.8",
    }
    if ref:
        headers["Referer"] = ref
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = r.read(32)
            print(f"OK status={r.status} type={r.headers.get('Content-Type')} bytes={len(data)} ref={ref} url={url}")
    except urllib.error.HTTPError as e:
        body = e.read(250).decode("utf-8", "replace").replace("\n", " ")
        print(f"HTTP {e.code} ref={ref} url={url} body={body[:160]}")
    except Exception as e:
        print(f"ERR {type(e).__name__}: {e} ref={ref} url={url}")


def main() -> int:
    print("=== LOCAL logo.aspx ===")
    for url in (LOGO, LOGO_MIXED):
        for ref in (
            "https://rubberbazar.com/",
            "https://www.rubberbazar.com/",
            "https://rubberbazar.ir/",
            "https://www.rubberbazar.ir/",
            None,
        ):
            try_logo(url, ref)

    print("\n=== VPS checks ===")
    cmd = r"""
echo '--- site security headers ---'
curl -sSI https://127.0.0.1/ -H 'Host: rubberbazar.com' -k | tr -d '\r' | grep -iE 'HTTP/|referrer|content-security|x-content|permissions' || true
echo '--- live bundle enamad snippet ---'
python3 - <<'PY'
from pathlib import Path
for f in Path('/var/www/rubberbazar/_nuxt').glob('*.js'):
    t = f.read_text('utf-8', 'replace')
    if 'logo.aspx?id=8888992' not in t:
        continue
    i = t.find('logo.aspx?id=8888992')
    print('FILE', f.name)
    print(t[max(0, i - 260): i + 300])
    window = t[max(0, i - 800): i + 800]
    print('noopener_in_window', 'noopener' in window)
    print('noreferrer_in_window', 'noreferrer' in window)
    print('referrerpolicy_in_window', 'referrerpolicy' in window or 'referrerPolicy' in window)
    print('enamad.png_in_file', '/enamad.png' in t)
    break
else:
    print('NO_BUNDLE_HIT')
PY
echo '--- logo.aspx from VPS ---'
python3 - <<'PY'
import urllib.request, urllib.error
url='https://trustseal.enamad.ir/logo.aspx?id=8888992&Code=OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L'
for ref in ['https://rubberbazar.com/','https://rubberbazar.ir/', None]:
    h={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36','Accept':'image/*,*/*;q=0.8'}
    if ref: h['Referer']=ref
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=20) as r:
            print('OK', r.status, r.headers.get('Content-Type'), 'ref', ref)
    except urllib.error.HTTPError as e:
        print('HTTP', e.code, 'ref', ref, e.read(160).decode('utf-8','replace').replace('\n',' '))
    except Exception as e:
        print('ERR', e, 'ref', ref)
print('--- trust page ---')
try:
    req=urllib.request.Request('https://trustseal.enamad.ir/?id=8888992&Code=OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L', headers={'User-Agent':'Mozilla/5.0','Referer':'https://rubberbazar.com/','Accept-Language':'fa-IR,fa;q=0.9'})
    with urllib.request.urlopen(req, timeout=25) as r:
        body=r.read(8000).decode('utf-8','replace')
        print('PAGE', r.status, 'len', len(body))
        for key in ['خطا', 'شناسنامه', 'rubberbazar', 'دامنه', 'enamad', 'ممنوع', 'Forbidden', '.com', '.ir']:
            print('HAS', key, key in body or key.lower() in body.lower())
        # strip tags lightly
        import re
        text=re.sub(r'<[^>]+>', ' ', body)
        text=re.sub(r'\s+', ' ', text)
        print('TEXT', text[:900])
except Exception as e:
    print('PAGE_ERR', e)
PY
"""
    code, out, err = run(cmd, timeout=120)
    print(out)
    if err.strip():
        print(err, file=sys.stderr)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
