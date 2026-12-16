"""물건 3D 그림 굽기.

  python build_items.py mug book       # 종류별로 1~5번
  python build_items.py mug:3          # 하나만
결과: art3d/out/item_<종류>_<번호>.png (512px, 투명, 바닥 가운데 정렬)
각 그림은 따로 프로세스에서 굽는다 (장면이 섞이지 않게).
"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
PY = os.environ.get("BLENDER_PY", sys.executable)

ONE = """
import sys, importlib; sys.path.insert(0, {here!r}); sys.path.insert(0, {items!r})
from kit import reset, studio, render
reset()
mod = importlib.import_module({cat!r})
getattr(mod, "v{v}")()
studio()
render({out!r}, {px})
"""

def main():
    os.makedirs(OUT, exist_ok=True)
    px = int(os.environ.get("PX", "512"))
    for arg in sys.argv[1:]:
        cat, _, only = arg.partition(":")
        for v in ([int(only)] if only else range(1, 6)):
            out = os.path.join(OUT, f"item_{cat}_{v}.png")
            code = ONE.format(here=HERE, items=os.path.join(HERE, "items"), cat=cat, v=v, out=out, px=px)
            r = subprocess.run([PY, "-c", code], capture_output=True, text=True)
            ok = r.returncode == 0 and os.path.exists(out)
            print(("ok  " if ok else "FAIL"), out)
            if not ok:
                print(r.stdout[-1500:], r.stderr[-1500:])

if __name__ == "__main__":
    main()
