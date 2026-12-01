"""Deploy unique foreign car images + DB remapping."""
from __future__ import annotations

import os
import sys
import tarfile
from pathlib import Path

import paramiko

ROOT = Path(__file__).resolve().parents[2]
HOST = os.environ.get("RUBBERBAZAR_HOST", "171.22.25.220")
USER = os.environ.get("RUBBERBAZAR_USER", "root")
PASS = os.environ.get("RUBBERBAZAR_PASS", "")
TGZ = ROOT / "deploy" / "release" / "foreign-car-images.tgz"

FILES = [
    (
        ROOT / "backend/scripts/update-vehicle-images.ts",
        "/opt/rubberbazar/backend/scripts/update-vehicle-images.ts",
    ),
]

FOREIGN = [
    "cerato.png",
    "optima.png",
    "tucson.png",
    "sorento.png",
    "camry.png",
    "rav4.png",
    "hilux.png",
    "land-cruiser.png",
    "captur.png",
    "koleos.png",
    "talisman.png",
    "x22.png",
    "arizo6.png",
    "tiggo7.png",
    "jac-j5.png",
    "jac-s3.png",
    "kmc-k7.png",
    # also refresh previously shared ones
    "elantra.png",
    "sportage.png",
    "santafe.png",
    "corolla.png",
    "prado.png",
    "megan.png",
    "tiggo8.png",
    "x33.png",
    "jac-s5.png",
    "lamari-eama.png",
]


def connect() -> paramiko.SSHClient:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username=USER, password=PASS, timeout=60, allow_agent=False, look_for_keys=False)
    t = c.get_transport()
    if t:
        t.set_keepalive(20)
    return c


def run(c: paramiko.SSHClient, cmd: str, timeout: int = 600) -> int:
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
    cars = ROOT / "frontend/public/images/cars"
    with tarfile.open(TGZ, "w:gz") as tar:
        for name in FOREIGN:
            p = cars / name
            if not p.exists():
                raise SystemExit(f"missing {p}")
            tar.add(p, arcname=f"images/cars/{name}")
    print(f"TGZ {TGZ} size={TGZ.stat().st_size}")


def main() -> int:
    if not PASS:
        raise SystemExit("RUBBERBAZAR_PASS required")
    build_tarball()
    c = connect()
    sftp = c.open_sftp()
    sftp.put(str(TGZ), "/tmp/foreign-car-images.tgz")
    for local, remote in FILES:
        print(f"PUT {local.name}")
        sftp.put(str(local), remote)
    sftp.close()
    code = run(
        c,
        r"""
set -euo pipefail
tar -xzf /tmp/foreign-car-images.tgz -C /opt/rubberbazar/frontend/public
rsync -a /opt/rubberbazar/frontend/public/images/cars/ /var/www/rubberbazar/images/cars/
chown -R www-data:www-data /var/www/rubberbazar/images/cars
cd /opt/rubberbazar/backend
npx tsx scripts/update-vehicle-images.ts
pm2 restart lastik-api --update-env
ls /var/www/rubberbazar/images/cars | egrep 'cerato|tucson|camry|hilux|captur|x22|tiggo7|kmc-k7|sorento|talisman' 
echo FOREIGN_CARS_OK
""",
        timeout=600,
    )
    c.close()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
