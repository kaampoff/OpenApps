import argparse
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance


def make_round_avatar(src: Path, out_png: Path, out_ico: Path, size: int = 512):
    img = Image.open(src).convert("RGBA")
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top = max(0, (h - side) // 2 - int(side * 0.06))
    top = min(top, h - side)
    img = img.crop((left, top, left + side, top + side))
    img = img.resize((size, size), Image.LANCZOS)

    img = ImageEnhance.Contrast(img).enhance(1.08)
    img = ImageEnhance.Sharpness(img).enhance(1.15)

    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    # антиалиасинговый круглый mask через 4x суперсэмплинг
    big = size * 4
    mask = Image.new("L", (big, big), 0)
    md = ImageDraw.Draw(mask)
    margin = int(size * 0.085)
    m4 = margin * 4
    md.ellipse([m4, m4, big - m4, big - m4], fill=255)
    mask = mask.resize((size, size), Image.LANCZOS)

    canvas.paste(img, (0, 0), mask)

    ring = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    ring_w = max(4, int(size * 0.032))

    rd.ellipse(
        [margin, margin, size - margin, size - margin],
        outline=(198, 255, 0, 255),
        width=ring_w,
    )
    rd.ellipse(
        [margin + ring_w, margin + ring_w, size - margin - ring_w, size - margin - ring_w],
        outline=(12, 15, 18, 170),
        width=max(2, ring_w // 3),
    )
    canvas = Image.alpha_composite(canvas, ring)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png)
    canvas.save(
        out_ico,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )

    appdata = Path(os.getenv("APPDATA", Path.home())) / "OpenApps"
    appdata.mkdir(parents=True, exist_ok=True)
    canvas.save(appdata / "app.png")
    canvas.save(
        appdata / "app.ico",
        format="ICO",
        sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image", nargs="?", default="avatar.jpg")
    parser.add_argument("--out-dir", default="src/resources")
    args = parser.parse_args()

    src = Path(args.image)
    if not src.exists():
        raise SystemExit(f"Файл не найден: {src}")

    out_dir = Path(args.out_dir)
    make_round_avatar(src, out_dir / "app.png", out_dir / "app.ico")
    print(f"Готово: {out_dir / 'app.png'}, {out_dir / 'app.ico'} и копии в AppData")


if __name__ == "__main__":
    main()