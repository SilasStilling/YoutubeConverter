"""Generate assets/app.ico: a purple rounded square with a white play glyph.

Run once to (re)generate the committed icon:

    python scripts/make_icon.py

Requires Pillow (build-time only; not a runtime dependency of the app).
"""

from __future__ import annotations

import os

from PIL import Image, ImageDraw

PURPLE = (168, 85, 247, 255)   # #a855f7, matches theme.PRIMARY
WHITE = (255, 255, 255, 255)

SS = 1024          # supersample canvas for crisp edges
MARGIN = 80
RADIUS = 200


def render(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Purple rounded-square background.
    draw.rounded_rectangle(
        [MARGIN, MARGIN, size - MARGIN, size - MARGIN],
        radius=RADIUS,
        fill=PURPLE,
    )

    # Centered white "play" triangle.
    cx, cy = size / 2, size / 2
    w, h = size * 0.30, size * 0.34
    draw.polygon(
        [
            (cx - w / 2, cy - h / 2),
            (cx - w / 2, cy + h / 2),
            (cx + w / 1.5, cy),
        ],
        fill=WHITE,
    )
    return img


def main() -> None:
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_dir = os.path.join(here, "assets")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "app.ico")

    base = render(SS).resize((256, 256), Image.LANCZOS)
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    base.save(out, format="ICO", sizes=sizes)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
