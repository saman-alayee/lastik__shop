"""
Import generated car/make images into frontend/public/images/cars
as consistent 960x540 PNG catalog shots.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ASSETS = Path(
    r"C:\Users\Dart\.grok\agent-host-daemon\projects\c-Users-Dart-Desktop-projects-Lastik-shop-lastik-shop\assets"
)
OUT = ROOT / "frontend" / "public" / "images" / "cars"

# source stem in assets -> destination filename in public/images/cars
MAP = {
    "dena": "dena.png",
    "dena-plus": "dena-plus.png",
    "tara": "tara.png",
    "shahin": "shahin.png",
    "quick": "quick.png",
    "saina": "saina.png",
    "haima-s7": "haima-s7.png",
    "tiggo8": "tiggo8.png",
    "prado": "prado.png",
    "elantra": "elantra.png",
    "santafe": "santafe.png",
    "lamari-eama": "lamari-eama.png",
    "sportage": "sportage.png",
    "jac-s5": "jac-s5.png",
    "megan": "megan.png",
    "corolla": "corolla.png",
    "x33": "x33.png",
    "toyota-make": "toyota-make.png",
    "hyundai-make": "hyundai-make.png",
    "kia-make": "kia-make.png",
    "renault-make": "renault-make.png",
    "mvm-make": "mvm-make.png",
}


def to_catalog(src: Path, dest: Path, size=(960, 540)) -> None:
    im = Image.open(src).convert("RGBA")
    # Fit into canvas with white background
    canvas = Image.new("RGBA", size, (255, 255, 255, 255))
    im.thumbnail((size[0] - 40, size[1] - 40), Image.Resampling.LANCZOS)
    x = (size[0] - im.width) // 2
    y = (size[1] - im.height) // 2
    canvas.alpha_composite(im, (x, y))
    dest.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dest, "PNG", optimize=True)
    print(f"OK {src.name} -> {dest.name} {canvas.size}")


def main() -> None:
    if not ASSETS.exists():
        raise SystemExit(f"assets missing: {ASSETS}")
    for stem, out_name in MAP.items():
        src = ASSETS / f"{stem}.jpg"
        if not src.exists():
            src = ASSETS / f"{stem}.png"
        if not src.exists():
            print(f"MISS {stem}")
            continue
        to_catalog(src, OUT / out_name)
    print("DONE")


if __name__ == "__main__":
    main()
