"""Upload local file/dir to Windows OpenSSH via SFTP (password auth)."""
from __future__ import annotations

import os
import stat
import sys
from pathlib import Path

import paramiko

HOST = os.environ.get("RUBBERBAZAR_HOST", "171.22.25.220")
USER = os.environ.get("RUBBERBAZAR_USER", "Administrator")
PASS = os.environ.get("RUBBERBAZAR_PASS", "")


def connect() -> paramiko.SSHClient:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username=USER, password=PASS, timeout=30, allow_agent=False, look_for_keys=False)
    return c


def ensure_dir(sftp: paramiko.SFTPClient, remote: str) -> None:
    remote = remote.replace("/", "\\")
    parts = remote.split("\\")
    cur = parts[0] + "\\" if parts[0].endswith(":") else parts[0]
    for p in parts[1:]:
        if not p:
            continue
        cur = cur.rstrip("\\") + "\\" + p
        try:
            sftp.stat(cur)
        except FileNotFoundError:
            sftp.mkdir(cur)


def put_file(sftp: paramiko.SFTPClient, local: Path, remote: str) -> None:
    remote = remote.replace("/", "\\")
    ensure_dir(sftp, str(Path(remote).parent))
    print(f"PUT {local} -> {remote}")
    sftp.put(str(local), remote)


def put_tree(sftp: paramiko.SFTPClient, local_dir: Path, remote_dir: str) -> None:
    remote_dir = remote_dir.replace("/", "\\")
    ensure_dir(sftp, remote_dir)
    for root, dirs, files in os.walk(local_dir):
        rel = os.path.relpath(root, local_dir)
        rdir = remote_dir if rel == "." else remote_dir.rstrip("\\") + "\\" + rel.replace("/", "\\")
        ensure_dir(sftp, rdir)
        for f in files:
            put_file(sftp, Path(root) / f, rdir + "\\" + f)


def main() -> int:
    if not PASS:
        print("RUBBERBAZAR_PASS required")
        return 2
    local = Path(sys.argv[1])
    remote = sys.argv[2]
    c = connect()
    sftp = c.open_sftp()
    if local.is_dir():
        put_tree(sftp, local, remote)
    else:
        put_file(sftp, local, remote)
    sftp.close()
    c.close()
    print("SFTP_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
