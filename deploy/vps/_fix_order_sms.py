"""Fix post-purchase admin SMS: deploy zibal hook + ensure admin phone env."""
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

LOCAL_ZIBAL = ROOT / "backend/src/services/zibal.service.ts"
LOCAL_SMS = ROOT / "backend/src/services/sms.service.ts"
REMOTE_ZIBAL = "/opt/rubberbazar/backend/src/services/zibal.service.ts"
REMOTE_SMS = "/opt/rubberbazar/backend/src/services/sms.service.ts"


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
            transport = c.get_transport()
            if transport:
                transport.set_keepalive(20)
            return c
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            print(f"connect attempt {attempt} failed: {exc}")
            try:
                c.close()
            except Exception:
                pass
            time.sleep(2 * attempt)
    raise SystemExit(f"SSH connect failed: {last_err}")


def run(c: paramiko.SSHClient, cmd: str, timeout: int = 1200) -> int:
    print(f"\n>>> {cmd[:160].replace(chr(10), ' ')}...")
    _stdin, stdout, stderr = c.exec_command(cmd, timeout=timeout, get_pty=True)
    while True:
        line = stdout.readline()
        if not line:
            break
        sys.stdout.write(line)
        sys.stdout.flush()
    code = stdout.channel.recv_exit_status()
    err = stderr.read().decode("utf-8", "replace")
    if err.strip():
        sys.stderr.write(err)
    print(f"<<< exit {code}")
    return code


def main() -> int:
    if not PASS:
        raise SystemExit("RUBBERBAZAR_PASS required")
    if not LOCAL_ZIBAL.is_file() or not LOCAL_SMS.is_file():
        raise SystemExit("local source files missing")

    c = connect()
    try:
        sftp = c.open_sftp()
        print(f"PUT {LOCAL_ZIBAL} -> {REMOTE_ZIBAL}")
        sftp.put(str(LOCAL_ZIBAL), REMOTE_ZIBAL)
        print(f"PUT {LOCAL_SMS} -> {REMOTE_SMS}")
        sftp.put(str(LOCAL_SMS), REMOTE_SMS)
        sftp.close()

        code = run(
            c,
            r"""
set -euo pipefail
cd /opt/rubberbazar/backend

python3 - <<'PY'
from pathlib import Path
p = Path('.env')
text = p.read_text(encoding='utf-8')
lines = text.splitlines()
wanted = {
    'SMS_PROVIDER': 'melipayamak',
    'MELIPAYAMAK_ADMIN_BODY_ID': '590619',
    'MELIPAYAMAK_ADMIN_PHONES': '09051770091,09121877325',
    'ADMIN_PHONE': '09051770091',
    'ADMIN_PHONES': '09051770091,09121877325',
    'ORDER_FLOW': 'standard',
}
seen = set()
out = []
for line in lines:
    if not line or line.lstrip().startswith('#') or '=' not in line:
        out.append(line)
        continue
    key = line.split('=', 1)[0].strip()
    if key in wanted:
        out.append(f'{key}={wanted[key]}')
        seen.add(key)
    else:
        out.append(line)
for key, value in wanted.items():
    if key not in seen:
        out.append(f'{key}={value}')
p.write_text('\n'.join(out) + '\n', encoding='utf-8')
print('ENV_UPDATED')
for key in wanted:
    for line in out:
        if line.startswith(key + '='):
            print(line)
            break
PY

npm run build
pm2 restart lastik-api --update-env
sleep 3
curl -sS http://127.0.0.1:3001/api/health || true
echo

node <<'NODE'
require('dotenv').config();
const { config } = require('./dist/config');
const fs = require('fs');
const zibal = fs.readFileSync('./src/services/zibal.service.ts', 'utf8');
const hasHook = zibal.includes('sendPaidOrderNotices');
const merged = Array.from(new Set([
  ...config.sms.melipayamak.adminPhones,
  ...config.adminPhones,
])).filter((p) => p && p !== '09120000000');
console.log(JSON.stringify({
  ok: hasHook && config.sms.provider === 'melipayamak' && config.orderFlow === 'standard',
  hasPaidOrderSmsHook: hasHook,
  provider: config.sms.provider,
  orderFlow: config.orderFlow,
  adminBodyId: config.sms.melipayamak.adminBodyId,
  meliAdminPhones: config.sms.melipayamak.adminPhones,
  adminPhones: config.adminPhones,
  smsTargetsAfterPurchase: merged,
}, null, 2));
NODE
""",
            timeout=900,
        )
        return code
    finally:
        c.close()


if __name__ == "__main__":
    raise SystemExit(main())
