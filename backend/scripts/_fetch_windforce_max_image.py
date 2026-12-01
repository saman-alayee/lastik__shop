"""Download a better Windforce Catchfors Max / commercial tire product photo."""
from __future__ import annotations

import re
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "frontend" / "public" / "images" / "products" / "windforce" / "src-advanfors-max.jpg"
RAW_DIR = ROOT / "frontend" / "public" / "images" / "products" / "windforce" / "_raw"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"

PAGES = [
    "https://www.landspidertire.com/product_detail/catchfors-max.html",
    "https://mosautoshina.com/catalog/tyre/windforce/catchfors-max/185-75-16-104-R-C-102/",
    "https://fitmentx.com/tires/windforce/catchfors-max",
]

DIRECT = [
    # best-effort common CDN paths for manufacturer product shots
]


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=35) as r:
        return r.read()


def extract_imgs(html: str) -> list[str]:
    urls = re.findall(r"https?://[^\"'\s>]+\.(?:jpg|jpeg|png|webp)", html, flags=re.I)
    urls += re.findall(r"//[^\"'\s>]+\.(?:jpg|jpeg|png|webp)", html, flags=re.I)
    out = []
    seen = set()
    for u in urls:
        if u.startswith("//"):
            u = "https:" + u
        u = u.split("?")[0]
        if u in seen:
            continue
        seen.add(u)
        low = u.lower()
        score = 0
        if any(k in low for k in ["catchfors", "max", "windforce", "landspider", "tyre", "tire"]):
            score += 3
        if any(k in low for k in ["logo", "icon", "sprite", "flag", "avatar"]):
            score -= 5
        if score > 0:
            out.append((score, u))
    out.sort(reverse=True)
    return [u for _, u in out]


def fit_square_white(src: Path, dest: Path, size: int = 1200) -> None:
    im = Image.open(src).convert("RGBA")
    canvas = Image.new("RGBA", (size, size), (255, 255, 255, 255))
    im.thumbnail((int(size * 0.92), int(size * 0.92)), Image.Resampling.LANCZOS)
    x = (size - im.width) // 2
    y = (size - im.height) // 2
    canvas.alpha_composite(im, (x, y))
    canvas.convert("RGB").save(dest, "JPEG", quality=92, optimize=True)
    print(f"SAVED {dest} from {src.name} {im.size}")


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    candidates: list[str] = list(DIRECT)
    for page in PAGES:
        try:
            html = get(page).decode("utf-8", "replace")
            imgs = extract_imgs(html)
            print(f"PAGE {page} -> {len(imgs)}")
            for u in imgs[:15]:
                print(" ", u[:160])
            candidates.extend(imgs[:15])
            m = re.search(r'property="og:image"\s+content="([^"]+)"', html)
            if m:
                candidates.insert(0, m.group(1))
                print(" OG", m.group(1))
        except Exception as e:
            print(f"PAGE_FAIL {page}: {e}")

    # unique
    seen = set()
    uniq = []
    for u in candidates:
        if u not in seen:
            seen.add(u)
            uniq.append(u)

    for i, url in enumerate(uniq):
        try:
            data = get(url)
            if len(data) < 25_000:
                print(f"SKIP small {len(data)} {url[:100]}")
                continue
            raw = RAW_DIR / f"max-{i}.img"
            raw.write_bytes(data)
            im = Image.open(raw)
            w, h = im.size
            print(f"OPEN {w}x{h} {url[:140]}")
            if w < 400 or h < 400:
                print("SKIP tiny")
                continue
            # Prefer roughly square product shots
            ratio = w / max(h, 1)
            if ratio < 0.7 or ratio > 1.5:
                print("SKIP aspect", round(ratio, 2))
                continue
            jpg = RAW_DIR / f"max-{i}.jpg"
            im.convert("RGB").save(jpg, "JPEG", quality=92)
            fit_square_white(jpg, OUT)
            print("OK", url)
            return
        except Exception as e:
            print(f"FAIL {url[:120]} :: {e}")
    raise SystemExit("no suitable MAX image found")


if __name__ == "__main__":
    main()
