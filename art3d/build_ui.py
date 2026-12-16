"""화면 아이콘 굽기: python3 build_ui.py [이름...]  → out/ui_<이름>.png (기본 256px, order_box는 512)"""
import os, subprocess, sys, inspect
HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.environ.get("BLENDER_PY", sys.executable)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "ui"))
ONE = """
import sys; sys.path.insert(0, {here!r}); sys.path.insert(0, {ui!r})
from kit import reset, studio, render
reset()
import icons
icons.{name}()
studio()
render({out!r}, {px})
"""
names = sys.argv[1:] or ["coin", "star", "star_empty", "heart", "hint", "settings", "shop", "gift", "daily",
                         "collection", "decor", "lock", "flame", "chest", "noads", "order_box"]
os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
for n in names:
    out = os.path.join(HERE, "out", f"ui_{n}.png")
    px = int(os.environ.get("PX", "512" if n == "order_box" else "256"))
    r = subprocess.run([PY, "-c", ONE.format(here=HERE, ui=os.path.join(HERE, "ui"), name=n, out=out, px=px)],
                       capture_output=True, text=True)
    print("ok  " if r.returncode == 0 else "FAIL", out)
    if r.returncode:
        print(r.stderr[-1200:])
