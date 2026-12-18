"""Generate the GitHub social preview card for Private Terminal.

Writes docs/social-preview/social-preview.png (1280x640), Obsidian-style:
dark rounded icon tile on the left, wordmark + one-line tagline on the right.

The PNG is uploaded to GitHub manually via
  Repo -> Settings -> General -> Social preview -> Edit -> Upload an image
(GitHub exposes no API/CLI for that setting).

Requires Pillow. Run from anywhere:
  python docs/social-preview/generate.py
"""

import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1280, 640
HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
ICON = REPO_ROOT / "src-tauri" / "icons" / "icon.png"
OUT = HERE / "social-preview.png"

WORDMARK = "Private Terminal"
TAGLINE = "Local-first market dashboard."

# Design tokens (src/styles/tokens.css)
BG = (10, 14, 20)        # --bg-base
SURFACE = (15, 20, 27)   # --bg-surface
BORDER = (31, 41, 55)    # --border-subtle
TEXT = (240, 244, 248)
CYAN = (0, 247, 255)     # --accent-cyan


def find_font(candidates):
    for path in candidates:
        p = Path(path)
        if p.exists():
            return str(p)
    raise FileNotFoundError(f"none of these fonts exist: {candidates}")


FONT_BOLD = find_font([
    r"C:\Windows\Fonts\segoeuib.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
])
FONT_REG = find_font([
    r"C:\Windows\Fonts\segoeui.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
])


def build():
    img = Image.new("RGB", (W, H), BG)

    # Subtle radial teal glow behind the icon
    glow = Image.new("L", (W, H), 0)
    gp = glow.load()
    cx, cy, rad = 330, 320, 640
    for y in range(H):
        dy = y - cy
        for x in range(W):
            dx = x - cx
            d = (dx * dx + dy * dy) ** 0.5
            if d < rad:
                gp[x, y] = int(34 * (1 - d / rad) ** 2)
    glow_img = Image.new("RGB", (W, H), (30, 110, 125))
    img = Image.composite(glow_img, img, glow.point(lambda v: v // 5))

    # Vignette
    vig = Image.new("L", (W, H), 0)
    vp = vig.load()
    for y in range(H):
        for x in range(W):
            nx = (x - W / 2) / (W / 2)
            ny = (y - H / 2) / (H / 2)
            d = min(1.0, (nx * nx + ny * ny) ** 0.5)
            vp[x, y] = int(70 * d ** 2.2)
    img = Image.composite(Image.new("RGB", (W, H), (3, 5, 8)), img, vig)

    # Fine grain
    random.seed(7)
    noise = Image.effect_noise((W, H), 14).convert("L")
    grain = noise.point(lambda v: max(0, min(255, 128 + (v - 128) // 6)))
    img = Image.blend(img, Image.merge("RGB", [grain] * 3), 0.10)

    draw = ImageDraw.Draw(img)

    f_word = ImageFont.truetype(FONT_BOLD, 86)
    f_tag = ImageFont.truetype(FONT_REG, 42)
    wb = draw.textbbox((0, 0), WORDMARK, font=f_word)
    tb = draw.textbbox((0, 0), TAGLINE, font=f_tag)
    ww, wh = wb[2] - wb[0], wb[3] - wb[1]
    tw, th = tb[2] - tb[0], tb[3] - tb[1]

    TILE = 300
    GAP = 74
    group_w = TILE + GAP + max(ww, tw)
    left = (W - group_w) // 2
    icon_x = left
    icon_y = (H - TILE) // 2
    text_x = icon_x + TILE + GAP

    # Icon tile with soft shadow
    tile = Image.new("RGBA", (TILE + 80, TILE + 80), (0, 0, 0, 0))
    shadow = Image.new("L", tile.size, 0)
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle((40, 48, 40 + TILE, 48 + TILE), radius=66, fill=150)
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    shadow_rgba = Image.new("RGBA", tile.size, (0, 0, 0, 0))
    shadow_rgba.putalpha(shadow)
    tile = Image.alpha_composite(tile, shadow_rgba)

    td = ImageDraw.Draw(tile)
    td.rounded_rectangle(
        (40, 40, 40 + TILE, 40 + TILE),
        radius=66,
        fill=SURFACE + (255,),
        outline=BORDER + (255,),
        width=2,
    )
    td.rounded_rectangle(
        (42, 42, 38 + TILE, 38 + TILE),
        radius=64,
        outline=(36, 48, 64, 255),
        width=1,
    )

    icon = Image.open(ICON).convert("RGBA")
    isize = 228
    icon = icon.resize((isize, isize), Image.LANCZOS)
    tile.alpha_composite(icon, (40 + (TILE - isize) // 2, 40 + (TILE - isize) // 2))
    img.paste(tile, (icon_x - 40, icon_y - 40), tile)

    # Text block, vertically centred as a unit
    block_h = wh + 30 + th
    ty0 = (H - block_h) // 2
    draw.text((text_x - wb[0], ty0 - wb[1]), WORDMARK, font=f_word, fill=TEXT)
    draw.text((text_x - tb[0], ty0 + wh + 30 - tb[1]), TAGLINE, font=f_tag, fill=CYAN)

    img.save(OUT, optimize=True)
    print(f"saved {OUT} {img.size} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    build()
