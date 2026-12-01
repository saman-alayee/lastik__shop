"""Deploy Windforce images + seed inventory on production."""
from __future__ import annotations

import os
import sys
import tarfile
import time
from pathlib import Path

import paramiko

ROOT = Path(__file__).resolve().parents[2]
HOST = os.environ.get("RUBBERBAZAR_HOST", "171.22.25.220")
USER = os.environ.get("RUBBERBAZAR_USER", "root")
PASS = os.environ.get("RUBBERBAZAR_PASS", "")

TGZ = ROOT / "deploy" / "release" / "windforce-assets.tgz"


def connect() -> paramiko.SSHClient:
    last_err: Exception | None = None
    for attempt in range(1, 6):
        c = paramiko.SSHClient()
        c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        try:
            c.connect(
                HOST,
                username=USER,
                password=PASS,
                timeout=60,
                banner_timeout=90,
                auth_timeout=60,
                allow_agent=False,
                look_for_keys=False,
            )
            t = c.get_transport()
            if t:
                t.set_keepalive(20)
            return c
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            print(f"connect attempt {attempt} failed: {exc}")
            try:
                c.close()
            except Exception:
                pass
            time.sleep(2 * attempt)
    raise SystemExit(f"SSH failed: {last_err}")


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
    if err.strip():
        sys.stderr.write(err)
    print(f"<<< exit {code}")
    return code


def build_tarball() -> None:
    TGZ.parent.mkdir(parents=True, exist_ok=True)
    if TGZ.exists():
        TGZ.unlink()
    with tarfile.open(TGZ, "w:gz") as tar:
        tar.add(
            ROOT / "frontend/public/images/products/windforce",
            arcname="images/products/windforce",
        )
        tar.add(
            ROOT / "frontend/public/images/brands/windforce-transparent.png",
            arcname="images/brands/windforce-transparent.png",
        )
        tar.add(
            ROOT / "backend/prisma/data/windforce-zino-inventory.json",
            arcname="backend/prisma/data/windforce-zino-inventory.json",
        )
        tar.add(
            ROOT / "backend/prisma/data/windforce-pdf-catalog-2026.json",
            arcname="backend/prisma/data/windforce-pdf-catalog-2026.json",
        )
        tar.add(
            ROOT / "backend/prisma/seed-windforce-inventory.ts",
            arcname="backend/prisma/seed-windforce-inventory.ts",
        )
        tar.add(
            ROOT / "backend/prisma/seed-windforce-pdf-catalog.ts",
            arcname="backend/prisma/seed-windforce-pdf-catalog.ts",
        )
        tar.add(
            ROOT / "backend/scripts/compose-windforce-card-images.py",
            arcname="backend/scripts/compose-windforce-card-images.py",
        )
    print("tarball", TGZ, TGZ.stat().st_size)


def main() -> int:
    if not PASS:
        raise SystemExit("RUBBERBAZAR_PASS required")
    build_tarball()
    c = connect()
    try:
        sftp = c.open_sftp()
        print("PUT tarball")
        sftp.put(str(TGZ), "/tmp/windforce-assets.tgz")
        sftp.close()

        return run(
            c,
            r"""
set -euo pipefail
export NUXT_TELEMETRY_DISABLED=1
mkdir -p /opt/rubberbazar/frontend/public /opt/rubberbazar/backend/prisma/data
tar -xzf /tmp/windforce-assets.tgz -C /opt/rubberbazar/frontend/public images
tar -xzf /tmp/windforce-assets.tgz -C /opt/rubberbazar backend/prisma/data/windforce-zino-inventory.json backend/prisma/data/windforce-pdf-catalog-2026.json backend/prisma/seed-windforce-inventory.ts backend/prisma/seed-windforce-pdf-catalog.ts backend/scripts/compose-windforce-card-images.py
# also expose static images on nginx www
mkdir -p /var/www/rubberbazar/images/products /var/www/rubberbazar/images/brands
rsync -a /opt/rubberbazar/frontend/public/images/products/windforce/ /var/www/rubberbazar/images/products/windforce/
rsync -a /opt/rubberbazar/frontend/public/images/brands/windforce-transparent.png /var/www/rubberbazar/images/brands/
chown -R www-data:www-data /var/www/rubberbazar/images/products/windforce /var/www/rubberbazar/images/brands/windforce-transparent.png

cd /opt/rubberbazar/backend
npx tsx prisma/seed-windforce-inventory.ts
npx tsx prisma/seed-windforce-pdf-catalog.ts
pm2 restart lastik-api --update-env
sleep 2
curl -sS 'http://127.0.0.1:3001/api/products?limit=5&brand=%D9%88%DB%8C%D9%86%D8%AF%D9%81%D9%88%D8%B1%D8%B3' | head -c 600 || true
echo
curl -sS 'http://127.0.0.1:3001/api/categories' | python3 -c "import sys,json; d=json.load(sys.stdin); items=d.get('data') or d.get('items') or d; print([(x.get('slug'), x.get('name'), x.get('showOnHome'), x.get('isActive')) for x in items if isinstance(x, dict)])"
echo WINDFORCE_DEPLOY_OK
""",
            timeout=1200,
        )
    finally:
        c.close()


if __name__ == "__main__":
    raise SystemExit(main())
