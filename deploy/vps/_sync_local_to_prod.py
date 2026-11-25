"""Copy local SQLite DB to production and upsert admin accounts."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import paramiko

PASS = os.environ["RUBBERBAZAR_PASS"]
ROOT = Path(__file__).resolve().parents[2]
LOCAL_DB = ROOT / "backend" / "prisma" / "dev.db"
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]


def main() -> int:
    if not LOCAL_DB.exists():
        print("local db missing", LOCAL_DB)
        return 1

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
        print(">>>", cmd[:140])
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

    # stop API while swapping DB
    run("pm2 stop lastik-api")
    run(
        "cp -a /opt/rubberbazar/backend/prisma/prod.db /opt/rubberbazar/backend/prisma/prod.db.bak.$(date +%s) 2>/dev/null || true"
    )

    sftp = c.open_sftp()
    remote_db = "/opt/rubberbazar/backend/prisma/prod.db"
    print(f"PUT {LOCAL_DB} -> {remote_db} ({LOCAL_DB.stat().st_size} bytes)")
    sftp.put(str(LOCAL_DB), remote_db)

    # ensure product card images exist on www (from frontend public)
    local_cards = ROOT / "frontend" / "public" / "images" / "products" / "nexen" / "cards"
    if local_cards.exists():
        # tar locally small cards folder if needed — usually already in /var/www from build
        run("mkdir -p /var/www/rubberbazar/images/products/nexen/cards")
        # upload a tarball of cards for safety
        cards_tgz = ROOT / "deploy" / "release" / "nexen-cards.tgz"
        import tarfile

        with tarfile.open(cards_tgz, "w:gz") as tar:
            tar.add(local_cards, arcname="cards")
        print("PUT cards tarball", cards_tgz.stat().st_size)
        sftp.put(str(cards_tgz), "/tmp/nexen-cards.tgz")
        run(
            "mkdir -p /var/www/rubberbazar/images/products/nexen && tar -xzf /tmp/nexen-cards.tgz -C /var/www/rubberbazar/images/products/nexen && ls /var/www/rubberbazar/images/products/nexen/cards | wc -l"
        )

    # remote admin upsert script
    upsert = r'''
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
    console.log('ADMIN_OK', u.phone, u.firstName, u.lastName, u.role);
  }
  // deactivate leftover demo admin if present
  const demo = await prisma.user.findUnique({ where: { phone: '09120000000' } });
  if (demo) {
    await prisma.user.update({
      where: { phone: '09120000000' },
      data: { isActive: false, role: 'CUSTOMER' },
    });
    console.log('DEMO_DISABLED 09120000000');
  }
  const products = await prisma.product.count();
  const categories = await prisma.category.count();
  const users = await prisma.user.findMany({
    where: { role: 'ADMIN' },
    select: { phone: true, firstName: true, lastName: true, isActive: true },
  });
  console.log('COUNTS', { products, categories, admins: users });
  await prisma.$disconnect();
})().catch((e) => { console.error(e); process.exit(1); });
'''
    remote_js = "/tmp/upsert-admins.js"
    with sftp.file(remote_js, "w") as f:
        f.write(upsert)
    sftp.close()

    # DATABASE_URL for prisma from backend cwd uses file:./prod.db -> prisma/prod.db relative to schema
    code = run(
        f"cd /opt/rubberbazar/backend && ADMIN_PASS={ADMIN_PASSWORD!r} node {remote_js}".replace(
            f"ADMIN_PASS={ADMIN_PASSWORD!r}",
            f"ADMIN_PASS='{ADMIN_PASSWORD}'",
        )
    )
    if code != 0:
        # password may contain ! — already single-quoted
        c.close()
        return code

    run("pm2 start lastik-api || (cd /opt/rubberbazar && pm2 start ecosystem.config.cjs)")
    run("sleep 2; curl -sS http://127.0.0.1:3001/api/health; echo; curl -sS 'http://127.0.0.1:3001/api/products?limit=1' | head -c 400; echo")
    c.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
