"""Run a local PowerShell file on the remote host via one-shot base64."""
from __future__ import annotations

import base64
import sys
from pathlib import Path

from winrm_client import run_ps, session


def main() -> int:
    local = Path(sys.argv[1])
    remote = sys.argv[2] if len(sys.argv) > 2 else f"C:\\tools\\{local.name}"
    raw = local.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    s = session()
    # write file in one PS call (here-string of base64 is fine for ~small scripts)
    write_ps = f"""
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force -Path (Split-Path '{remote}') | Out-Null
$b64 = @'
{b64}
'@
[IO.File]::WriteAllBytes('{remote}', [Convert]::FromBase64String($b64))
Write-Output "WROTE $((Get-Item '{remote}').Length)"
"""
    code, out, err = run_ps(s, write_ps)
    print(out)
    if code != 0:
        print(err)
        return code

    run = f"""
$ErrorActionPreference = 'Continue'
& '{remote}' *>&1 | ForEach-Object {{ \"$_\" }}
"""
    code, out, err = run_ps(s, run)
    print(out)
    if err.strip():
        print("ERR:", err[:4000])
    print("exit", code)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
