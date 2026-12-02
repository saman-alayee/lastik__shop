"""Deploy fixed footer social logos to VPS."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import paramiko

ROOT = Path(__file__).resolve().parents[2]
HOST = os.environ.get("RUBBERBAZAR_HOST", "171.22.25.220")
USER = os.environ.get("RUBBERBAZAR_USER", "root")
PASS = os.environ.get("RUBBERBAZAR_PASS", "")

FILES = [
    (ROOT / "frontend/components/AppFooter.vue", "/opt/rubberbazar/frontend/components/AppFooter.vue"),
    (ROOT / "frontend/public/images/social/whatsapp.svg", "/opt/rubberbazar/frontend/public/images/social/whatsapp.svg"),
    (ROOT / "frontend/public/images/social/telegram.svg", "/opt/rubberbazar/frontend/public/images/social/telegram.svg"),
    (ROOT / "frontend/public/images/social/bale.png", "/opt/rubberbazar/frontend/public/images/social/bale.png"),
    (ROOT / "frontend/public/images/social/rubika.png", "/opt/rubberbazar/frontend/public/images/social/rubika.png"),
    (ROOT / "frontend/public/images/social/soroush.png", "/opt/rubberbazar/frontend/public/images/social/soroush.png"),
]


def main() -> int:
    if not PASS:
        raise SystemExit("RUBBERBAZAR_PASS required")
    for local, _ in FILES:
        if not local.exists():
            raise SystemExit(f"missing {local}")

    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username=USER, password=PASS, timeout=60, allow_agent=False, look_for_keys=False)
    sftp = c.open_sftp()
    try:
        sftp.mkdir("/opt/rubberbazar/frontend/public/images/social")
    except OSError:
        pass
    for local, remote in FILES:
        print(f"PUT {local.name}")
        sftp.put(str(local), remote)
    sftp.close()

    cmd = r"""
set -euo pipefail
export NUXT_TELEMETRY_DISABLED=1
mkdir -p /var/www/rubberbazar/images/social
cp -f /opt/rubberbazar/frontend/public/images/social/whatsapp.svg /var/www/rubberbazar/images/social/
cp -f /opt/rubberbazar/frontend/public/images/social/telegram.svg /var/www/rubberbazar/images/social/
cp -f /opt/rubberbazar/frontend/public/images/social/bale.png /var/www/rubberbazar/images/social/
cp -f /opt/rubberbazar/frontend/public/images/social/rubika.png /var/www/rubberbazar/images/social/
cp -f /opt/rubberbazar/frontend/public/images/social/soroush.png /var/www/rubberbazar/images/social/
cd /opt/rubberbazar/frontend
npm run generate
rsync -a --delete .output/public/ /var/www/rubberbazar/
# keep social copies after rsync too
ls -la /var/www/rubberbazar/images/social/
nginx -t && systemctl reload nginx
echo SOCIAL_DEPLOY_OK
"""
    _i, o, e = c.exec_command(cmd, timeout=2400, get_pty=True)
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
