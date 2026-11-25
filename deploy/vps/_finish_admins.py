import os
import sys

import paramiko

PASS = os.environ["RUBBERBAZAR_PASS"]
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
    console.log('ADMIN_OK', u.phone, u.firstName, u.lastName, u.role);
  }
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
    where: { role: 'ADMIN', isActive: true },
    select: { phone: true, firstName: true, lastName: true },
  });
  console.log(JSON.stringify({ products, categories, admins: users }));
  await prisma.$disconnect();
})().catch((e) => { console.error(e); process.exit(1); });
"""


def main() -> int:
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

    sftp = c.open_sftp()
    with sftp.file("/opt/rubberbazar/backend/upsert-admins.js", "w") as f:
        f.write(UPSERT)
    sftp.close()

    # update ADMIN_PHONES in env
    run(
        r"""python3 - <<'PY'
from pathlib import Path
p = Path('/opt/rubberbazar/backend/.env')
lines = []
for line in p.read_text().splitlines():
    if line.startswith('ADMIN_PHONE='):
        lines.append('ADMIN_PHONE=09051770091')
    elif line.startswith('ADMIN_PHONES='):
        lines.append('ADMIN_PHONES=09051770091,09121877325')
    elif line.startswith('MELIPAYAMAK_ADMIN_PHONES='):
        lines.append('MELIPAYAMAK_ADMIN_PHONES=09051770091,09121877325')
    else:
        lines.append(line)
p.write_text('\n'.join(lines) + '\n')
print('env phones updated')
PY"""
    )

    code = run(
        f"cd /opt/rubberbazar/backend && ADMIN_PASS='{ADMIN_PASSWORD}' node upsert-admins.js"
    )
    run("pm2 start lastik-api; sleep 2; pm2 status; curl -sS http://127.0.0.1:3001/api/health; echo")
    run(
        "curl -sS 'http://127.0.0.1:3001/api/products?limit=2' | python3 -c \"import sys,json; d=json.load(sys.stdin); print('products_total', d.get('meta',d.get('pagination',{})), 'sample', [(x.get('name')) for x in (d.get('data') or d.get('items') or [])[:2]])\""
    )
    c.close()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
