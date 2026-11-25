#!/usr/bin/env python3
from __future__ import annotations

import json
import random
import urllib.parse
import urllib.request
from pathlib import Path

ENV = Path("/opt/rubberbazar/backend/.env")
PHONE = "09051770091"


def load_env() -> dict[str, str]:
    out: dict[str, str] = {}
    for line in ENV.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def post(path: str, fields: dict[str, str], user: str, password: str) -> dict:
    data = urllib.parse.urlencode({"username": user, "password": password, **fields}).encode()
    req = urllib.request.Request(
        f"https://rest.payamak-panel.com/api/SendSMS/{path}",
        data=data,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def main() -> None:
    env = load_env()
    user = env["MELIPAYAMAK_USERNAME"]
    cred = env.get("MELIPAYAMAK_API_KEY") or env["MELIPAYAMAK_PASSWORD"]
    code = str(random.randint(100000, 999999))
    print("test_code", code)

    for body_id, label in [
        (env.get("MELIPAYAMAK_OTP_BODY_ID", ""), "OTP"),
        (env.get("MELIPAYAMAK_ADMIN_BODY_ID", ""), "ADMIN"),
        (env.get("MELIPAYAMAK_CUSTOMER_BODY_ID", ""), "CUSTOMER"),
    ]:
        if not body_id:
            print(label, "MISSING")
            continue
        res = post(
            "BaseServiceNumber",
            {"text": code, "to": PHONE, "bodyId": body_id},
            user,
            cred,
        )
        value = str(res.get("Value", "")).strip()
        ok = value.isdigit() and len(value) >= 10
        print(label, "bodyId", body_id, "ok", ok, "result", res)


if __name__ == "__main__":
    main()
