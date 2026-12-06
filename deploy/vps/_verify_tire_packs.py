"""Verify tire pack rules on VPS."""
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
echo '--- backend utils ---'
grep -n 'TIRE_QTY_ERROR\|isValidTirePackQuantity\|TIRE_PACK_MIN' /opt/rubberbazar/backend/src/utils/tire.ts | head -20
echo '--- backend dist ---'
grep -n 'فروش لاستیک فقط\|isValidTirePackQuantity' /opt/rubberbazar/backend/dist/utils/tire.js | head -10 || true
echo '--- cart service ---'
grep -n 'isValidTirePackQuantity\|TIRE_QTY_ERROR' /opt/rubberbazar/backend/src/services/cart.service.ts | head -20
echo '--- order service ---'
grep -n 'isValidTirePackQuantity\|TIRE_QTY_ERROR' /opt/rubberbazar/backend/src/services/order.service.ts | head -10
echo '--- frontend PDP ---'
grep -n 'ست ۴ حلقه\|addToCartQty\|فروش فقط' /opt/rubberbazar/frontend/components/product/ProductDetailSpecs.vue | head -20
echo '--- live public hint ---'
grep -Rnl 'فروش فقط' /var/www/rubberbazar 2>/dev/null | head -8 || true
grep -R 'فروش فقط به‌صورت جفت' /var/www/rubberbazar --include='*.js' --include='*.html' -l 2>/dev/null | head -5 || true
pm2 describe lastik-api | sed -n '1,12p'
echo VERIFY_TIRE_PACK_OK
"""
    _i, o, e = c.exec_command(cmd, timeout=120, get_pty=True)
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
