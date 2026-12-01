"""Deploy corrected vehicle/fitment size mappings to production."""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import paramiko

ROOT = Path(__file__).resolve().parents[2]
HOST = os.environ.get("RUBBERBAZAR_HOST", "171.22.25.220")
USER = os.environ.get("RUBBERBAZAR_USER", "root")
PASS = os.environ.get("RUBBERBAZAR_PASS", "")

FILES = [
    (
        ROOT / "backend/prisma/data/vehicle-fitments-iran.json",
        "/opt/rubberbazar/backend/prisma/data/vehicle-fitments-iran.json",
    ),
    (
        ROOT / "backend/prisma/seed-vehicle-fitments.ts",
        "/opt/rubberbazar/backend/prisma/seed-vehicle-fitments.ts",
    ),
    (
        ROOT / "backend/prisma/seed-tire-demo.ts",
        "/opt/rubberbazar/backend/prisma/seed-tire-demo.ts",
    ),
]


def connect() -> paramiko.SSHClient:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username=USER, password=PASS, timeout=60, allow_agent=False, look_for_keys=False)
    t = c.get_transport()
    if t:
        t.set_keepalive(20)
    return c


def run(c: paramiko.SSHClient, cmd: str, timeout: int = 900) -> int:
    print(f"\n>>> {cmd[:160].replace(chr(10), ' ')}...")
    _i, o, e = c.exec_command(cmd, timeout=timeout, get_pty=True)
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
    print(f"<<< exit {code}")
    return code


def main() -> int:
    if not PASS:
        raise SystemExit("RUBBERBAZAR_PASS required")
    for attempt in range(1, 4):
        try:
            c = connect()
            sftp = c.open_sftp()
            for local, remote in FILES:
                print(f"PUT {local.name} -> {remote}")
                sftp.put(str(local), remote)
            sftp.close()
            code = run(
                c,
                r"""
set -euo pipefail
cd /opt/rubberbazar/backend
npx tsx prisma/seed-vehicle-fitments.ts
pm2 restart lastik-api --update-env
sleep 2
curl -sS 'http://127.0.0.1:3001/api/vehicles/makes' | python3 - <<'PY'
import sys, json
payload = json.load(sys.stdin)
data = payload.get('data') if isinstance(payload, dict) else payload
makes = data if isinstance(data, list) else []
print('MAKES', [(m.get('slug'), len(m.get('models') or [])) for m in makes])
assert any(m.get('slug')=='iran-khodro' for m in makes)
assert any(m.get('slug')=='toyota' for m in makes)
print('MAKES_OK')
PY
curl -sS 'http://127.0.0.1:3001/api/vehicles/compatible-products?make=iran-khodro&model=206&limit=10' | python3 - <<'PY'
import sys, json
payload = json.load(sys.stdin)
data = payload.get('data') if isinstance(payload, dict) else payload
products = (data or {}).get('products') or []
print('206_PRODUCTS', [(p.get('tireBrand'), p.get('tireSizeLabel')) for p in products[:8]])
assert products, 'no products for 206'
assert all(str(p.get('tireSizeLabel') or '') in {'185/65R14','195/60R14','205/60R14'} for p in products)
print('COMPAT_OK')
PY
echo VEHICLE_FITMENTS_OK
""",
                timeout=900,
            )
            c.close()
            return code
        except Exception as exc:  # noqa: BLE001
            print(f"attempt {attempt} failed: {exc}")
            time.sleep(3)
    raise SystemExit("deploy failed")


if __name__ == "__main__":
    raise SystemExit(main())
