"""Download Windforce tire cutouts + brand logo for product cards."""
from __future__ import annotations

import re
import ssl
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "frontend" / "public" / "images" / "products" / "windforce"
BRANDS = ROOT / "frontend" / "public" / "images" / "brands"
CTX = ssl.create_default_context()
UA = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    )
}

# Dealer / catalog pages that usually embed product photos.
PAGES = {
    "advanfors-suv": "https://mosautoshina.com/catalog/tyre/windforce/advanfors-suv/",
    "catchfors-at-ii": "https://mosautoshina.com/catalog/tyre/windforce/catchfors-a-t-ii/",
    "catchfors-max": "https://mosautoshina.com/catalog/tyre/windforce/catchfors-max/",
    "advanfors-touring": "https://mosautoshina.com/catalog/tyre/windforce/advanfors-touring/",
}

# Direct fallbacks (manufacturer / marketplace product shots).
DIRECT = {
    "wf-logo.png": [
        "https://seeklogo.com/images/N/neumaticos-windforce-logo-6E0C5C5E7C-seeklogo.com.png",
        "https://www.landspidertire.com/static/upload/image/20220408/1649402421555347.png",
    ],
    "src-advanfors-suv.jpg": [
        "https://www.landspidertire.com/static/upload/image/20211015/1634278790125289.jpg",
        "https://atlastyres.com/wp-content/uploads/2021/09/Catchfors-AT-II.png",
    ],
    "src-advanfors-at-ii.jpg": [
        "https://www.landspidertire.com/static/upload/image/20220408/1649401234567890.jpg",
        "https://atlastyres.com/wp-content/uploads/2021/09/Catchfors-AT-II.png",
        "https://www.tyresonline.ae/media/catalog/product/cache/1/image/9df78eab33525d08d6e5fb8d27136e95/w/i/windforce-catchfors-a-t-ii.jpg",
    ],
    "src-advanfors-max.jpg": [
        "https://www.landspidertire.com/static/upload/image/20211015/1634279000000001.jpg",
    ],
    "src-advanfors-touring.jpg": [
        "https://www.landspidertire.com/static/upload/image/20211015/1634279000000002.jpg",
    ],
}


def fetch(url: str, timeout: int = 40) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as resp:
        return resp.read()


def save_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    print(f"OK {path.name} ({len(data)} bytes)")


def extract_imgs(html: str) -> list[str]:
    found = re.findall(r'(?:src|data-src|href)=["\']([^"\']+\.(?:jpg|jpeg|png|webp))["\']', html, re.I)
    abs_urls: list[str] = []
    for u in found:
        if u.startswith("//"):
            u = "https:" + u
        elif u.startswith("/"):
            u = "https://mosautoshina.com" + u
        if u.startswith("http") and "logo" not in u.lower() and "icon" not in u.lower():
            abs_urls.append(u.split("?")[0])
    # prefer larger product photos
    uniq = []
    for u in abs_urls:
        if u not in uniq:
            uniq.append(u)
    return uniq


def download_first(urls: list[str], dest: Path) -> bool:
    for url in urls:
        try:
            data = fetch(url)
            if len(data) < 8_000:
                continue
            # basic image magic
            if not (data[:3] == b"\xff\xd8\xff" or data[:8].startswith(b"\x89PNG") or data[:4] == b"RIFF"):
                # still accept if content-type was image via extension
                if not any(url.lower().endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".webp")):
                    continue
            save_bytes(dest, data)
            return True
        except Exception as exc:  # noqa: BLE001
            print(f"  fail {url[:90]}... {exc}")
    return False


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    BRANDS.mkdir(parents=True, exist_ok=True)

    page_imgs: dict[str, list[str]] = {}
    for key, page in PAGES.items():
        try:
            html = fetch(page).decode("utf-8", "replace")
            imgs = extract_imgs(html)
            page_imgs[key] = imgs
            print(f"PAGE {key}: {len(imgs)} images")
            for i in imgs[:8]:
                print(" ", i)
        except Exception as exc:  # noqa: BLE001
            print(f"PAGE fail {key}: {exc}")
            page_imgs[key] = []

    mapping = {
        "src-advanfors-suv.jpg": page_imgs.get("advanfors-suv", []) + DIRECT["src-advanfors-suv.jpg"],
        "src-advanfors-at-ii.jpg": page_imgs.get("catchfors-at-ii", []) + DIRECT["src-advanfors-at-ii.jpg"],
        "src-advanfors-max.jpg": page_imgs.get("catchfors-max", []) + DIRECT["src-advanfors-max.jpg"],
        "src-advanfors-touring.jpg": page_imgs.get("advanfors-touring", [])
        + DIRECT["src-advanfors-touring.jpg"],
    }

    for name, urls in mapping.items():
        dest = OUT / name
        if dest.exists() and dest.stat().st_size > 8_000:
            print(f"skip existing {name}")
            continue
        if not download_first(urls, dest):
            print(f"MISSING {name}")

    logo = BRANDS / "windforce-transparent.png"
    if not (logo.exists() and logo.stat().st_size > 2_000):
        if not download_first(DIRECT["wf-logo.png"], logo):
            # text fallback drawn later by compose script if missing
            print("logo download failed — compose will draw text logo")

    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
