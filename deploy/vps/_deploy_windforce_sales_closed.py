"""Deploy Windforce salesClosed (visible, not purchasable)."""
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
    (ROOT / "backend/src/utils/tire.ts", "/opt/rubberbazar/backend/src/utils/tire.ts"),
    (
        ROOT / "backend/src/services/product.service.ts",
        "/opt/rubberbazar/backend/src/services/product.service.ts",
    ),
    (
        ROOT / "backend/src/services/cart.service.ts",
        "/opt/rubberbazar/backend/src/services/cart.service.ts",
    ),
    (
        ROOT / "backend/scripts/set-windforce-sales-closed.ts",
        "/opt/rubberbazar/backend/scripts/set-windforce-sales-closed.ts",
    ),
    (
        ROOT / "backend/prisma/seed-windforce-inventory.ts",
        "/opt/rubberbazar/backend/prisma/seed-windforce-inventory.ts",
    ),
    (
        ROOT / "backend/prisma/seed-windforce-pdf-catalog.ts",
        "/opt/rubberbazar/backend/prisma/seed-windforce-pdf-catalog.ts",
    ),
    (
        ROOT / "frontend/types/index.ts",
        "/opt/rubberbazar/frontend/types/index.ts",
    ),
    (
        ROOT / "frontend/components/ProductCard.vue",
        "/opt/rubberbazar/frontend/components/ProductCard.vue",
    ),
    (
        ROOT / "frontend/pages/products/[slug].vue",
        "/opt/rubberbazar/frontend/pages/products/[slug].vue",
    ),
    (
        ROOT / "frontend/components/product/ProductDetailSpecs.vue",
        "/opt/rubberbazar/frontend/components/product/ProductDetailSpecs.vue",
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


def run(c: paramiko.SSHClient, cmd: str, timeout: int = 1800) -> int:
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
export NUXT_TELEMETRY_DISABLED=1
cd /opt/rubberbazar/backend
npx tsx scripts/set-windforce-sales-closed.ts
npm run build
pm2 restart lastik-api --update-env
sleep 2
curl -sS 'http://127.0.0.1:3001/api/products?category=windforce&limit=5' | python3 - <<'PY'
import sys, json
payload = json.load(sys.stdin)
data = payload.get('data') or payload
items = data.get('products') if isinstance(data, dict) else data
if isinstance(data, dict) and not items:
    items = data.get('items') or data.get('data') or []
rows = []
for p in (items or [])[:5]:
    rows.append((p.get('tireBrand'), p.get('salesClosed'), p.get('inStock'), p.get('unavailableMessage') or p.get('holdMessage')))
print('VERIFY', rows)
assert rows and all(r[1] is True and r[2] is False for r in rows), rows
print('VERIFY_OK')
PY
cd /opt/rubberbazar/frontend
npm run generate
rsync -a --delete .output/public/ /var/www/rubberbazar/
chown -R www-data:www-data /var/www/rubberbazar
grep -R -l 'فروش بسته است' /var/www/rubberbazar/_nuxt | head -3 || true
echo WINDFORCE_SALES_CLOSED_OK
""",
                timeout=1800,
            )
            c.close()
            return code
        except Exception as exc:  # noqa: BLE001
            print(f"attempt {attempt} failed: {exc}")
            time.sleep(3)
    raise SystemExit("deploy failed")


if __name__ == "__main__":
    raise SystemExit(main())
