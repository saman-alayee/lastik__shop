#!/usr/bin/env python3
from __future__ import annotations

import json
import random
import re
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


def post_rest(path: str, fields: dict[str, str], user: str, password: str) -> dict:
    data = urllib.parse.urlencode({"username": user, "password": password, **fields}).encode()
    req = urllib.request.Request(
        f"https://rest.payamak-panel.com/api/SendSMS/{path}",
        data=data,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def credit(user: str, password: str) -> str:
    data = urllib.parse.urlencode({"username": user, "password": password}).encode()
    req = urllib.request.Request(
        "https://api.payamak-panel.com/post/Users.asmx/GetUserCredit2",
        data=data,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        body = resp.read().decode("utf-8", "replace")
    m = re.search(r">([-+]?(?:\d+\.?\d*|\.\d+))<", body)
    return m.group(1) if m else "PARSE_FAIL"


def main() -> None:
    env = load_env()
    user = env.get("MELIPAYAMAK_USERNAME", "")
    cred = env.get("MELIPAYAMAK_API_KEY") or env.get("MELIPAYAMAK_PASSWORD", "")
    sender = env.get("MELIPAYAMAK_SENDER", "")
    otp_body = env.get("MELIPAYAMAK_OTP_BODY_ID", "")
    admin_body = env.get("MELIPAYAMAK_ADMIN_BODY_ID", "")
    customer_body = env.get("MELIPAYAMAK_CUSTOMER_BODY_ID", "")
    provider = env.get("SMS_PROVIDER", "")
    otp_dev = env.get("OTP_DEV_MODE", "")

    print("provider", provider)
    print("otp_dev_mode", otp_dev)
    print("sender", sender)
    print("otp_body", otp_body or "MISSING")
    print("admin_body", admin_body or "MISSING")
    print("customer_body", customer_body or "MISSING")

    c = credit(user, cred)
    print("credit_rials", c)
    if c not in ("PARSE_FAIL", "-1"):
        print("credit_toman", int(float(c) / 10))
        print("auth", "OK")
    else:
        print("auth", "FAIL")

    code = str(random.randint(100000, 999999))
    print("test_code", code)
    print("test_phone", PHONE)

    # Site OTP endpoint
    payload = json.dumps({"phone": PHONE}).encode()
    req = urllib.request.Request(
        "https://rubberbazar.com/api/auth/send-otp",
        data=payload,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            site = json.loads(resp.read().decode("utf-8", "replace"))
            print("site_send_otp", site)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        print("site_send_otp_http", e.code, body[:300])

    if otp_body:
        res = post_rest(
            "BaseServiceNumber",
            {"text": code, "to": PHONE, "bodyId": otp_body},
            user,
            cred,
        )
        value = str(res.get("Value", "")).strip()
        ok = value.isdigit() and len(value) >= 10
        print("pattern_otp", {"ok": ok, "result": res})

    if admin_body:
        res = post_rest(
            "BaseServiceNumber",
            {"text": code, "to": PHONE, "bodyId": admin_body},
            user,
            cred,
        )
        value = str(res.get("Value", "")).strip()
        ok = value.isdigit() and len(value) >= 10
        print("pattern_admin", {"ok": ok, "result": res})


if __name__ == "__main__":
    main()
