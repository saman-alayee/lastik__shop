"""Verify warranty strings on VPS."""
from __future__ import annotations

import os
import sys

import paramiko

HOST = os.environ.get("RUBBERBAZAR_HOST", "171.22.25.220")
USER = os.environ.get("RUBBERBAZAR_USER", "root")
PASS = os.environ.get("RUBBERBAZAR_PASS", "")


def main() -> int:
    if not PASS:
        raise SystemExit("RUBBERBAZAR_PASS required")
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username=USER, password=PASS, timeout=60, allow_agent=False, look_for_keys=False)
    cmd = r"""
set -euo pipefail
echo '--- source ---'
grep -n 'PRODUCT_WARRANTY\|زینو' /opt/rubberbazar/frontend/constants/site.ts | head
grep -n 'pd-warranty\|PRODUCT_WARRANTY' /opt/rubberbazar/frontend/components/product/ProductDetailSpecs.vue | head
echo '--- dist api ---'
grep -n 'PRODUCT_WARRANTY_TEXT\|زینو تجارت' /opt/rubberbazar/backend/dist/utils/tire.js | head
echo '--- public js utf8 ---'
python3 - <<'PY'
from pathlib import Path
root = Path('/var/www/rubberbazar/_nuxt')
needle = 'زینو تجارت'
hits = []
for p in root.glob('*.js'):
    try:
        text = p.read_text(encoding='utf-8', errors='ignore')
    except Exception:
        continue
    if needle in text or 'گارانتی زینو' in text or 'PRODUCT_WARRANTY' in text:
        hits.append(p.name)
print('hits', len(hits))
print('\n'.join(hits[:10]) if hits else 'NONE')
PY
echo VERIFY_WARRANTY_OK
"""
    _i, o, e = c.exec_command(cmd, timeout=180, get_pty=True)
    while True:
        line = o.readline()
        if not line:
            break
        sys.stdout.write(line)
        sys.stdout.flush()
    code = o.channel.recv_exit_status()
    err = e.read().decode("utf-8", "replace")
    if err:
        sys.stderr.write(err)
    c.close()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
