import os
import sys
from pathlib import Path

import paramiko

PASS = os.environ["RUBBERBAZAR_PASS"]
ROOT = Path(__file__).resolve().parents[2]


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
    sftp = c.open_sftp()
    sftp.put(str(ROOT / "backend/src/index.ts"), "/opt/rubberbazar/backend/src/index.ts")
    sftp.close()

    def run(cmd: str, timeout: int = 300) -> int:
        print(">>>", cmd[:120])
        _i, o, e = c.exec_command(cmd, timeout=timeout, get_pty=True)
        while True:
            line = o.readline()
            if not line:
                break
            sys.stdout.write(line)
            sys.stdout.flush()
        code = o.channel.recv_exit_status()
        print("<<<", code)
        return code

    run("cd /opt/rubberbazar/backend && npm run build")
    run("pm2 delete lastik-api; cd /opt/rubberbazar && pm2 start ecosystem.config.cjs && pm2 save")
    run("sleep 2; curl -sS http://127.0.0.1:3001/api/health; echo; curl -sS -o /dev/null -w 'home:%{http_code} api_proxy:%{http_code}\\n' http://127.0.0.1/ http://127.0.0.1/api/health; pm2 status")
    # seed products if empty
    run("cd /opt/rubberbazar/backend && npx tsx prisma/seed.ts 2>&1 | tail -40")
    c.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
