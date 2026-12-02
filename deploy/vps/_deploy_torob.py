"""Deploy Torob API v3 + XML feed + nginx routes."""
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
    (ROOT / "backend/package.json", "/opt/rubberbazar/backend/package.json"),
    (ROOT / "backend/package-lock.json", "/opt/rubberbazar/backend/package-lock.json"),
    (ROOT / "backend/src/index.ts", "/opt/rubberbazar/backend/src/index.ts"),
    (ROOT / "backend/src/middleware/torobAuth.ts", "/opt/rubberbazar/backend/src/middleware/torobAuth.ts"),
    (ROOT / "backend/src/services/torob.service.ts", "/opt/rubberbazar/backend/src/services/torob.service.ts"),
    (ROOT / "backend/src/routes/torob.routes.ts", "/opt/rubberbazar/backend/src/routes/torob.routes.ts"),
    (ROOT / "backend/src/routes/torob-feed.routes.ts", "/opt/rubberbazar/backend/src/routes/torob-feed.routes.ts"),
    (ROOT / "deploy/vps/nginx-rubberbazar.conf", "/etc/nginx/sites-available/rubberbazar.conf"),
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
    if err:
        sys.stderr.write(err)
    print(f"<<< exit {code}")
    return code


def main() -> int:
    if not PASS:
        raise SystemExit("RUBBERBAZAR_PASS required")
    for local, _remote in FILES:
        if not local.exists():
            raise SystemExit(f"missing {local}")

    c = connect()
    parents = sorted(
        {
            str(Path(remote).parent).replace("\\", "/")
            for _local, remote in FILES
        }
    )
    run(c, "mkdir -p " + " ".join(parents), timeout=30)
    sftp = c.open_sftp()
    for local, remote in FILES:
        print(f"PUT {local.name} -> {remote}")
        sftp.put(str(local), remote)
    sftp.close()

    code = run(
        c,
        r"""
set -euo pipefail
cd /opt/rubberbazar/backend
# ensure FRONTEND_URL for absolute product links
if ! grep -q '^FRONTEND_URL=' .env; then
  echo 'FRONTEND_URL=https://rubberbazar.com' >> .env
elif ! grep -q 'FRONTEND_URL=https://rubberbazar.com' .env; then
  sed -i 's|^FRONTEND_URL=.*|FRONTEND_URL=https://rubberbazar.com|' .env
fi
# Restore full node_modules (previous omit=dev broke typescript) then ensure jose
npm install
npm run build
pm2 restart lastik-api --update-env
ln -sfn /etc/nginx/sites-available/rubberbazar.conf /etc/nginx/sites-enabled/rubberbazar.conf || true
nginx -t
systemctl reload nginx
sleep 2
curl -sS -o /tmp/torob-feed.xml -w 'feed_http=%{http_code}\n' https://127.0.0.1/torob/feed.xml -H 'Host: rubberbazar.com' --resolve rubberbazar.com:443:127.0.0.1 -k
head -c 200 /tmp/torob-feed.xml; echo
curl -sS -o /tmp/torob-api.json -w 'api_http=%{http_code}\n' -X POST https://127.0.0.1/torob_api/v3/products -H 'Host: rubberbazar.com' --resolve rubberbazar.com:443:127.0.0.1 -k -H 'Content-Type: application/json' -d '{"page":1,"sort":"date_added_desc"}'
cat /tmp/torob-api.json; echo
echo TOROB_DEPLOY_OK
""",
        timeout=2400,
    )
    c.close()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
