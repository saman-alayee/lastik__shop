"""Deploy Tipax COD shipping notice + admin tipax-fee endpoint."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import paramiko

ROOT = Path(__file__).resolve().parents[2]
HOST = os.environ.get("RUBBERBAZAR_HOST", "171.22.25.220")
USER = os.environ.get("RUBBERBAZAR_USER", "root")
PASS = os.environ.get("RUBBERBAZAR_PASS", "")

FILES = [
    (ROOT / "backend/src/config/shipping.ts", "/opt/rubberbazar/backend/src/config/shipping.ts"),
    (ROOT / "backend/src/services/settings.service.ts", "/opt/rubberbazar/backend/src/services/settings.service.ts"),
    (ROOT / "backend/src/services/order.service.ts", "/opt/rubberbazar/backend/src/services/order.service.ts"),
    (ROOT / "backend/src/routes/admin.routes.ts", "/opt/rubberbazar/backend/src/routes/admin.routes.ts"),
    (ROOT / "frontend/constants/shipping.ts", "/opt/rubberbazar/frontend/constants/shipping.ts"),
    (ROOT / "frontend/composables/useShippingSettings.ts", "/opt/rubberbazar/frontend/composables/useShippingSettings.ts"),
    (ROOT / "frontend/types/index.ts", "/opt/rubberbazar/frontend/types/index.ts"),
    (ROOT / "frontend/pages/checkout/index.vue", "/opt/rubberbazar/frontend/pages/checkout/index.vue"),
    (ROOT / "frontend/pages/cart/index.vue", "/opt/rubberbazar/frontend/pages/cart/index.vue"),
    (ROOT / "frontend/pages/profile/orders/[id].vue", "/opt/rubberbazar/frontend/pages/profile/orders/[id].vue"),
    (ROOT / "frontend/pages/admin/orders/index.vue", "/opt/rubberbazar/frontend/pages/admin/orders/index.vue"),
    (ROOT / "frontend/pages/admin/settings/index.vue", "/opt/rubberbazar/frontend/pages/admin/settings/index.vue"),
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
    print(f"\n>>> {cmd[:180].replace(chr(10), ' ')}...")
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
    for local, _remote in FILES:
        if not local.exists():
            raise SystemExit(f"missing {local}")

    c = connect()
    sftp = c.open_sftp()
    for local, remote in FILES:
        print(f"PUT {local.relative_to(ROOT)}")
        sftp.put(str(local), remote)
    sftp.close()

    code = run(
        c,
        r"""
set -euo pipefail
export NUXT_TELEMETRY_DISABLED=1

cd /opt/rubberbazar/backend
npm run build
pm2 restart lastik-api --update-env

# Keep storefront shipping hint aligned with Tipax COD policy.
node <<'NODE'
const { PrismaClient } = require('@prisma/client');
const prisma = new PrismaClient();
const KEY = 'shipping';
const HINT =
  'ارسال با تیپاکس؛ هزینه بعد از استعلام اعلام می‌شود و به‌صورت پس‌کرایه (پس‌پرداخت) بر عهده مشتری است';
(async () => {
  const row = await prisma.appSetting.findUnique({ where: { key: KEY } });
  const current = row && typeof row.value === 'object' && row.value ? row.value : {};
  const next = {
    nationwideFee: Number(current.nationwideFee) || 0,
    nationwideHint: HINT,
    cartHoldMinutes: Number(current.cartHoldMinutes) || 30,
    shipRequestDeadlineDays: Number(current.shipRequestDeadlineDays) || 14,
  };
  await prisma.appSetting.upsert({
    where: { key: KEY },
    create: { key: KEY, value: next },
    update: { value: next },
  });
  console.log('shipping hint updated');
  await prisma.$disconnect();
})().catch(async (err) => {
  console.error(err);
  await prisma.$disconnect();
  process.exit(1);
});
NODE

cd /opt/rubberbazar/frontend
npm run generate
rsync -a --delete .output/public/ /var/www/rubberbazar/
nginx -t && systemctl reload nginx
echo TIPAX_DEPLOY_OK
""",
        timeout=2400,
    )
    c.close()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
