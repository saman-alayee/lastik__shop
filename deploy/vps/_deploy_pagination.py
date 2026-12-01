"""Deploy pagination backend + frontend updates."""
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
    (ROOT / "backend/src/utils/pagination.ts", "/opt/rubberbazar/backend/src/utils/pagination.ts"),
    (ROOT / "backend/src/services/vehicle.service.ts", "/opt/rubberbazar/backend/src/services/vehicle.service.ts"),
    (ROOT / "backend/src/services/favorite.service.ts", "/opt/rubberbazar/backend/src/services/favorite.service.ts"),
    (ROOT / "backend/src/routes/vehicle.routes.ts", "/opt/rubberbazar/backend/src/routes/vehicle.routes.ts"),
    (ROOT / "backend/src/routes/favorite.routes.ts", "/opt/rubberbazar/backend/src/routes/favorite.routes.ts"),
    (ROOT / "backend/src/routes/admin.routes.ts", "/opt/rubberbazar/backend/src/routes/admin.routes.ts"),
    (ROOT / "frontend/components/AppPagination.vue", "/opt/rubberbazar/frontend/components/AppPagination.vue"),
    (ROOT / "frontend/pages/admin/tire-sizes/index.vue", "/opt/rubberbazar/frontend/pages/admin/tire-sizes/index.vue"),
    (ROOT / "frontend/pages/admin/vehicles/index.vue", "/opt/rubberbazar/frontend/pages/admin/vehicles/index.vue"),
    (ROOT / "frontend/pages/cars/index.vue", "/opt/rubberbazar/frontend/pages/cars/index.vue"),
    (ROOT / "frontend/pages/profile/favorites.vue", "/opt/rubberbazar/frontend/pages/profile/favorites.vue"),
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


def main() -> int:
    if not PASS:
        raise SystemExit("RUBBERBAZAR_PASS required")
    for attempt in range(1, 4):
        try:
            c = connect()
            sftp = c.open_sftp()
            for local, remote in FILES:
                print(f"PUT {local.name}")
                sftp.put(str(local), remote)
            sftp.close()
            code = run(
                c,
                r"""
set -euo pipefail
export NUXT_TELEMETRY_DISABLED=1
cd /opt/rubberbazar/backend
npm run build
pm2 restart lastik-api --update-env
sleep 2
curl -sS 'http://127.0.0.1:3001/api/vehicles/models?page=1&limit=6' -o /tmp/models.json
python3 - <<'PY'
import json
d=json.load(open('/tmp/models.json'))
data=d.get('data') or {}
assert 'models' in data and 'pagination' in data, data
print('MODELS', len(data['models']), data['pagination'])
PY
cd /opt/rubberbazar/frontend
npm run generate
rsync -a --delete .output/public/ /var/www/rubberbazar/
# keep product/car images that live outside generate output
rsync -a /opt/rubberbazar/frontend/public/images/ /var/www/rubberbazar/images/ || true
chown -R www-data:www-data /var/www/rubberbazar
echo PAGINATION_OK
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
