#!/usr/bin/env python3
"""Send a one-off OTP via Melipayamak REST SendOtp (bypass unapproved pattern)."""
from __future__ import annotations

import json
import random
import urllib.parse
import urllib.request
from pathlib import Path

ENV_PATH = Path("/opt/rubberbazar/backend/.env")
PHONE = "09051770091"


def load_env(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def post_rest(path: str, fields: dict[str, str], username: str, password: str) -> dict:
    data = urllib.parse.urlencode({"username": username, "password": password, **fields}).encode()
    req = urllib.request.Request(
        f"https://rest.payamak-panel.com/api/SendSMS/{path}",
        data=data,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read().decode("utf-8", "replace")
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"raw": raw}


def main() -> None:
    env = load_env(ENV_PATH)
    user = env.get("MELIPAYAMAK_USERNAME", "")
    cred = env.get("MELIPAYAMAK_API_KEY") or env.get("MELIPAYAMAK_PASSWORD", "")
    sender = env.get("MELIPAYAMAK_SENDER", "")
    if not user or not cred or not sender:
        raise SystemExit("SMS credentials incomplete")

    code = f"{random.randint(100000, 999999)}"
    print(f"phone={PHONE}")
    print(f"test_code={code}")
    print(f"sender={sender}")

    result = post_rest(
        "SendOtp",
        {"from": sender, "to": PHONE, "code": code},
        user,
        cred,
    )
    print("SendOtp=", json.dumps(result, ensure_ascii=False))
    value = str(result.get("Value", "")).strip()
    ok = value.isdigit() and len(value) >= 10
    print("SendOtp_ok=", ok)

    if not ok:
        text = f"کد تایید لاستیک بازار: {code}"
        result2 = post_rest(
            "SendSMS",
            {"from": sender, "to": PHONE, "text": text, "isflash": "false"},
            user,
            cred,
        )
        print("SendSMS=", json.dumps(result2, ensure_ascii=False))
        value2 = str(result2.get("Value", "")).strip()
        print("SendSMS_ok=", value2.isdigit() and len(value2) >= 10)


if __name__ == "__main__":
    main()
