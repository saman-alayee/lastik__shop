"""Upload 0-star enamad.png + footer CSS cache-bust, rebuild frontend."""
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
    (ROOT / "frontend/public/enamad.png", "/opt/rubberbazar/frontend/public/enamad.png"),
    (ROOT / "frontend/public/enamad-0star.png", "/opt/rubberbazar/frontend/public/enamad-0star.png"),
    (ROOT / "frontend/public/enamad.png", "/var/www/rubberbazar/enamad.png"),
    (ROOT / "frontend/public/enamad-0star.png", "/var/www/rubberbazar/enamad-0star.png"),
    (ROOT / "frontend/components/AppFooter.vue", "/opt/rubberbazar/frontend/components/AppFooter.vue"),
    (ROOT / "frontend/constants/site.ts", "/opt/rubberbazar/frontend/constants/site.ts"),
    (ROOT / "frontend/pages/contact.vue", "/opt/rubberbazar/frontend/pages/contact.vue"),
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
            for local, remote in FILES:
                if not local.exists():
                    print("skip missing", local)
                    continue
                print(f"PUT {local.name} -> {remote}")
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
# ensure 0-star badge remains after rsync
cp -f /opt/rubberbazar/frontend/public/enamad.png /var/www/rubberbazar/enamad.png
cp -f /opt/rubberbazar/frontend/public/enamad-0star.png /var/www/rubberbazar/enamad-0star.png 2>/dev/null || true
chown -R www-data:www-data /var/www/rubberbazar
python3 - <<'PY'
from pathlib import Path
import re
p=Path('/var/www/rubberbazar/index.html')
t=p.read_text('utf-8')
nt=re.sub(r'<title>[^<]*</title>','<title>لاستیک بازار</title>',t,count=1)
p.write_text(nt,'utf-8')
print(re.search(r'<title>[^<]*</title>', nt).group(0))
PY
ls -la /var/www/rubberbazar/enamad.png
file /var/www/rubberbazar/enamad.png
echo ENAMAD_0STAR_OK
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
