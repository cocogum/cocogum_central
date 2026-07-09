"""Generate Android adaptive and legacy icons from official Cocogum logo assets.

Usage:
    python scripts/generate_android_icons.py \
        --source static/images/logos/logococogum.webp \
        --out static/images/logos/android

This will create the following structure (matching Android mipmap buckets):

static/images/logos/android/
    mipmap-ldpi/ic_launcher.png        (36x36)
    mipmap-mdpi/ic_launcher.png        (48x48)
    mipmap-hdpi/ic_launcher.png        (72x72)
    mipmap-xhdpi/ic_launcher.png       (96x96)
    mipmap-xxhdpi/ic_launcher.png      (144x144)
    mipmap-xxxhdpi/ic_launcher.png     (192x192)
    adaptive/foreground.png            (432x432)  <-- scalable foreground
    adaptive/background.png            (432x432)  <-- solid color or blurred bg

Foreground size recommendation: 2/3 of full canvas with transparent padding.

If you plan to integrate in an Android project, copy each mipmap-* directory into
app/src/main/res/ and adaptive assets into mipmap-anydpi-v26 as per Android docs.

You can tweak background color using --bg-color (#RRGGBB or 'white', etc.).
"""
from __future__ import annotations
import argparse
from pathlib import Path
from PIL import Image, ImageColor, ImageOps

SIZES = {
    "mipmap-ldpi": 36,
    "mipmap-mdpi": 48,
    "mipmap-hdpi": 72,
    "mipmap-xhdpi": 96,
    "mipmap-xxhdpi": 144,
    "mipmap-xxxhdpi": 192,
}
ADAPTIVE_BASE = 432  # Recommended working canvas for adaptive icon assets
PLAY_STORE_SIZE = 1024  # Google Play high-res app icon requirement


def generate(source: Path, out: Path, bg_color: str, padding_ratio: float = 0.16) -> None:
    out.mkdir(parents=True, exist_ok=True)
    img = Image.open(source).convert("RGBA")

    # Normalize: ensure square by padding transparent area
    max_side = max(img.width, img.height)
    square = Image.new("RGBA", (max_side, max_side), (0, 0, 0, 0))
    offset = ((max_side - img.width) // 2, (max_side - img.height) // 2)
    square.paste(img, offset)

    # Create adaptive foreground (scaled with padding)
    fg_canvas = Image.new("RGBA", (ADAPTIVE_BASE, ADAPTIVE_BASE), (0, 0, 0, 0))
    inner = int(ADAPTIVE_BASE * (1 - padding_ratio * 2))
    foreground = square.resize((inner, inner), Image.LANCZOS)
    fg_offset = (int((ADAPTIVE_BASE - inner) / 2), int((ADAPTIVE_BASE - inner) / 2))
    fg_canvas.paste(foreground, fg_offset)

    adaptive_dir = out / "adaptive"
    adaptive_dir.mkdir(exist_ok=True)
    fg_canvas.save(adaptive_dir / "foreground.png")

    # Background solid color
    try:
        color = ImageColor.getrgb(bg_color)
    except ValueError:
        raise SystemExit(f"Invalid --bg-color value: {bg_color}")
    bg_img = Image.new("RGBA", (ADAPTIVE_BASE, ADAPTIVE_BASE), color + (255,))
    bg_img.save(adaptive_dir / "background.png")

    # Legacy mipmap icons (flatten onto background and resize)
    for bucket, size in SIZES.items():
        bucket_dir = out / bucket
        bucket_dir.mkdir(exist_ok=True)
        # Compose foreground centered on background sized canvas of requested size
        legacy_bg = Image.new("RGBA", (size, size), color + (255,))
        scale_inner = int(size * (1 - padding_ratio * 2))
        scaled = square.resize((scale_inner, scale_inner), Image.LANCZOS)
        inner_offset = ((size - scale_inner) // 2, (size - scale_inner) // 2)
        legacy_bg.paste(scaled, inner_offset, scaled)
        # Flatten to RGB
        rgb = legacy_bg.convert("RGB")
        rgb.save(bucket_dir / "ic_launcher.png")

    # Google Play high-res icon (1024x1024, without rounded corners, no alpha recommended)
    store_dir = out / "play-store"
    store_dir.mkdir(exist_ok=True)
    store_bg = Image.new("RGBA", (PLAY_STORE_SIZE, PLAY_STORE_SIZE), color + (255,))
    scale_inner_store = int(PLAY_STORE_SIZE * (1 - padding_ratio * 2))
    scaled_store = square.resize((scale_inner_store, scale_inner_store), Image.LANCZOS)
    store_offset = (
        (PLAY_STORE_SIZE - scale_inner_store) // 2,
        (PLAY_STORE_SIZE - scale_inner_store) // 2,
    )
    store_bg.paste(scaled_store, store_offset, scaled_store)
    store_rgb = store_bg.convert("RGB")
    store_rgb.save(store_dir / "ic_play_store_1024.png")

    print(f"Icons generated under: {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate Cocogum Android icon set")
    parser.add_argument("--source", required=True, help="Path to high-res logo image (PNG/WebP)")
    parser.add_argument("--out", required=True, help="Output directory root for generated icons")
    parser.add_argument("--bg-color", default="#ffffff", help="Background color for legacy/adaptive icons")
    parser.add_argument("--padding", type=float, default=0.16, help="Padding ratio (default 0.16 = 16% each side)")
    args = parser.parse_args()

    source_path = Path(args.source)
    if not source_path.exists():
        raise SystemExit(f"Source file not found: {source_path}")
    out_path = Path(args.out)
    generate(source_path, out_path, args.bg_color, args.padding)
