#!/usr/bin/env python3
"""Generate the Kaggle writeup thumbnail (1280x720 PNG) with stdlib + Pillow."""
from PIL import Image, ImageDraw, ImageFont
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "writeup" / "thumbnail.png"

W, H = 1280, 720
img = Image.new("RGB", (W, H), "#0f172a")
d = ImageDraw.Draw(img)
# subtle background bands
d.rectangle([0, 0, W, 190], fill="#111c35")
d.rectangle([0, 560, W, H], fill="#0b1224")

def font(size, bold=False):
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()

# title
d.text((64, 52), "alexandria", font=font(78, True), fill="#f8fafc")
d.text((64, 150), "verification-first engineering agent harness", font=font(34), fill="#93c5fd")

# three stat cards
cards = [
    ("Kimi K3.1 (8 tasks)", ".370 → .538", "v4 audit  →  v19 register+analysis", "#38bdf8"),
    ("Gemini 4 Neon (14 tasks)", ".656140", "final declared-model mean", "#34d399"),
    ("What we learned", "49 failures", "47 process / 2 numeric; 14/29 artifacts", "#fbbf24"),
]
y = 250
for label, big, sub, colour in cards:
    d.rectangle([64, y, 1216, y + 112], fill="#1e293b", outline=colour, width=3)
    d.text((92, y + 18), label, font=font(26, True), fill=colour)
    d.text((690, y + 14), big, font=font(48, True), fill="#f8fafc")
    d.text((92, y + 68), sub, font=font(22), fill="#cbd5e1")
    y += 132

d.text((64, 674), "commit 20f3342  ·  github.com/balojey/alexandria-ple  ·  PLE benchmark dev set", font=font(20), fill="#94a3b8")
OUT.parent.mkdir(parents=True, exist_ok=True)
img.save(OUT, optimize=True)
print(OUT, OUT.stat().st_size)
