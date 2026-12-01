"""Deploy car photos + tire brand logos and rebuild frontend."""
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
TGZ = ROOT / "deploy" / "release" / "car-brand-assets.tgz"

FILES = [
    (
        ROOT / "frontend/constants/brandLogos.ts",
        "/opt/rubberbazar/frontend/constants/brandLogos.ts",
    ),
    (
        ROOT / "backend/scripts/update-vehicle-images.ts",
        "/opt/rubberbazar/backend/scripts/update-vehicle-images.ts",
    ),
    (
        ROOT / "backend/prisma/data/vehicle-fitments-iran.json",
        "/opt/rubberbazar/backend/prisma/data/vehicle-fitments-iran.json",
    ),
    (
        ROOT / "backend/prisma/seed-vehicle-fitments.ts",
        "/opt/rubberbazar/backend/prisma/seed-vehicle-fitments.ts",
    ),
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
    print(f"\n>>> {cmd[:160].replace(chr(10), ' ')}...")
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


def build_tarball() -> None:
    TGZ.parent.mkdir(parents=True, exist_ok=True)
    if TGZ.exists():
        TGZ.unlink()
    with tarfile.open(TGZ, "w:gz") as tar:
        tar.add(ROOT / "frontend/public/images/cars", arcname="images/cars")
        tar.add(
            ROOT / "frontend/public/images/brands/nexen-transparent.png",
            arcname="images/brands/nexen-transparent.png",
        )
        tar.add(
            ROOT / "frontend/public/images/brands/windforce-transparent.png",
            arcname="images/brands/windforce-transparent.png",
        )
        for name in [
            "yazd-transparent.png",
            "kumho-transparent.png",
            "iran-tire-transparent.png",
            "kavir-transparent.png",
            "hankook-transparent.png",
        ]:
            p = ROOT / "frontend/public/images/brands" / name
            if p.exists():
                tar.add(p, arcname=f"images/brands/{name}")
    print(f"TGZ {TGZ} size={TGZ.stat().st_size}")


def main() -> int:
    if not PASS:
        raise SystemExit("RUBBERBAZAR_PASS required")
    build_tarball()
    for attempt in range(1, 4):
        try:
            c = connect()
            sftp = c.open_sftp()
            remote_tgz = "/tmp/car-brand-assets.tgz"
            print(f"PUT {TGZ.name}")
            sftp.put(str(TGZ), remote_tgz)
            for local, remote in FILES:
                print(f"PUT {local.name}")
                sftp.put(str(local), remote)
            sftp.close()
            code = run(
                c,
                r"""
set -euo pipefail
export NUXT_TELEMETRY_DISABLED=1
mkdir -p /opt/rubberbazar/frontend/public/images /var/www/rubberbazar/images
tar -xzf /tmp/car-brand-assets.tgz -C /opt/rubberbazar/frontend/public
rsync -a /opt/rubberbazar/frontend/public/images/cars/ /var/www/rubberbazar/images/cars/
rsync -a /opt/rubberbazar/frontend/public/images/brands/ /var/www/rubberbazar/images/brands/
chown -R www-data:www-data /var/www/rubberbazar/images/cars /var/www/rubberbazar/images/brands
cd /opt/rubberbazar/backend
npx tsx scripts/update-vehicle-images.ts
pm2 restart lastik-api --update-env
cd /opt/rubberbazar/frontend
npm run generate
rsync -a --delete .output/public/ /var/www/rubberbazar/
rsync -a /opt/rubberbazar/frontend/public/images/cars/ /var/www/rubberbazar/images/cars/
rsync -a /opt/rubberbazar/frontend/public/images/brands/ /var/www/rubberbazar/images/brands/
chown -R www-data:www-data /var/www/rubberbazar
ls /var/www/rubberbazar/images/cars | wc -l
ls /var/www/rubberbazar/images/brands | head
grep -R -l 'ویندفورس' /var/www/rubberbazar/_nuxt | head -3 || true
echo CAR_BRAND_ASSETS_OK
""",
                timeout=1800,
            )
            c.close()
            return code
        except Exception as exc:  # noqa: BLE001
            print(f"attempt {attempt} failed: {exc}")
            time.sleep(3)
    raise SystemExit("deploy failed")


if __name__ == "__main__":
    raise SystemExit(main())
