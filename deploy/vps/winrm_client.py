"""Shared WinRM helper. Credentials from env RUBBERBAZAR_HOST/USER/PASS."""
from __future__ import annotations

import os
import sys
import winrm

HOST = os.environ.get("RUBBERBAZAR_HOST", "171.22.25.220")
USER = os.environ.get("RUBBERBAZAR_USER", "Administrator")
PASS = os.environ.get("RUBBERBAZAR_PASS", "")


def session() -> winrm.Session:
    if not PASS:
        print("Set RUBBERBAZAR_PASS env var", file=sys.stderr)
        sys.exit(2)
    return winrm.Session(
        f"https://{HOST}:5986/wsman",
        auth=(USER, PASS),
        transport="ntlm",
        server_cert_validation="ignore",
        operation_timeout_sec=600,
        read_timeout_sec=650,
    )


def run_ps(s: winrm.Session, script: str, timeout: int = 600) -> tuple[int, str, str]:
    r = s.run_ps(script)
    out = r.std_out.decode("utf-8", errors="replace")
    err = r.std_err.decode("utf-8", errors="replace")
    # strip CLIXML progress noise
    if err.startswith("#< CLIXML"):
        err = ""
    return r.status_code, out, err


def run_cmd(s: winrm.Session, command: str) -> tuple[int, str, str]:
    r = s.run_cmd(command)
    return (
        r.status_code,
        r.std_out.decode("utf-8", errors="replace"),
        r.std_err.decode("utf-8", errors="replace"),
    )
