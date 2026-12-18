import argparse
from pathlib import Path

from PIL import Image, ImageDraw


def remove_outer_bg(img: Image.Image, tolerance: int = 38) -> Image.Image:
    rgba = img.convert("RGBA")
    w, h = rgba.size
    corners = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
    for pt in corners:
        ImageDraw.floodfill(rgba, pt, (0, 0, 0, 0), thresh=tolerance)
    return rgba


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image", help="D:\авыф\1d042d02c2c3e872e64a63ece9542ae5.jpg")
    parser.add_argument("--out-dir", default="src/resources")
    parser.add_argument("--keep-bg", action="store_true")
    parser.add_argument("--tolerance", type=int, default=38)
    args = parser.parse_args()

    src = Path(args.image)
    if not src.exists():
        raise SystemExit(f"Файл не найден: {src}")

    img = Image.open(src).convert("RGBA")
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top = max(0, (h - side) // 2 - int(side * 0.08))
    top = min(top, h - side)
    img = img.crop((left, top, left + side, top + side))

    if not args.keep_bg:
        img = remove_outer_bg(img, args.tolerance)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    img_512 = img.resize((512, 512), Image.LANCZOS)
    png_path = out_dir / "app.png"
    ico_path = out_dir / "app.ico"
    img_512.save(png_path)
    img_512.save(
        ico_path,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    print(f"Сохранено: {png_path} и {ico_path}")


if __name__ == "__main__":
    main()