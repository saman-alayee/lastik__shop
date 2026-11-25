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

    def run(cmd: str, timeout: int = 1200) -> int:
        print(f"\n>>> {cmd[:100]}")
        _stdin, stdout, stderr = c.exec_command(cmd, timeout=timeout, get_pty=True)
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
        print(f"<<< {code}")
        return code

    run("pkill -9 -f remote-build-frontend; pkill -9 -f nuxi; pkill -9 -f 'nuxt prepare'; pkill -9 -f 'npm ci'; echo CLEAN; free -h")

    sftp = c.open_sftp()
    sftp.put(str(ROOT / "deploy/vps/remote-build-frontend.sh"), "/tmp/remote-build-frontend.sh")
    sftp.put(str(ROOT / "deploy/vps/remote-finish.sh"), "/tmp/remote-finish.sh")
    sftp.close()

    run("chmod +x /tmp/remote-build-frontend.sh /tmp/remote-finish.sh")
    code = run("bash /tmp/remote-build-frontend.sh", 1500)
    if code != 0:
        c.close()
        return code
    code = run("bash /tmp/remote-finish.sh", 400)
    c.close()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
