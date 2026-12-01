"""Find and download a real Saipa Shahin photo, then fit to catalog canvas."""
from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "frontend" / "public" / "images" / "cars" / "shahin.png"
RAW = ROOT / "frontend" / "public" / "images" / "cars" / "_raw_shahin.jpg"

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"

CANDIDATES = [
    # Wikimedia / Commons if available
    "https://upload.wikimedia.org/wikipedia/commons/thumb/8/8a/Saipa_Shahin.jpg/1280px-Saipa_Shahin.jpg",
    "https://upload.wikimedia.org/wikipedia/commons/8/8a/Saipa_Shahin.jpg",
    # Common Iranian auto media CDNs (best-effort)
    "https://www.saipacorp.com/Portal/Picture/ShowPicture.aspx?ID=Shahin",
]


def get(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def extract_images(html: str) -> list[str]:
    urls = re.findall(r"https?://[^\"'\s>]+\.(?:jpg|jpeg|png|webp)", html, flags=re.I)
    urls += re.findall(r"//[^\"'\s>]+\.(?:jpg|jpeg|png|webp)", html, flags=re.I)
    cleaned = []
    for u in urls:
        if u.startswith("//"):
            u = "https:" + u
        cleaned.append(u.split("?")[0])
    # prefer likely shahin
    scored = []
    for u in cleaned:
        low = u.lower()
        score = 0
        if "shahin" in low or "شاهین" in u or "saipa" in low:
            score += 5
        if any(x in low for x in ["bama", "khodro", "digikala", "cdn", "upload"]):
            score += 1
        if any(x in low for x in ["logo", "icon", "avatar", "sprite", "1x1"]):
            score -= 5
        if score > 0:
            scored.append((score, u))
    scored.sort(reverse=True)
    # unique preserve order
    seen = set()
    out = []
    for _, u in scored:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def try_pages() -> list[str]:
    pages = [
        "https://fa.wikipedia.org/wiki/%D8%B4%D8%A7%D9%87%DB%8C%D9%86_(%D8%AE%D9%88%D8%AF%D8%B1%D9%88)",
        "https://en.wikipedia.org/wiki/Saipa_Shahin",
        "https://commons.wikimedia.org/wiki/Category:Saipa_Shahin",
        "https://bama.ir/car/saipa-shahin",
        "https://www.khodro45.com/blog/saipa-shahin-review/",
        "https://persiankhodro.com/news/132502/%D8%B4%D8%A7%D9%87%DB%8C%D9%86-%D8%AF%D8%B1-%D8%B1%D9%86%DA%AF-%D9%87%D8%A7%DB%8C-%D9%85%D8%AA%D9%86%D9%88%D8%B9-%D9%88-%D8%AC%D8%B0%D8%A7%D8%A8-%D8%AF%D8%B1-%D8%AE%D8%B7-%D8%AA%D9%88%D9%84%DB%8C%D8%AF-%D8%B3%D8%A7%DB%8C%D9%BE%D8%A7-%D8%B9%DA%A9%D8%B3",
        "https://fa.nody.ir/%D8%B9%DA%A9%D8%B3-%D8%B4%D8%A7%D9%87%DB%8C%D9%86-%D8%A7%D8%AA%D9%88%D9%85%D8%A7%D8%AA-%D8%B3%D9%81%DB%8C%D8%AF/",
    ]
    found: list[str] = []
    for page in pages:
        try:
            html = get(page).decode("utf-8", "replace")
            imgs = extract_images(html)
            print(f"PAGE {page} imgs={len(imgs)}")
            for u in imgs[:12]:
                print(" ", u[:160])
            found.extend(imgs[:12])
            # wikipedia special: og:image
            m = re.search(r'property="og:image"\s+content="([^"]+)"', html)
            if m:
                found.insert(0, m.group(1))
                print(" OG", m.group(1))
        except Exception as e:
            print(f"PAGE_FAIL {page}: {e}")
    # unique
    out = []
    seen = set()
    for u in found:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def fit_catalog(src: Path, dest: Path, size=(960, 540)) -> None:
    im = Image.open(src).convert("RGBA")
    canvas = Image.new("RGBA", size, (255, 255, 255, 255))
    im.thumbnail((size[0] - 20, size[1] - 20), Image.Resampling.LANCZOS)
    x = (size[0] - im.width) // 2
    y = (size[1] - im.height) // 2
    canvas.alpha_composite(im, (x, y))
    canvas.save(dest, "PNG", optimize=True)
    print(f"SAVED {dest} {canvas.size} from {src.name} orig={Image.open(src).size}")


def main() -> None:
    urls = list(CANDIDATES) + try_pages()
    print("TRY", len(urls), "urls")
    for url in urls:
        try:
            data = get(url)
            if len(data) < 20_000:
                print(f"SKIP small {len(data)} {url[:100]}")
                continue
            # basic image sniff
            if not (data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n" or data[:4] == b"RIFF"):
                # maybe webp/jpeg anyway try open
                pass
            RAW.write_bytes(data)
            im = Image.open(RAW)
            w, h = im.size
            print(f"OPENED {w}x{h} {url[:140]}")
            if w < 400 or h < 250:
                print("SKIP tiny")
                continue
            fit_catalog(RAW, OUT)
            print("OK", url)
            return
        except Exception as e:
            print(f"FAIL {url[:120]} :: {e}")
    raise SystemExit("no suitable Shahin image found")


if __name__ == "__main__":
    main()
