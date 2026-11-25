import os
import sys
import time

import paramiko

PASS = os.environ["RUBBERBAZAR_PASS"]


def main() -> int:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(
        "171.22.25.220",
        username="root",
        password=PASS,
        timeout=40,
        allow_agent=False,
        look_for_keys=False,
    )

    def run(cmd: str, timeout: int = 120) -> str:
        _i, o, e = c.exec_command(cmd, timeout=timeout, get_pty=True)
        out = o.read().decode("utf-8", "replace")
        err = e.read().decode("utf-8", "replace")
        sys.stdout.write(out)
        if err:
            sys.stderr.write(err)
        return out

    run("pm2 status; echo '---ERR---'; tail -n 80 /opt/rubberbazar/logs/api-error.log 2>/dev/null; tail -n 80 /opt/rubberbazar/backend/logs/api-error.log 2>/dev/null; echo '---OUT---'; tail -n 40 /opt/rubberbazar/logs/api-out.log 2>/dev/null; ls -la /opt/rubberbazar/backend/dist/index.js /opt/rubberbazar/backend/.env /opt/rubberbazar/backend/prisma/")
    run("cd /opt/rubberbazar/backend && node -e \"require('dotenv').config(); console.log('PORT', process.env.PORT, 'DB', process.env.DATABASE_URL);\" 2>&1 | head")
    # try start manually once
    run("cd /opt/rubberbazar/backend && timeout 8 node dist/index.js 2>&1 || true")
    c.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
