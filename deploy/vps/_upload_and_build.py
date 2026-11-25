import os
import sys
import time
from pathlib import Path

import paramiko

HOST = "171.22.25.220"
USER = "root"
PASS = os.environ["RUBBERBAZAR_PASS"]
ROOT = Path(__file__).resolve().parents[2]


def connect():
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username=USER, password=PASS, timeout=40, allow_agent=False, look_for_keys=False)
    return c


def run(c: paramiko.SSHClient, cmd: str, timeout: int = 900) -> int:
    print(f"\n>>> {cmd[:120]}...")
    stdin, stdout, stderr = c.exec_command(cmd, timeout=timeout, get_pty=True)
    # stream output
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
    c = connect()
    run(c, "pkill -9 -f 'npm ci|nuxi|nuxt prepare' 2>/dev/null || true; echo CLEANED; free -h")

    sftp = c.open_sftp()
    files = [
        (ROOT / "deploy/vps/remote-build-frontend.sh", "/tmp/remote-build-frontend.sh"),
        (ROOT / "deploy/vps/remote-finish.sh", "/tmp/remote-finish.sh"),
        (ROOT / "deploy/vps/nginx-rubberbazar-http.conf", "/tmp/nginx-rubberbazar-http.conf"),
        (ROOT / "deploy/vps/nginx-rubberbazar.conf", "/tmp/nginx-rubberbazar.conf"),
    ]
    for local, remote in files:
        print(f"PUT {local.name} -> {remote}")
        sftp.put(str(local), remote)
    sftp.close()

    run(c, "chmod +x /tmp/remote-build-frontend.sh /tmp/remote-finish.sh")
    code = run(c, "bash /tmp/remote-build-frontend.sh", timeout=1200)
    if code != 0:
        c.close()
        return code
    code = run(c, "bash /tmp/remote-finish.sh", timeout=300)
    c.close()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
