"""Upload Enamad footer changes, rebuild frontend, restore normal <title>."""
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
        ROOT / "frontend/constants/site.ts",
        "/opt/rubberbazar/frontend/constants/site.ts",
    ),
    (
        ROOT / "frontend/components/AppFooter.vue",
        "/opt/rubberbazar/frontend/components/AppFooter.vue",
    ),
    (
        ROOT / "frontend/pages/contact.vue",
        "/opt/rubberbazar/frontend/pages/contact.vue",
    ),
]


def connect() -> paramiko.SSHClient:
    if not PASS:
        raise SystemExit("RUBBERBAZAR_PASS required")
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(
        HOST,
        username=USER,
        password=PASS,
        timeout=60,
        banner_timeout=60,
        auth_timeout=60,
        allow_agent=False,
        look_for_keys=False,
    )
    transport = c.get_transport()
    if transport:
        transport.set_keepalive(20)
    return c


def run(c: paramiko.SSHClient, cmd: str, timeout: int = 1200) -> int:
    print(f"\n>>> {cmd[:140].replace(chr(10), ' ')}...")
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
    last_err: Exception | None = None
    for attempt in range(1, 4):
        try:
            c = connect()
            sftp = c.open_sftp()
            for local, remote in FILES:
                print(f"PUT {local} -> {remote}")
                sftp.put(str(local), remote)
            sftp.close()

            code = run(
                c,
                r"""
set -euo pipefail
export NUXT_TELEMETRY_DISABLED=1
cd /opt/rubberbazar/frontend
npm run generate
rsync -a --delete .output/public/ /var/www/rubberbazar/
chown -R www-data:www-data /var/www/rubberbazar
python3 - <<'PY'
from pathlib import Path
import re
p = Path('/var/www/rubberbazar/index.html')
t = p.read_text(encoding='utf-8')
nt = re.sub(r'<title>[^<]*</title>', '<title>لاستیک بازار</title>', t, count=1)
p.write_text(nt, encoding='utf-8')
print(re.search(r'<title>[^<]*</title>', nt).group(0))
PY
grep -R -l 'OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L' /var/www/rubberbazar/_nuxt 2>/dev/null | head -5 || true
echo ENAMAD_FOOTER_DEPLOY_OK
""",
                timeout=1200,
            )
            c.close()
            return code
        except Exception as e:
            last_err = e
            print(f"attempt {attempt} failed: {e}")
            time.sleep(3)
    raise SystemExit(f"deploy failed: {last_err}")


if __name__ == "__main__":
    raise SystemExit(main())
