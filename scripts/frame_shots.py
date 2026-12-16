#!/usr/bin/env python3
"""시뮬레이터 스크린샷에 배경과 문구를 입혀 App Store용(1320x2868)으로 만든다.

사용: frame_shots.py 원본폴더 글꼴.ttf  → docs/store/screens/*.png, docs/store/iap_review.png
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1320, 2868
SHOTS = [  # (원본 이름 앞부분, 문구, 배경 위, 배경 아래)
    ("2_play", "물건을 찾아\n상자에 쏙!", (255, 201, 58), (255, 128, 120)),
    ("1_home", "정리할수록\n방이 예뻐져요", (69, 207, 143), (79, 169, 255)),
    ("6_home_bedroom", "별을 모아\n내 방 꾸미기", (255, 111, 146), (167, 125, 255)),
    ("3_play_bedroom", "방마다 새로운\n물건이 가득", (79, 169, 255), (167, 125, 255)),
    ("4_home_kitchen", "거실, 침실, 부엌\n계속 열리는 방", (255, 201, 58), (69, 207, 143)),
]
LINE = (90, 54, 38)


def gradient(top, bottom):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    # 은은한 물방울 무늬
    dots = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dots)
    for i in range(18):
        x, y, r = (i * 397) % W, (i * 631) % H, 40 + (i * 37) % 90
        dd.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 28))
    img.paste(dots, (0, 0), dots)
    return img


def frame(src, text, top, bottom, font_path):
    bg = gradient(top, bottom)
    shot = Image.open(src).convert("RGB")
    shot = shot.crop((0, int(shot.height * 0.045), shot.width, shot.height))  # 상태 표시줄 잘라냄
    sw = int(W * 0.76)
    sh = int(shot.height * sw / shot.width)
    shot = shot.resize((sw, sh), Image.LANCZOS)
    x, y = (W - sw) // 2, H - sh - 110
    radius = 70
    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, sw, sh], radius, fill=255)
    # 그림자 + 테두리
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([x - 6, y + 14, x + sw + 6, y + sh + 30], radius + 8, fill=(60, 30, 20, 110))
    shadow = shadow.filter(ImageFilter.GaussianBlur(22))
    bg.paste(shadow, (0, 0), shadow)
    d = ImageDraw.Draw(bg)
    d.rounded_rectangle([x - 16, y - 16, x + sw + 16, y + sh + 16], radius + 16, fill=(255, 249, 238), outline=LINE, width=8)
    bg.paste(shot, (x, y), mask)
    # 문구
    font = ImageFont.truetype(font_path, 150)
    lines = text.split("\n")
    ty = 150
    for line in lines:
        w = d.textlength(line, font=font)
        tx = (W - w) / 2
        d.text((tx, ty + 10), line, font=font, fill=LINE)
        d.text((tx, ty), line, font=font, fill="white", stroke_width=10, stroke_fill=LINE)
        ty += 180
    return bg


def main():
    src_dir, font = sys.argv[1], sys.argv[2]
    root = os.path.join(os.path.dirname(__file__), "..", "docs", "store")
    out = os.path.join(root, "screens")
    os.makedirs(out, exist_ok=True)
    files = os.listdir(src_dir)
    pick = lambda prefix: next(os.path.join(src_dir, f) for f in sorted(files) if f.startswith(prefix) and f.endswith(".png"))  # noqa: E731
    for n, (prefix, text, top, bottom) in enumerate(SHOTS, 1):
        frame(pick(prefix), text, top, bottom, font).save(os.path.join(out, f"{n:02d}.png"), optimize=True)
        print("만듦", n, prefix)
    Image.open(pick("7_shop")).convert("RGB").save(os.path.join(root, "iap_review.png"), optimize=True)


if __name__ == "__main__":
    main()
