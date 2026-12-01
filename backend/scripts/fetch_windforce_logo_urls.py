import re
import ssl
import urllib.request

ctx = ssl.create_default_context()
headers = {"User-Agent": "Mozilla/5.0"}
url = "https://seeklogo.com/vector-logo/272099/neumaticos-windforce"
html = urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=40, context=ctx).read().decode(
    "utf-8", "replace"
)
for m in re.findall(r"https://[^\"']+\.(?:png|svg)", html):
    print(m)
