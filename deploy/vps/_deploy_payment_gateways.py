"""Deploy checkout payment gateway UI + logos."""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import paramiko

ROOT = Path(__file__).resolve().parents[2]
HOST = os.environ.get("RUBBERBAZAR_HOST", "171.22.25.220")
USER = os.environ.get("RUBBERBAZAR_USER", "root")
PASS = os.environ.get("RUBBERBAZAR_PASS", "")

FILES = [
    (
        ROOT / "frontend/pages/checkout/index.vue",
        "/opt/rubberbazar/frontend/pages/checkout/index.vue",
    ),
    (
        ROOT / "frontend/public/images/payment/zibal.svg",
        "/opt/rubberbazar/frontend/public/images/payment/zibal.svg",
    ),
    (
        ROOT / "frontend/public/images/payment/zarinpal.png",
        "/opt/rubberbazar/frontend/public/images/payment/zarinpal.png",
    ),
    (
        ROOT / "frontend/public/images/payment/zarinpal.svg",
        "/opt/rubberbazar/frontend/public/images/payment/zarinpal.svg",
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


def run(c: paramiko.SSHClient, cmd: str, timeout: int = 1200) -> int:
    print(f"\n>>> {cmd[:120].replace(chr(10), ' ')}...")
    stdin, stdout, stderr = c.exec_command(cmd, timeout=timeout, get_pty=True)
    while True:
        line = stdout.readline()
        if not line:
            break
        sys.stdout.write(line)
        sys.stdout.flush()
    code = stdout.channel.recv_exit_status()
    err = stderr.read().decode("utf-8", "replace")
    if err:
        sys.stderr.write(err)
    print(f"<<< exit {code}")
    return code


def main() -> int:
    if not PASS:
        raise SystemExit("RUBBERBAZAR_PASS required")
    for attempt in range(1, 4):
        try:
            c = connect()
            sftp = c.open_sftp()
            try:
                sftp.mkdir("/opt/rubberbazar/frontend/public/images/payment")
            except OSError:
                pass
            for local, remote in FILES:
                print(f"PUT {local} -> {remote}")
                sftp.put(str(local), remote)
            sftp.close()
            code = run(
                c,
                r"""
set -euo pipefail
export NUXT_TELEMETRY_DISABLED=1
mkdir -p /var/www/rubberbazar/images/payment
cp -f /opt/rubberbazar/frontend/public/images/payment/*.svg /var/www/rubberbazar/images/payment/
cd /opt/rubberbazar/frontend
npm run generate
rsync -a --delete .output/public/ /var/www/rubberbazar/
cp -f /opt/rubberbazar/frontend/public/images/payment/*.svg /var/www/rubberbazar/images/payment/
chown -R www-data:www-data /var/www/rubberbazar
ls -la /var/www/rubberbazar/images/payment/
grep -R -l 'checkout__gateway' /var/www/rubberbazar/_nuxt | head -3
echo PAYMENT_GATEWAYS_OK
""",
                timeout=1200,
            )
            c.close()
            return code
        except Exception as e:
            print(f"attempt {attempt} failed: {e}")
            time.sleep(3)
    raise SystemExit("deploy failed")


if __name__ == "__main__":
    raise SystemExit(main())
