"""Replace Saipa Shahin catalog image on production."""
from __future__ import annotations

import os
import sys

import paramiko

HOST = os.environ.get("RUBBERBAZAR_HOST", "171.22.25.220")
USER = os.environ.get("RUBBERBAZAR_USER", "root")
PASS = os.environ.get("RUBBERBAZAR_PASS", "")
LOCAL = os.path.join(
    os.path.dirname(__file__),
    "..",
    "..",
    "frontend",
    "public",
    "images",
    "cars",
    "shahin.png",
)


def main() -> int:
    if not PASS:
        raise SystemExit("RUBBERBAZAR_PASS required")
    local = os.path.abspath(LOCAL)
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username=USER, password=PASS, timeout=60, allow_agent=False, look_for_keys=False)
    sftp = c.open_sftp()
    for remote in (
        "/opt/rubberbazar/frontend/public/images/cars/shahin.png",
        "/var/www/rubberbazar/images/cars/shahin.png",
    ):
        print("PUT", remote)
        sftp.put(local, remote)
    sftp.close()

    remote_js = r"""
const { PrismaClient } = require('@prisma/client');
(async () => {
  const p = new PrismaClient();
  const r = await p.vehicleModel.updateMany({
    where: { slug: 'shahin' },
    data: { image: '/images/cars/shahin.png?v=3' },
  });
  console.log('upd', r.count);
  await p.$disconnect();
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
"""
    sftp = c.open_sftp()
    with sftp.file("/tmp/upd-shahin.js", "w") as f:
        f.write(remote_js)
    sftp.close()

    cmd = "cd /opt/rubberbazar/backend && node -e \"const {PrismaClient}=require('@prisma/client');(async()=>{const p=new PrismaClient();const r=await p.vehicleModel.updateMany({where:{slug:'shahin'},data:{image:'/images/cars/shahin.png?v=3'}});console.log('upd',r.count);await p.\\$disconnect();})()\" && chown www-data:www-data /var/www/rubberbazar/images/cars/shahin.png && ls -la /var/www/rubberbazar/images/cars/shahin.png"
    _i, o, e = c.exec_command(cmd, timeout=60, get_pty=True)
    sys.stdout.write(o.read().decode("utf-8", "replace"))
    sys.stderr.write(e.read().decode("utf-8", "replace"))
    code = o.channel.recv_exit_status()
    c.close()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
