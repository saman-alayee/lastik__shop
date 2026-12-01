"""Deploy replaced Windforce MAX commercial tire image + recomposed cards."""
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
TGZ = ROOT / "deploy" / "release" / "windforce-max-cards.tgz"

FILES = [
    (
        ROOT / "backend/scripts/bump-windforce-max-cards.ts",
        "/opt/rubberbazar/backend/scripts/bump-windforce-max-cards.ts",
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
    wf = ROOT / "frontend/public/images/products/windforce"
    with tarfile.open(TGZ, "w:gz") as tar:
        tar.add(wf / "src-advanfors-max.jpg", arcname="images/products/windforce/src-advanfors-max.jpg")
        tar.add(wf / "cards", arcname="images/products/windforce/cards")
    print(f"TGZ {TGZ} size={TGZ.stat().st_size}")


def main() -> int:
    if not PASS:
        raise SystemExit("RUBBERBAZAR_PASS required")
    build_tarball()
    c = connect()
    sftp = c.open_sftp()
    sftp.put(str(TGZ), "/tmp/windforce-max-cards.tgz")
    for local, remote in FILES:
        print("PUT", local.name)
        sftp.put(str(local), remote)
    sftp.close()
    code = run(
        c,
        r"""
set -euo pipefail
tar -xzf /tmp/windforce-max-cards.tgz -C /opt/rubberbazar/frontend/public
rsync -a /opt/rubberbazar/frontend/public/images/products/windforce/ /var/www/rubberbazar/images/products/windforce/
chown -R www-data:www-data /var/www/rubberbazar/images/products/windforce
cd /opt/rubberbazar/backend
npx tsx scripts/bump-windforce-max-cards.ts
pm2 restart lastik-api --update-env
ls -la /var/www/rubberbazar/images/products/windforce/cards/WF-PDF-020-225-70R15C.jpg
echo WINDFORCE_MAX_OK
""",
        timeout=600,
    )
    c.close()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
