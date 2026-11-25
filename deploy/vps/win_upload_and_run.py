"""Upload a PowerShell script via WinRM (base64 chunks) and execute it."""
from __future__ import annotations

import base64
import sys
from pathlib import Path

from winrm_client import run_ps, session

CHUNK = 6000


def upload_text(s, remote_path: str, content: str) -> None:
    data = base64.b64encode(content.encode("utf-8")).decode("ascii")
    # wipe then append chunks
    code, out, err = run_ps(
        s,
        f"$p = '{remote_path}'; New-Item -ItemType Directory -Force -Path (Split-Path $p) | Out-Null; "
        f"if (Test-Path $p) {{ Remove-Item $p -Force }}; Set-Content -Path $p -Value '' -Encoding UTF8",
    )
    if code != 0:
        raise RuntimeError(f"init file failed: {out}\n{err}")
    for i in range(0, len(data), CHUNK):
        part = data[i : i + CHUNK]
        code, out, err = run_ps(
            s,
            f"$b = '{part}'; $bytes = [Convert]::FromBase64String($b); "
            f"$text = [Text.Encoding]::UTF8.GetString($bytes); "
            f"Add-Content -Path '{remote_path}' -Value $text -Encoding UTF8 -NoNewline",
        )
        if code != 0:
            raise RuntimeError(f"chunk failed: {out}\n{err}")


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: win_upload_and_run.py script.ps1 [remote_name]")
        return 2
    local = Path(sys.argv[1])
    remote_name = sys.argv[2] if len(sys.argv) > 2 else local.name
    remote = f"C:\\tools\\{remote_name}"
    s = session()
    print(f"Upload {local} -> {remote}")
    upload_text(s, remote, local.read_text(encoding="utf-8"))
    print("Running...")
    code, out, err = run_ps(
        s,
        f"$ErrorActionPreference='Continue'; & '{remote}' *>&1 | ForEach-Object {{ $_.ToString() }}",
    )
    print(out)
    if err.strip():
        print("ERR:", err[:3000])
    print("exit", code)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
