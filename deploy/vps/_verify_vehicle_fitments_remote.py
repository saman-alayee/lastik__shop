"""Run remote verification for vehicle fitments."""
from __future__ import annotations

import os
import sys

import paramiko

HOST = os.environ.get("RUBBERBAZAR_HOST", "171.22.25.220")
USER = os.environ.get("RUBBERBAZAR_USER", "root")
PASS = os.environ.get("RUBBERBAZAR_PASS", "")

REMOTE = r"""
set -euo pipefail
sleep 2
curl -sS 'http://127.0.0.1:3001/api/vehicles/makes' -o /tmp/makes.json
curl -sS 'http://127.0.0.1:3001/api/vehicles/compatible-products?make=iran-khodro&model=206&limit=10' -o /tmp/c206.json
curl -sS 'http://127.0.0.1:3001/api/vehicles/compatible-products?make=toyota&model=prado&limit=10' -o /tmp/prado.json
curl -sS 'http://127.0.0.1:3001/api/vehicles/makes/iran-khodro/models/206' -o /tmp/m206.json
python3 <<'PY'
import json
makes = json.load(open('/tmp/makes.json')).get('data')
print('MAKES', [(m['slug'], len(m.get('models') or [])) for m in makes])
assert any(m['slug']=='iran-khodro' for m in makes)
assert any(m['slug']=='toyota' for m in makes)
model = json.load(open('/tmp/m206.json')).get('data')
labels = sorted({(f.get('tireSize') or {}).get('label') for f in (model.get('fitments') or [])})
print('206_SIZES', labels)
assert '185/65R14' in labels
assert '185/65R15' not in labels
ps = json.load(open('/tmp/c206.json')).get('data', {}).get('products') or []
print('206_PRODUCTS', [(p.get('tireBrand'), p.get('tireSizeLabel')) for p in ps])
assert ps
assert all(p.get('tireSizeLabel') in {'185/65R14','195/60R14','205/60R14'} for p in ps)
prado = json.load(open('/tmp/prado.json')).get('data', {}).get('products') or []
print('PRADO', len(prado), [(p.get('tireBrand'), p.get('tireSizeLabel')) for p in prado[:6]])
assert prado
print('VERIFY_OK')
PY
"""


def main() -> int:
    if not PASS:
        raise SystemExit("RUBBERBAZAR_PASS required")
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username=USER, password=PASS, timeout=60, allow_agent=False, look_for_keys=False)
    _i, o, e = c.exec_command(REMOTE, timeout=120, get_pty=True)
    sys.stdout.write(o.read().decode("utf-8", "replace"))
    sys.stderr.write(e.read().decode("utf-8", "replace"))
    code = o.channel.recv_exit_status()
    c.close()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
