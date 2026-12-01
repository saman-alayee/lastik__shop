"""Run remote commands / SFTP on Ubuntu VPS via password SSH (paramiko)."""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import paramiko

HOST = os.environ.get("RUBBERBAZAR_HOST", "171.22.25.220")
USER = os.environ.get("RUBBERBAZAR_USER", "root")
PASS = os.environ.get("RUBBERBAZAR_PASS", "")


def connect() -> paramiko.SSHClient:
    if not PASS:
        raise SystemExit("RUBBERBAZAR_PASS required")
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    last_err: Exception | None = None
    for attempt in range(1, 5):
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
            try:
                c.close()
            except Exception:
                pass
            c = paramiko.SSHClient()
            c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            time.sleep(2 * attempt)
    raise SystemExit(f"SSH connect failed: {last_err}")


def run(cmd: str, timeout: int = 600) -> tuple[int, str, str]:
    c = connect()
    try:
        stdin, stdout, stderr = c.exec_command(cmd, timeout=timeout, get_pty=True)
        out = stdout.read().decode("utf-8", errors="replace")
        err = stderr.read().decode("utf-8", errors="replace")
        code = stdout.channel.recv_exit_status()
        return code, out, err
    finally:
        c.close()


def ensure_remote_dir(sftp: paramiko.SFTPClient, remote: str) -> None:
    parts = [p for p in remote.split("/") if p]
    cur = ""
    for p in parts:
        cur += "/" + p
        try:
            sftp.stat(cur)
        except FileNotFoundError:
            sftp.mkdir(cur)


def put_file(local: Path, remote: str) -> None:
    c = connect()
    try:
        sftp = c.open_sftp()
        ensure_remote_dir(sftp, str(Path(remote).parent).replace("\\", "/"))
        print(f"PUT {local} -> {remote}")
        sftp.put(str(local), remote)
        sftp.close()
    finally:
        c.close()


def put_tree(local_dir: Path, remote_dir: str, skip_names: set[str] | None = None) -> None:
    skip = skip_names or set()
    c = connect()
    try:
        sftp = c.open_sftp()
        ensure_remote_dir(sftp, remote_dir)
        for root, dirs, files in os.walk(local_dir):
            dirs[:] = [d for d in dirs if d not in skip]
            rel = os.path.relpath(root, local_dir)
            rdir = remote_dir if rel == "." else f"{remote_dir.rstrip('/')}/{rel.replace(os.sep, '/')}"
            ensure_remote_dir(sftp, rdir)
            for f in files:
                if f in skip:
                    continue
                local = Path(root) / f
                remote = f"{rdir}/{f}"
                print(f"PUT {local}")
                sftp.put(str(local), remote)
        sftp.close()
    finally:
        c.close()


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: ubuntu_ssh.py run <cmd> | put <local> <remote>")
        return 2
    action = sys.argv[1]
    if action == "run":
        # Preserve newlines for multi-line shell scripts (do not join with spaces).
        cmd = "\n".join(sys.argv[2:]) if len(sys.argv) > 3 else (sys.argv[2] if len(sys.argv) > 2 else "")
        code, out, err = run(cmd)
        sys.stdout.write(out)
        if err:
            sys.stderr.write(err)
        return code
    if action == "put":
        put_file(Path(sys.argv[2]), sys.argv[3])
        return 0
    print("unknown action")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
