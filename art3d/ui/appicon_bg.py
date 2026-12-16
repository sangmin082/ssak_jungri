"""appicon_raw.png(투명) 위에 따뜻한 배경과 그림자를 깔아 1024 앱 아이콘을 만든다.
  python3 ui/appicon_bg.py raw.png out.png"""
import sys
from PIL import Image, ImageDraw, ImageFilter
raw = Image.open(sys.argv[1]).convert("RGBA")
raw = raw.crop(raw.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox())
N = 1024
bg = Image.new("RGBA", (N, N))
d = ImageDraw.Draw(bg)
top, bot = (255, 205, 120), (255, 128, 120)   # 복숭아 → 코랄
for y in range(N):
    t = y / (N - 1)
    d.line([(0, y), (N, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, bot)) + (255,))
# 가운데 은은한 빛
glow = Image.new("L", (N, N), 0)
ImageDraw.Draw(glow).ellipse((110, 60, 914, 864), fill=120)
glow = glow.filter(ImageFilter.GaussianBlur(120))
bg = Image.composite(Image.new("RGBA", (N, N), (255, 244, 230, 255)), bg, glow)
# 물건 크기 맞추기
s = min(900 / raw.width, 820 / raw.height)
raw = raw.resize((round(raw.width * s), round(raw.height * s)), Image.LANCZOS)
x = (N - raw.width) // 2
y = (N - raw.height) // 2 + 40
# 바닥 그림자
sh = Image.new("L", (N, N), 0)
ImageDraw.Draw(sh).ellipse((x + 40, y + raw.height - 40, x + raw.width - 40, y + raw.height + 40), fill=110)
sh = sh.filter(ImageFilter.GaussianBlur(28))
bg = Image.composite(Image.new("RGBA", (N, N), (170, 90, 70, 255)), bg, sh)
bg.alpha_composite(raw, (x, y))
bg.convert("RGB").save(sys.argv[2])
