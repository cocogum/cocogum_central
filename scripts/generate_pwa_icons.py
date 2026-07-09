"""Generate PWA icons (512, 192, 180, 32, 16) from a high-res source.

Usage:
    python scripts/generate_pwa_icons.py \
        --source static/images/logos/android/play-store/ic_play_store_1024.png \
        --out static/images/icons

This creates:
  - icon-512.png     (512x512)
  - icon-192.png     (192x192)
  - apple-touch-icon.png (180x180)
  - favicon-32.png   (32x32)
  - favicon-16.png   (16x16)
"""
from __future__ import annotations
import argparse
from pathlib import Path
from PIL import Image

SIZES = {
    "icon-512.png": 512,
    "icon-192.png": 192,
    "apple-touch-icon.png": 180,
    "favicon-32.png": 32,
    "favicon-16.png": 16,
}


def generate(source: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    img = Image.open(source).convert("RGB")

    # Normalize to square by padding (white background) if needed
    max_side = max(img.width, img.height)
    if img.width != img.height:
        square = Image.new("RGB", (max_side, max_side), (255, 255, 255))
        offset = ((max_side - img.width) // 2, (max_side - img.height) // 2)
        square.paste(img, offset)
        img = square

    for name, size in SIZES.items():
        resized = img.resize((size, size), Image.LANCZOS)
        target = out / name
        resized.save(target, format="PNG")
        print(f"Wrote {target}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate PWA icon set")
    parser.add_argument("--source", required=True, help="Path to high-res source image (>=512px)")
    parser.add_argument("--out", required=True, help="Output directory for icons")
    args = parser.parse_args()

    source_path = Path(args.source)
    if not source_path.exists():
        raise SystemExit(f"Source not found: {source_path}")
    out_path = Path(args.out)
    generate(source_path, out_path)
