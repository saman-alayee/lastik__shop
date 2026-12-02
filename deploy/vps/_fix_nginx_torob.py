"""Patch live nginx rubberbazar site for Torob paths and reload."""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ubuntu_ssh import put_file, run  # noqa: E402

if not os.environ.get("RUBBERBAZAR_PASS"):
    raise SystemExit("RUBBERBAZAR_PASS required")

LOCAL_SH = Path(__file__).with_name("_remote_fix_nginx_torob.sh")
put_file(LOCAL_SH, "/tmp/_fix_nginx_torob.sh")
code, out, err = run("bash /tmp/_fix_nginx_torob.sh", timeout=120)
sys.stdout.write(out or "")
sys.stderr.write(err or "")
raise SystemExit(code)
