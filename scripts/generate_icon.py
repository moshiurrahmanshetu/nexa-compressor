"""Regenerate resources/icons/nexa_compressor.ico (run once, optional)."""

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "resources" / "icons" / "nexa_compressor.ico"

S = 256
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle([8, 8, S - 8, S - 8], radius=48, fill=(38, 42, 52, 255))
d.rounded_rectangle(
    [8, 8, S - 8, S - 8], radius=48, outline=(90, 100, 120, 255), width=4
)
cy = S // 2
d.polygon(
    [(96, cy - 52), (140, cy), (96, cy + 52), (112, cy + 52), (156, cy),
     (112, cy - 52)],
    fill=(120, 190, 255, 255),
)
d.polygon(
    [(160, cy - 52), (116, cy), (160, cy + 52), (144, cy + 52), (100, cy),
     (144, cy - 52)],
    fill=(120, 190, 255, 255),
)
d.polygon([(128, cy - 18), (146, cy), (128, cy + 18), (110, cy)],
          fill=(240, 240, 245, 255))
img.save(OUT, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64),
                     (128, 128), (256, 256)])
print(f"Icon written to {OUT}")
