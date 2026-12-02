"""Upload and run Hamidavi description cleanup on production."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import paramiko

ROOT = Path(__file__).resolve().parents[2]
HOST = os.environ.get("RUBBERBAZAR_HOST", "171.22.25.220")
USER = os.environ.get("RUBBERBAZAR_USER", "root")
PASS = os.environ.get("RUBBERBAZAR_PASS", "")

LOCAL = ROOT / "backend/scripts/strip-hamidavi-from-descriptions.ts"
REMOTE = "/opt/rubberbazar/backend/scripts/strip-hamidavi-from-descriptions.ts"
SEED = ROOT / "backend/prisma/seed-nexen-inventory.ts"
SEED_REMOTE = "/opt/rubberbazar/backend/prisma/seed-nexen-inventory.ts"


def main() -> int:
    if not PASS:
        raise SystemExit("RUBBERBAZAR_PASS required")
    if not LOCAL.exists():
        raise SystemExit(f"missing {LOCAL}")

    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username=USER, password=PASS, timeout=60, allow_agent=False, look_for_keys=False)
    sftp = c.open_sftp()
    print(f"PUT {LOCAL.name}")
    sftp.put(str(LOCAL), REMOTE)
    print(f"PUT {SEED.name}")
    sftp.put(str(SEED), SEED_REMOTE)
    sftp.close()

    cmd = r"""
set -euo pipefail
cd /opt/rubberbazar/backend
npx tsx scripts/strip-hamidavi-from-descriptions.ts
# verify none remain
node <<'NODE'
const { PrismaClient } = require('@prisma/client');
const prisma = new PrismaClient();
(async () => {
  const rows = await prisma.product.findMany({
    where: {
      OR: [
        { description: { contains: 'حمیداوی' } },
        { seoDescription: { contains: 'حمیداوی' } },
      ],
    },
    select: { id: true, name: true, description: true },
  });
  console.log('remaining_hamidavi', rows.length);
  if (rows.length) {
    console.log(rows.slice(0, 5));
    process.exit(1);
  }
  const sample = await prisma.product.findMany({
    where: { tireBrand: 'نکسن' },
    take: 3,
    select: { name: true, description: true },
  });
  console.log(JSON.stringify(sample, null, 2));
  await prisma.$disconnect();
})().catch(async (e) => {
  console.error(e);
  await prisma.$disconnect();
  process.exit(1);
});
NODE
echo HAMIDAVI_STRIP_OK
"""
    _i, o, e = c.exec_command(cmd, timeout=300, get_pty=True)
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
