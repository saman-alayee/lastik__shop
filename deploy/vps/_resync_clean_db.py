"""Checkpoint local SQLite to a clean single file, upload, upsert admins, restart API."""
from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

import paramiko

PASS = os.environ["RUBBERBAZAR_PASS"]
ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "backend" / "prisma" / "dev.db"
CLEAN = ROOT / "deploy" / "release" / "prod-clean.db"
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]

UPSERT = r"""
const { PrismaClient } = require('@prisma/client');
const bcrypt = require('bcryptjs');
(async () => {
  const prisma = new PrismaClient();
  const hash = await bcrypt.hash(process.env.ADMIN_PASS, 10);
  const admins = [
    { phone: '09051770091', firstName: 'سامان', lastName: 'علایی' },
    { phone: '09121877325', firstName: 'ادمین', lastName: 'سایت' },
  ];
  for (const a of admins) {
    const u = await prisma.user.upsert({
      where: { phone: a.phone },
      update: {
        firstName: a.firstName,
        lastName: a.lastName,
        role: 'ADMIN',
        isActive: true,
        passwordHash: hash,
      },
      create: {
        phone: a.phone,
        firstName: a.firstName,
        lastName: a.lastName,
        role: 'ADMIN',
        isActive: true,
        passwordHash: hash,
      },
    });
    console.log('ADMIN_OK', u.phone, u.firstName, u.lastName);
  }
  const demo = await prisma.user.findUnique({ where: { phone: '09120000000' } });
  if (demo) {
    await prisma.user.update({
      where: { phone: '09120000000' },
      data: { isActive: false, role: 'CUSTOMER' },
    });
    console.log('DEMO_DISABLED');
  }
  console.log(JSON.stringify({
    products: await prisma.product.count(),
    categories: await prisma.category.count(),
    admins: await prisma.user.findMany({
      where: { role: 'ADMIN', isActive: true },
      select: { phone: true, firstName: true, lastName: true },
    }),
  }));
  await prisma.$disconnect();
})().catch((e) => { console.error(e); process.exit(1); });
"""


def make_clean_db() -> None:
    if CLEAN.exists():
        CLEAN.unlink()
    src = sqlite3.connect(str(SRC))
    # merge WAL into main then backup
    src.execute("PRAGMA wal_checkpoint(FULL)")
    dst = sqlite3.connect(str(CLEAN))
    src.backup(dst)
    dst.execute("VACUUM")
    dst.close()
    src.close()
    # verify
    c = sqlite3.connect(str(CLEAN))
    products = c.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    users = c.execute("SELECT phone, role FROM users").fetchall()
    c.execute("PRAGMA integrity_check")
    integrity = c.execute("PRAGMA integrity_check").fetchone()[0]
    c.close()
    print("clean db", CLEAN.stat().st_size, "products", products, "users", users, "integrity", integrity)
    if integrity != "ok":
        raise SystemExit("clean db integrity failed")


def main() -> int:
    make_clean_db()
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(
        "171.22.25.220",
        username="root",
        password=PASS,
        timeout=40,
        allow_agent=False,
        look_for_keys=False,
    )

    def run(cmd: str, timeout: int = 180) -> int:
        print(">>>", cmd[:160])
        _i, o, e = c.exec_command(cmd, timeout=timeout, get_pty=True)
        while True:
            line = o.readline()
            if not line:
                break
            sys.stdout.write(line)
            sys.stdout.flush()
        code = o.channel.recv_exit_status()
        print("<<<", code)
        return code

    run("pm2 stop lastik-api")
    sftp = c.open_sftp()
    print("PUT clean db", CLEAN.stat().st_size)
    sftp.put(str(CLEAN), "/opt/rubberbazar/backend/prisma/prod.db")
    with sftp.file("/opt/rubberbazar/backend/upsert-admins.js", "w") as f:
        f.write(UPSERT)
    sftp.close()

    run("sqlite3 /opt/rubberbazar/backend/prisma/prod.db 'PRAGMA integrity_check; SELECT COUNT(*) FROM products;'")
    code = run(
        f"cd /opt/rubberbazar/backend && ADMIN_PASS='{ADMIN_PASSWORD}' node upsert-admins.js"
    )
    run("pm2 start lastik-api; sleep 3; curl -sS http://127.0.0.1:3001/api/health; echo")
    run(
        "curl -sS 'http://127.0.0.1:3001/api/products?limit=1' | python3 -c \"import sys,json; d=json.load(sys.stdin); print(d.keys()); print('total', d.get('total') or d.get('meta') or d.get('pagination')); print('first', (d.get('data') or d.get('items') or [None])[0] and (d.get('data') or d.get('items'))[0].get('name'))\""
    )
    c.close()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
