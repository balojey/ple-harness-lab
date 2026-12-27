#!/usr/bin/env python3
"""Generate the Kaggle writeup thumbnail (560x280 PNG) with Pillow."""
from PIL import Image, ImageDraw, ImageFont
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "writeup" / "thumbnail.png"

W, H = 560, 280
img = Image.new("RGB", (W, H), "#0f172a")
d = ImageDraw.Draw(img)
d.rectangle([0, 0, W, 82], fill="#111c35")
d.rectangle([0, 230, W, H], fill="#0b1224")


def font(size, bold=False):
    path = ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
            if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


d.text((22, 12), "alexandria", font=font(38, True), fill="#f8fafc")
d.text((23, 55), "verification-first engineering agent harness",
       font=font(15), fill="#93c5fd")

cards = [
    ("Kimi K3.1 (8 tasks)", ".370 → .538", "v4 audit  →  v19 register+analysis", "#38bdf8"),
    ("Gemini 4 Neon (14 tasks)", ".656140", "final declared-model mean", "#34d399"),
]
y = 96
for label, big, sub, colour in cards:
    d.rectangle([20, y, 540, y + 58], fill="#1e293b", outline=colour, width=2)
    d.text((34, y + 7), label, font=font(14, True), fill=colour)
    d.text((325, y + 3), big, font=font(27, True), fill="#f8fafc")
    d.text((34, y + 31), sub, font=font(11), fill="#cbd5e1")
    y += 66

d.text((22, 246), "49 failures: 47 process / 2 numeric  ·  14/29 artifacts",
       font=font(11), fill="#cbd5e1")
d.text((22, 262), "commit 20f3342  ·  github.com/balojey/alexandria-ple",
       font=font(10), fill="#94a3b8")

OUT.parent.mkdir(parents=True, exist_ok=True)
img.save(OUT, optimize=True)
print(OUT, OUT.stat().st_size)
