"""Deploy Zino Tejarat 5-year warranty feature."""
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
    (ROOT / "frontend/constants/site.ts", "/opt/rubberbazar/frontend/constants/site.ts"),
    (ROOT / "frontend/types/index.ts", "/opt/rubberbazar/frontend/types/index.ts"),
    (ROOT / "frontend/components/tire/TireTrustStrip.vue", "/opt/rubberbazar/frontend/components/tire/TireTrustStrip.vue"),
    (ROOT / "frontend/components/tire/TireHomePromoBanner.vue", "/opt/rubberbazar/frontend/components/tire/TireHomePromoBanner.vue"),
    (ROOT / "frontend/components/product/ProductDetailSpecs.vue", "/opt/rubberbazar/frontend/components/product/ProductDetailSpecs.vue"),
    (ROOT / "frontend/components/ProductCard.vue", "/opt/rubberbazar/frontend/components/ProductCard.vue"),
    (ROOT / "backend/src/utils/tire.ts", "/opt/rubberbazar/backend/src/utils/tire.ts"),
    (ROOT / "backend/src/services/torob.service.ts", "/opt/rubberbazar/backend/src/services/torob.service.ts"),
    (ROOT / "backend/src/services/product.service.ts", "/opt/rubberbazar/backend/src/services/product.service.ts"),
    (ROOT / "backend/src/services/settings.service.ts", "/opt/rubberbazar/backend/src/services/settings.service.ts"),
    (ROOT / "backend/scripts/reset-tire-branding.ts", "/opt/rubberbazar/backend/scripts/reset-tire-branding.ts"),
]

ANNOUNCE_SCRIPT = r"""
const { PrismaClient } = require('@prisma/client');
const prisma = new PrismaClient();
const value = { text: 'ارسال سریع به سراسر کشور | گارانتی ۵ ساله زینو تجارت از تاریخ تولید' };
prisma.appSetting
  .upsert({
    where: { key: 'announcement' },
    create: { key: 'announcement', value },
    update: { value },
  })
  .then(() => prisma.$disconnect())
  .then(() => {
    console.log('ANNOUNCEMENT_OK');
  })
  .catch((err) => {
    console.error(err);
    process.exit(1);
  });
"""


def main() -> int:
    if not PASS:
        raise SystemExit("RUBBERBAZAR_PASS required")
    for local, _ in FILES:
        if not local.exists():
            raise SystemExit(f"missing {local}")

    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username=USER, password=PASS, timeout=60, allow_agent=False, look_for_keys=False)
    t = c.get_transport()
    if t:
        t.set_keepalive(20)

    sftp = c.open_sftp()
    for local, remote in FILES:
        print(f"PUT {local.relative_to(ROOT)}")
        sftp.put(str(local), remote)
    with sftp.file("/tmp/update_announcement_warranty.js", "w") as fh:
        fh.write(ANNOUNCE_SCRIPT)
    sftp.close()

    cmd = r"""
set -euo pipefail
export NUXT_TELEMETRY_DISABLED=1
cd /opt/rubberbazar/backend
NODE_PATH=/opt/rubberbazar/backend/node_modules node /tmp/update_announcement_warranty.js
npm run build
pm2 restart lastik-api --update-env
cd /opt/rubberbazar/frontend
npm run generate
rsync -a --delete .output/public/ /var/www/rubberbazar/
nginx -t && systemctl reload nginx
rm -f /tmp/update_announcement_warranty.js
echo WARRANTY_DEPLOY_OK
"""
    _i, o, e = c.exec_command(cmd, timeout=2400, get_pty=True)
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
