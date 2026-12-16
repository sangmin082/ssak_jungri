"""art3d/out 의 3D 그림을 앱 에셋(Assets.xcassets)에 넣는다.

  python3 install.py            # item_*, room_*, ui_* 전부
  python3 install.py ui_ item_mug

용량을 줄인다: 벽(불투명)은 JPEG, 물건은 256px로 줄이고, 나머지 PNG는 pngquant(85-99)로 색을 줄인다.
"""
import glob, json, os, re, subprocess, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "SsakJungri", "Assets.xcassets")
prefixes = sys.argv[1:] or ["item_", "room_", "ui_"]

def imageset(name, filename):
    d = os.path.join(ASSETS, f"{name}.imageset")
    os.makedirs(d, exist_ok=True)
    for old in os.listdir(d):
        if old != "Contents.json" and old != filename:
            os.remove(os.path.join(d, old))
    json.dump({"images": [{"filename": filename, "idiom": "universal"}], "info": {"author": "xcode", "version": 1}},
              open(os.path.join(d, "Contents.json"), "w"), indent=2)
    return os.path.join(d, filename)

n = total = 0
for f in sorted(glob.glob(os.path.join(HERE, "out", "*.png"))):
    name = os.path.basename(f)[:-4]
    if not re.match(r"^(item|room|ui)_", name) or not any(name.startswith(p) for p in prefixes):
        continue
    im = Image.open(f)
    if re.match(r"^room_.*_wall_\d$", name):
        dst = imageset(name, name + ".jpg")
        im.convert("RGB").save(dst, quality=88, optimize=True, progressive=True)
    else:
        dst = imageset(name, name + ".png")
        if name.startswith("item_") and im.width > 256:
            im = im.resize((256, round(im.height * 256 / im.width)), Image.LANCZOS)
        im.save(dst, optimize=True)
        subprocess.run(["pngquant", "--quality", "85-99", "--speed", "1", "-f", "--ext", ".png", dst],
                       check=False)
    n += 1; total += os.path.getsize(dst)
print(f"{n}개, {total / 1e6:.1f} MB")
