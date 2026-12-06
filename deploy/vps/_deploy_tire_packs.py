"""Deploy pair/set-only tire quantity rules."""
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
    (ROOT / "backend/src/utils/tire.ts", "/opt/rubberbazar/backend/src/utils/tire.ts"),
    (ROOT / "backend/src/services/cart.service.ts", "/opt/rubberbazar/backend/src/services/cart.service.ts"),
    (ROOT / "backend/src/services/order.service.ts", "/opt/rubberbazar/backend/src/services/order.service.ts"),
    (ROOT / "frontend/utils/tire.ts", "/opt/rubberbazar/frontend/utils/tire.ts"),
    (ROOT / "frontend/components/ProductCard.vue", "/opt/rubberbazar/frontend/components/ProductCard.vue"),
    (ROOT / "frontend/components/product/ProductDetailSpecs.vue", "/opt/rubberbazar/frontend/components/product/ProductDetailSpecs.vue"),
    (ROOT / "frontend/pages/products/[slug].vue", "/opt/rubberbazar/frontend/pages/products/[slug].vue"),
    (ROOT / "frontend/pages/cart/index.vue", "/opt/rubberbazar/frontend/pages/cart/index.vue"),
    (ROOT / "frontend/pages/profile/index.vue", "/opt/rubberbazar/frontend/pages/profile/index.vue"),
]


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
    sftp.close()

    cmd = r"""
set -euo pipefail
export NUXT_TELEMETRY_DISABLED=1
cd /opt/rubberbazar/backend
npm run build
pm2 restart lastik-api --update-env
cd /opt/rubberbazar/frontend
npm run generate
rsync -a --delete .output/public/ /var/www/rubberbazar/
nginx -t && systemctl reload nginx
echo TIRE_PACK_DEPLOY_OK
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
