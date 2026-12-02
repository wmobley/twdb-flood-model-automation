"""Draw the desktop icon for the TWDB Rubric Review shortcut: a checklist with a check mark over water.

    uv run --no-project --with pillow python scripts/windows/build_rubric_review_icon.py

Writes scripts/windows/rubric-review.ico (16 to 256 px), which Install-RubricReview.ps1 copies next to the launcher.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).with_name("rubric-review.ico")
SIZES = [16, 24, 32, 48, 64, 128, 256]
NAVY, WATER, FOAM, PAPER, INK, CHECK = "#0b3d6e", "#1f78c8", "#8fd0ff", "#ffffff", "#9fb3c8", "#2fb344"


def draw(size: int = 1024) -> Image.Image:
    s = size / 256  # design grid is 256 px
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([8 * s, 8 * s, 248 * s, 248 * s], radius=44 * s, fill=NAVY)
    # water: two waves across the bottom of the tile, clipped to the rounded square
    water = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    w = ImageDraw.Draw(water)
    w.rectangle([0, 186 * s, size, size], fill=WATER)
    for cx in range(-32, 288, 64):
        w.ellipse([(cx - 32) * s, 172 * s, (cx + 32) * s, 200 * s], fill=WATER)
        w.arc([(cx - 32) * s, 172 * s, (cx + 32) * s, 200 * s], 200, 340, fill=FOAM, width=int(6 * s))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([8 * s, 8 * s, 248 * s, 248 * s], radius=44 * s, fill=255)
    img.paste(water, (0, 0), Image.composite(water, Image.new("RGBA", (size, size)), mask))
    # checklist sheet with three lines and a large check mark
    d.rounded_rectangle([58 * s, 34 * s, 198 * s, 210 * s], radius=14 * s, fill=PAPER)
    d.rounded_rectangle([98 * s, 24 * s, 158 * s, 48 * s], radius=8 * s, fill=INK)  # clip
    for y in (78, 112, 146):
        d.rounded_rectangle([78 * s, (y - 6) * s, 178 * s, (y + 6) * s], radius=6 * s, fill=INK)
    d.line([(92 * s, 160 * s), (124 * s, 190 * s), (184 * s, 112 * s)], fill=CHECK, width=int(24 * s), joint="curve")
    for x, y in ((92, 160), (184, 112)):
        d.ellipse([(x - 12) * s, (y - 12) * s, (x + 12) * s, (y + 12) * s], fill=CHECK)
    return img


def main() -> None:
    big = draw()
    big.resize((256, 256), Image.LANCZOS).save(OUT, sizes=[(n, n) for n in SIZES])
    print(f"Wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
