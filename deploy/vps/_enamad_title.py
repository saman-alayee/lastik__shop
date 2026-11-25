"""Temporarily set Enamad verification code in live index.html <title>."""
from __future__ import annotations

import re
import sys

from ubuntu_ssh import run

DEFAULT_CODE = "70565347"
RESTORE = "--restore" in sys.argv
CODE = DEFAULT_CODE
for arg in sys.argv[1:]:
    if arg != "--restore" and not arg.startswith("-"):
        CODE = arg
        break


def main() -> None:
    if RESTORE:
        new_title = "لاستیک بازار"
        label = "RESTORE"
    else:
        new_title = CODE
        label = "SET"

    # Escape for Python remote string
    remote = f"""
python3 - <<'PY'
from pathlib import Path
import re
p = Path('/var/www/rubberbazar/index.html')
t = p.read_text(encoding='utf-8')
m = re.search(r'<title>[^<]*</title>', t)
print('BEFORE', m.group(0) if m else 'NO_TITLE')
nt = re.sub(r'<title>[^<]*</title>', '<title>{new_title}</title>', t, count=1)
if nt == t:
    raise SystemExit('title replace failed')
p.write_text(nt, encoding='utf-8')
m2 = re.search(r'<title>[^<]*</title>', p.read_text(encoding='utf-8'))
print('AFTER', m2.group(0) if m2 else 'NO_TITLE')
print('ENAMAD_{label}_OK')
PY
curl -sS -k --resolve rubberbazar.com:443:127.0.0.1 https://rubberbazar.com/ | grep -oE '<title>[^<]*</title>' | head -1
"""
    code, out, err = run(remote, timeout=60)
    print(out)
    if err.strip():
        print(err, file=sys.stderr)
    raise SystemExit(code)


if __name__ == "__main__":
    main()
