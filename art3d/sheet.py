"""out/ 의 PNG를 한 장에 모아 본다: python3 sheet.py 결과.png [접두어...]  (Pillow)"""
import glob, os, sys
from PIL import Image, ImageDraw
out, prefixes = sys.argv[1], sys.argv[2:] or ["item_"]
files = sorted(f for f in glob.glob(os.path.join(os.path.dirname(__file__), "out", "*.png"))
               if any(os.path.basename(f).startswith(p) for p in prefixes))
cell, cols = 200, 8
rows = (len(files) + cols - 1) // cols
img = Image.new("RGB", (cols * cell, rows * (cell + 18)), (246, 238, 228))
d = ImageDraw.Draw(img)
for i, f in enumerate(files):
    x, y = (i % cols) * cell, (i // cols) * (cell + 18)
    im = Image.open(f).convert("RGBA").resize((cell - 10, cell - 10))
    img.paste(im, (x + 5, y + 5), im)
    d.text((x + 6, y + cell), os.path.basename(f)[5:-4], fill=(90, 70, 60))
img.save(out)
print(out, len(files))
