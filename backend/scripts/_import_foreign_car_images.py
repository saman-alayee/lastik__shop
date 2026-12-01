"""Import unique foreign car images into frontend/public/images/cars."""
from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ASSETS = Path(
    r"C:\Users\Dart\.grok\agent-host-daemon\projects\c-Users-Dart-Desktop-projects-Lastik-shop-lastik-shop\assets"
)
OUT = ROOT / "frontend" / "public" / "images" / "cars"

MAP = {
    "cerato": "cerato.png",
    "optima": "optima.png",
    "tucson": "tucson.png",
    "sorento": "sorento.png",
    "camry": "camry.png",
    "rav4": "rav4.png",
    "hilux": "hilux.png",
    "land-cruiser": "land-cruiser.png",
    "captur": "captur.png",
    "koleos": "koleos.png",
    "talisman": "talisman.png",
    "x22": "x22.png",
    "arizo6": "arizo6.png",
    "tiggo7": "tiggo7.png",
    "jac-j5": "jac-j5.png",
    "jac-s3": "jac-s3.png",
    "kmc-k7": "kmc-k7.png",
}


def to_catalog(src: Path, dest: Path, size=(960, 540)) -> None:
    im = Image.open(src).convert("RGBA")
    canvas = Image.new("RGBA", size, (255, 255, 255, 255))
    im.thumbnail((size[0] - 24, size[1] - 24), Image.Resampling.LANCZOS)
    x = (size[0] - im.width) // 2
    y = (size[1] - im.height) // 2
    canvas.alpha_composite(im, (x, y))
    dest.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dest, "PNG", optimize=True)
    print(f"OK {src.name} -> {dest.name}")


def main() -> None:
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
