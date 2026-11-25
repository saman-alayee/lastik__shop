"""Probe Enamad CDN for 0-star / base seal badge assets and download best match."""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
from ubuntu_ssh import put_file, run

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "frontend" / "public" / "enamad.png"

cmd = r"""
python3 <<'PY'
import urllib.request, urllib.error, os, struct, zlib
from pathlib import Path

candidates = []
# Star2 folders often encode rating; also try common static badge names
bases = [
  'https://trustseal.enamad.ir/Content/Images/',
  'https://trustseal.enamad.ir/content/images/',
  'https://enamad.ir/content/images/',
  'https://www.enamad.ir/content/images/',
]
names = []
for n in range(0, 10):
  names += [f'Star2/{n}.png', f'Star2/{n}0.png', f'Star2/{n}1.png', f'Star/{n}.png', f'star{n}.png']
names += [
  'Star2/80.png','Star2/81.png','Star2/82.png','Star2/83.png','Star2/84.png','Star2/85.png',
  'Star2/90.png','Star2/91.png','Star2/00.png','Star2/0.png',
  'enamad.png','enamad0.png','logo.png','namad.png','Namad0.png','0star.png','star0.png',
  'EnamadLogo.png','enamad-logo.png','seal0.png','Temp.png','temp.png','WithoutStar.png',
  'nostar.png','NoStar.png','basic.png','Basic.png','new.png',
]
seen=set()
for b in bases:
  for n in names:
    u=b+n
    if u in seen: continue
    seen.add(u)
    try:
      req=urllib.request.Request(u, headers={'User-Agent':'Mozilla/5.0','Referer':'https://rubberbazar.com/','Accept':'image/*,*/*'})
      with urllib.request.urlopen(req, timeout=12) as r:
        data=r.read()
        ctype=r.headers.get('Content-Type','')
        if data.startswith(b'\x89PNG') or data[:3]==b'GIF' or data[:2]==b'\xff\xd8':
          print('OK', len(data), ctype, u)
          candidates.append((u, data))
          Path('/tmp').joinpath('enamad-'+str(len(candidates))+'.bin').write_bytes(data)
    except Exception as e:
      pass

print('FOUND', len(candidates))
# Prefer likely 0-star names
prefer = ['Star2/80.png','Star2/0.png','Star2/00.png','Star2/90.png','WithoutStar','nostar','0star','Temp','basic']
chosen=None
for pref in prefer:
  for u,data in candidates:
    if pref.lower() in u.lower():
      chosen=(u,data); break
  if chosen: break
if not chosen and candidates:
  # if only 81 (1-star) etc, still list; pick smallest/first Star2
  for u,data in candidates:
    if 'Star2/' in u:
      chosen=(u,data); break
  if not chosen:
    chosen=candidates[0]
if chosen:
  Path('/tmp/enamad-chosen.png').write_bytes(chosen[1])
  print('CHOSEN', chosen[0], len(chosen[1]))
else:
  print('NONE')
PY
ls -la /tmp/enamad-chosen.png /tmp/enamad-*.bin 2>/dev/null | head -30
"""

code, out, err = run(cmd, timeout=180)
print(out)
if err.strip():
    print(err, file=sys.stderr)

# If chosen exists, download via sftp cat base64
if "CHOSEN" in out:
    code2, out2, err2 = run(
        "base64 /tmp/enamad-chosen.png | head -c 200000; echo; echo ENAMAD_B64_OK",
        timeout=60,
    )
    # parse and write locally
    lines = out2.strip().splitlines()
    if lines and lines[-1] == "ENAMAD_B64_OK":
        import base64

        b64 = "".join(lines[:-1])
        raw = base64.b64decode(b64)
        OUT.write_bytes(raw)
        print(f"WROTE {OUT} bytes={len(raw)}")
    else:
        print(out2[:500])
        print(err2)
else:
    print("No asset chosen on remote")

raise SystemExit(code)
