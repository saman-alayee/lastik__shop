"""
Compose Windforce product-card images (white studio + logo + size + year).
Run: python scripts/compose-windforce-card-images.py
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageEnhance

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "frontend" / "public"
WF_DIR = PUBLIC / "images" / "products" / "windforce"
OUT_DIR = WF_DIR / "cards"
LOGO = PUBLIC / "images" / "brands" / "windforce-transparent.png"
DB = ROOT / "backend" / "prisma" / "dev.db"

CARD = 900
PERSIAN = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")

PATTERN_SRC = {
    "ADVANFORS SUV": WF_DIR / "src-advanfors-suv.jpg",
    "ADVANFORS A/T II": WF_DIR / "src-advanfors-at-ii.jpg",
    "ADVANFORS MAX": WF_DIR / "src-advanfors-max.jpg",
    "ADVANFORS TOURING": WF_DIR / "src-advanfors-touring.jpg",
}


def fa(text: object) -> str:
    return str(text).translate(PERSIAN)


def font(size: int) -> ImageFont.ImageFont:
    for name in ("arial.ttf", "segoeui.ttf", "tahoma.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def ensure_logo() -> Path:
    if LOGO.exists() and LOGO.stat().st_size > 1500:
        return LOGO
    LOGO.parent.mkdir(parents=True, exist_ok=True)
    canvas = Image.new("RGBA", (520, 120), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    f = font(54)
    text = "WINDFORCE"
    bbox = draw.textbbox((0, 0), text, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (canvas.width - tw) // 2
    y = (canvas.height - th) // 2 - 4
    draw.text((x + 2, y + 2), text, fill=(15, 23, 42, 70), font=f)
    draw.text((x, y), text, fill=(15, 23, 42, 255), font=f)
    # red accent bar
    draw.rounded_rectangle((x, y + th + 8, x + tw, y + th + 14), radius=3, fill=(220, 38, 38, 255))
    canvas.save(LOGO)
    print("created text logo", LOGO)
    return LOGO


def clean_source(src: Image.Image) -> Image.Image:
    """Use source as-is; only light contrast tuning."""
    img = src.convert("RGBA")
    rgb = ImageEnhance.Contrast(img.convert("RGB")).enhance(1.05)
    return rgb.convert("RGBA")


def fit_on_white(src: Image.Image, size: int = CARD) -> Image.Image:
    canvas = Image.new("RGBA", (size, size), (255, 255, 255, 255))
    img = clean_source(src)
    # Keep layout identical to Nexen card composition.
    img.thumbnail((int(size * 0.86), int(size * 0.74)), Image.Resampling.LANCZOS)
    x = (size - img.width) // 2
    y = max(88, (size - img.height) // 2 - 36)
    canvas.alpha_composite(img, (x, y))
    return canvas


def draw_overlays(canvas: Image.Image, size_label: str, pattern: str, year: int) -> None:
    draw = ImageDraw.Draw(canvas)
    f_size = font(44)
    text = str(size_label).replace(" ", "").upper()
    bbox = draw.textbbox((0, 0), text, font=f_size)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]

    logo = Image.open(ensure_logo()).convert("RGBA")
    logo = ImageEnhance.Sharpness(logo).enhance(1.2)
    logo.thumbnail((190, 80), Image.Resampling.LANCZOS)

    icon = 32
    gap = 12
    logo_gap = 14
    pad_x, pad_y = 22, 12
    logo_w, logo_h = logo.size
    pill_w = tw + pad_x * 2 + icon + gap
    pill_h = max(th + pad_y * 2, 58)
    row_h = max(pill_h, logo_h)
    row_w = logo_w + logo_gap + pill_w
    x0 = (canvas.width - row_w) // 2
    y0 = canvas.height - row_h - 36

    canvas.alpha_composite(logo, (x0, y0 + (row_h - logo_h) // 2))
    pill_x = x0 + logo_w + logo_gap
    pill_y = y0 + (row_h - pill_h) // 2
    pill = Image.new("RGBA", (pill_w, pill_h), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pill)
    pd.rounded_rectangle(
        (0, 0, pill_w - 1, pill_h - 1),
        radius=pill_h // 2,
        fill=(255, 255, 255, 250),
        outline=(226, 232, 240, 255),
        width=2,
    )
    cx, cy = 18 + icon // 2, pill_h // 2
    pd.ellipse((cx - icon // 2, cy - icon // 2, cx + icon // 2, cy + icon // 2), fill=(220, 38, 38, 255))
    pd.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), outline=(255, 255, 255, 235), width=3)
    pd.text((18 + icon + gap, (pill_h - th) // 2 - 2), text, fill=(15, 23, 42, 255), font=f_size)
    canvas.alpha_composite(pill, (pill_x, pill_y))


def compose(src_path: Path, size_label: str, pattern: str, year: int, out_path: Path) -> None:
    canvas = fit_on_white(Image.open(src_path))
    draw_overlays(canvas, size_label, pattern, year)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_path, "JPEG", quality=90, optimize=True)


def main() -> None:
    ensure_logo()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    mapping: list[tuple[str, str]] = []

    if DB.exists():
        con = sqlite3.connect(DB)
        con.row_factory = sqlite3.Row
    else:
        con = None

    rows: list[dict[str, str | int]] = []
    if con is not None:
        products = con.execute(
            """
            select id, tirePattern, tireSizeLabel, tireYear, tireMeta
            from products
            where isActive = 1 and tireBrand = ?
            order by tirePattern, tireSizeLabel
            """,
            ("ویندفورس",),
        ).fetchall()
        for p in products:
            meta = {}
            try:
                meta = json.loads(p["tireMeta"] or "{}")
            except Exception:
                meta = {}
            rows.append(
                {
                    "id": p["id"],
                    "sku": str(meta.get("sku") or p["id"][-8:]),
                    "pattern": str(p["tirePattern"] or meta.get("pattern") or "ADVANFORS SUV"),
                    "sizeDisplay": str(p["tireSizeLabel"] or meta.get("sizeLabel") or ""),
                    "year": int(p["tireYear"] or meta.get("year") or 2026),
                }
            )

    for row in rows:
        pattern = str(row["pattern"])
        src = PATTERN_SRC.get(pattern)
        if not src or not src.exists():
            raise SystemExit(f"missing source for {pattern}")
        size_label = str(row.get("sizeDisplay") or "")
        if not size_label:
            continue
        year = int(row.get("year") or 2026)
        sku = str(row["sku"])
        safe = size_label.replace("/", "-").replace(" ", "")
        out_name = f"{sku}-{safe}.jpg"
        out_path = OUT_DIR / out_name
        compose(src, size_label, pattern, year, out_path)
        rel = f"/images/products/windforce/cards/{out_name}"
        mapping.append((rel, str(row["id"])))
        print("ok", out_name)

        if con is not None:
            con.execute("update products set image=? where id=?", (rel, str(row["id"])))

    if con is not None:
        con.commit()
        con.close()

    (OUT_DIR / "manifest.json").write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Composed {len(mapping)} Windforce cards")


if __name__ == "__main__":
    main()
