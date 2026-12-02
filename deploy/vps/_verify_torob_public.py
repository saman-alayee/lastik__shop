import json
import urllib.error
import urllib.request

UA = {"User-Agent": "Mozilla/5.0"}

feed = urllib.request.urlopen(
    urllib.request.Request("https://rubberbazar.com/torob/feed.xml", headers=UA),
    timeout=30,
)
feed_body = feed.read(250)
print("public_feed", feed.status, feed.headers.get("content-type"))
print(feed_body[:180])
assert b"<rss" in feed_body

req = urllib.request.Request(
    "https://rubberbazar.com/torob_api/v3/products",
    data=json.dumps({"page": 1, "sort": "date_added_desc"}).encode(),
    headers={**UA, "Content-Type": "application/json"},
    method="POST",
)
try:
    urllib.request.urlopen(req, timeout=30)
    raise SystemExit("expected 401 without token")
except urllib.error.HTTPError as e:
    body = e.read().decode("utf-8", "replace")
    print("public_api", e.code, body[:200])
    assert e.code == 401
    assert "X-Torob-Token" in body or "token" in body.lower()

print("PUBLIC_TOROB_OK")
