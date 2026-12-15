#!/usr/bin/env python3
"""주방 방 그림 레이어를 SVG로 만든다 → art/room/kitchen_<슬롯>_<스타일>.svg

방: 주방 / 주인: 요리하는 할머니 순자
캔버스 1000×1350 (벽 0~660, 바닥 660~1350). 레이어는 모두 같은 크기, 투명 배경.
스타일 0은 '낡은 상태'(꾸미기 전), 1~3은 고를 수 있는 꾸민 상태.
가구의 위치·모양은 스타일과 상관없이 같다 → 물건 놓는 자리(Engine/Rooms.swift)가 변하지 않는다.

물건 놓는 자리 (물건 바닥 가운데 점 기준)
  창턱 y≈390 (x 290~570) · 선반 위 y≈248 / 아래 칸 y≈408 (x 620~750)
  냉장고 위 y≈170 (x 800~955) · 조리대 y≈530 (x 30~770)
  식탁 위 y≈965 (x 345~655) · 바닥
"""
import pathlib

W, H = 1000, 1350
INK = "#4a3426"
OUT = pathlib.Path(__file__).resolve().parent.parent / "room"


def svg(body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">\n'
            f'<g stroke-linejoin="round" stroke-linecap="round">\n{body}\n</g>\n</svg>\n')


def S(w=5):
    return f'stroke="{INK}" stroke-width="{w}"'


def flower(x, y, r, petal, center="#ffd36e", n=5, stroke=True):
    b = ''
    for a in range(n):
        b += (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{petal}" '
              f'{S(2.5) if stroke else ""} transform="rotate({a*360/n} {x} {y}) translate(0 -{r*1.15:.1f})"/>')
    b += f'<circle cx="{x}" cy="{y}" r="{r*0.75:.1f}" fill="{center}" {S(2.5) if stroke else ""}/>'
    return b


def lemon(x, y, r=11):
    return (f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r*0.78:.1f}" fill="#ffe066" {S(2.5)}/>'
            f'<path d="M{x+r*0.2} {y-r*0.75} q4 -9 12 -8 q-3 8 -12 8 z" fill="#7cc490" {S(2)}/>'
            f'<ellipse cx="{x-r*0.35:.1f}" cy="{y-r*0.25:.1f}" rx="{r*0.3:.1f}" ry="{r*0.18:.1f}" fill="#fff" opacity=".7"/>')


def heart(x, y, r, fill, w=3):
    return (f'<path d="M{x} {y+r} C{x-r*2} {y-r*0.2} {x-r} {y-r*1.6} {x} {y-r*0.5} '
            f'C{x+r} {y-r*1.6} {x+r*2} {y-r*0.2} {x} {y+r} Z" fill="{fill}" {S(w)}/>')


# ───────────── 벽 (위는 칠, 아래 y 380~650은 타일 백스플래시) ─────────────
TILE_Y0 = 380


def wall(v):
    base = ["#d6ccb8", "#fbe9d2", "#d7efe3", "#fff1b8"][v]
    deep = ["#c6baa3", "#f3d9bc", "#c1e4d2", "#fbe08a"][v]
    b = f'<rect x="0" y="0" width="{W}" height="660" fill="{base}"/>'
    if v == 0:  # 기름 얼룩과 금
        b += f'<ellipse cx="140" cy="380" rx="90" ry="36" fill="{deep}"/>'
        b += f'<ellipse cx="700" cy="120" rx="70" ry="40" fill="{deep}"/>'
        b += f'<path d="M600 20 L620 70 L600 100 L630 150" fill="none" {S(4)} opacity=".55"/>'
    elif v == 1:  # 작은 하트 도트
        for row, y in enumerate(range(40, TILE_Y0, 70)):
            for x in range(35 + (35 if row % 2 else 0), W, 70):
                b += f'<path d="M{x} {y+6} C{x-14} {y-2} {x-7} {y-13} {x} {y-5} C{x+7} {y-13} {x+14} {y-2} {x} {y+6} Z" fill="{deep}"/>'
    elif v == 2:  # 세로 줄무늬
        for x in range(0, W, 56):
            b += f'<rect x="{x}" y="0" width="22" height="{TILE_Y0}" fill="{deep}"/>'
    else:  # 레몬 무늬
        for row, y in enumerate(range(45, TILE_Y0, 90)):
            for x in range(45 + (50 if row % 2 else 0), W, 100):
                b += f'<ellipse cx="{x}" cy="{y}" rx="13" ry="10" fill="#ffffff" opacity=".85"/>'
                b += f'<ellipse cx="{x+12}" cy="{y-9}" rx="7" ry="4" fill="#bfe6b0" transform="rotate(-30 {x+12} {y-9})"/>'
    # 백스플래시 타일
    ty0, ty1 = TILE_Y0, 652
    if v == 0:  # 누런 네모 타일, 깨지고 빠진 칸
        b += f'<rect x="0" y="{ty0}" width="{W}" height="{ty1-ty0}" fill="#cfc6b2"/>'
        for y in range(ty0, ty1, 46):
            b += f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="#b3a993" stroke-width="4"/>'
        for x in range(0, W, 46):
            b += f'<line x1="{x}" y1="{ty0}" x2="{x}" y2="{ty1}" stroke="#b3a993" stroke-width="4"/>'
        b += f'<rect x="598" y="{ty0+46}" width="46" height="46" fill="#a89f8a"/>'
        b += f'<path d="M230 {ty0+10} l20 30 l-14 20 l18 26" fill="none" {S(3)} opacity=".6"/>'
        b += f'<ellipse cx="420" cy="{ty0+40}" rx="60" ry="20" fill="#bdb196" opacity=".7"/>'
    elif v == 1:  # 하얀 서브웨이 타일, 복숭아색 줄눈
        b += f'<rect x="0" y="{ty0}" width="{W}" height="{ty1-ty0}" fill="#f6d7c0"/>'
        for row, y in enumerate(range(ty0, ty1, 34)):
            for x in range(-40 if row % 2 else 0, W, 80):
                b += f'<rect x="{x+3}" y="{y+3}" width="74" height="28" rx="6" fill="#fffaf0"/>'
                b += f'<rect x="{x+10}" y="{y+7}" width="22" height="5" rx="2.5" fill="#ffffff"/>'
    elif v == 2:  # 하늘 꽃 타일
        b += f'<rect x="0" y="{ty0}" width="{W}" height="{ty1-ty0}" fill="#bcdcf0"/>'
        for row, y in enumerate(range(ty0, ty1, 68)):
            for col, x in enumerate(range(0, W, 68)):
                b += f'<rect x="{x+3}" y="{y+3}" width="62" height="62" rx="5" fill="#ffffff"/>'
                cx, cy = x + 34, y + 34
                b += f'<path d="M{cx} {cy-20} L{cx+8} {cy} L{cx} {cy+20} L{cx-8} {cy} Z" fill="#8ec5ff"/>'
                b += f'<path d="M{cx-20} {cy} L{cx} {cy-8} L{cx+20} {cy} L{cx} {cy+8} Z" fill="#8ec5ff"/>'
                b += f'<circle cx="{cx}" cy="{cy}" r="6" fill="#ffd36e"/>'
                for qx, qy in ((x + 3, y + 3), (x + 65, y + 3), (x + 3, y + 65), (x + 65, y + 65)):
                    b += f'<circle cx="{qx}" cy="{qy}" r="7" fill="#d4ecf8"/>'
    else:  # 노랑/하양 체크 타일
        for row, y in enumerate(range(ty0, ty1, 46)):
            for col, x in enumerate(range(0, W, 46)):
                c = "#ffd36e" if (row + col) % 2 else "#fffaf0"
                b += f'<rect x="{x}" y="{y}" width="46" height="46" fill="{c}"/>'
    # 타일 위 몰딩 + 걸레받이
    trim = "#bfb39e" if v == 0 else "#fffaf0"
    b += f'<rect x="-10" y="{ty0-12}" width="{W+20}" height="14" fill="{trim}" {S(4)}/>'
    b += f'<rect x="-10" y="640" width="{W+20}" height="24" fill="{trim}" {S(4)}/>'
    return b


# ───────────── 바닥 ─────────────
def floor(v):
    b = ''
    if v == 0:  # 낡은 장판, 들뜬 이음매
        b += f'<rect x="0" y="660" width="{W}" height="{H-660}" fill="#b9ad97"/>'
        for row, y in enumerate(range(660, H, 90)):
            for col, x in enumerate(range(0, W, 90)):
                if (row + col) % 2:
                    b += f'<rect x="{x}" y="{y}" width="90" height="90" fill="#ab9f89"/>'
        b += f'<path d="M80 1250 l40 12 l-14 24 l30 8" fill="none" stroke="#857963" stroke-width="5"/>'
        b += f'<path d="M860 1120 l-30 20 l20 18" fill="none" stroke="#857963" stroke-width="5"/>'
        b += f'<ellipse cx="300" cy="1300" rx="80" ry="18" fill="#9e927c" opacity=".7"/>'
    elif v == 1:  # 원목 마루
        b += f'<rect x="0" y="660" width="{W}" height="{H-660}" fill="#e3b07a"/>'
        for i, y in enumerate(range(660, H, 64)):
            b += f'<rect x="0" y="{y+48}" width="{W}" height="16" fill="#d7a068"/>'
            b += f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="#c48a52" stroke-width="4"/>'
            for x in range((i % 3) * 130 + 70, W, 390):
                b += f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y+64}" stroke="#c48a52" stroke-width="4"/>'
    elif v == 2:  # 테라코타 육각처럼 보이는 엇갈린 타일
        b += f'<rect x="0" y="660" width="{W}" height="{H-660}" fill="#f1d3bf"/>'
        for row, y in enumerate(range(660, H, 70)):
            for x in range(-60 if row % 2 else 0, W, 120):
                b += f'<rect x="{x+4}" y="{y+4}" width="112" height="62" rx="12" fill="#e8a586"/>'
                b += f'<rect x="{x+14}" y="{y+12}" width="40" height="8" rx="4" fill="#f2bea4"/>'
    else:  # 하늘/하양 다이아 체크
        b += f'<rect x="0" y="660" width="{W}" height="{H-660}" fill="#fffaf0"/>'
        for row, y in enumerate(range(660, H + 60, 60)):
            for x in range(-60 if row % 2 else 0, W + 60, 120):
                b += f'<polygon points="{x+60},{y-30} {x+120},{y} {x+60},{y+30} {x},{y}" fill="#bfe1f7"/>'
        b += f'<rect x="0" y="600" width="{W}" height="60" fill="none"/>'
    b += f'<rect x="0" y="660" width="{W}" height="14" fill="#000" opacity=".08"/>'
    return b


# ───────────── 창문 (조리대 위, 창턱 윗면 y=392) ─────────────
def window(v):
    x0, y0, x1, y1 = 300, 100, 560, 362
    sky = "#c9ddd8" if v == 0 else "#bfe6ff"
    b = f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="8" fill="{sky}"/>'
    b += f'<ellipse cx="370" cy="160" rx="40" ry="20" fill="#ffffff"/><ellipse cx="400" cy="150" rx="30" ry="22" fill="#ffffff"/>'
    b += f'<ellipse cx="500" cy="350" rx="90" ry="60" fill="{"#a8b89a" if v == 0 else "#8fd3a0"}"/>'
    b += f'<ellipse cx="340" cy="365" rx="70" ry="45" fill="{"#9aab8c" if v == 0 else "#7cc490"}"/>'
    if v == 0:  # 뿌연 유리
        b += f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="#d9d2c0" opacity=".45"/>'
        b += f'<path d="M{x0+20} {y0+30} l40 30 l-20 40" fill="none" stroke="#fffaf0" stroke-width="3" opacity=".8"/>'
    else:
        b += f'<path d="M{x0+30} {y0+40} l30 -24 M{x0+30} {y0+70} l60 -50" stroke="#ffffff" stroke-width="8" opacity=".6"/>'
    frame = ["#a49a8c", "#fffaf0", "#fffaf0", "#fffaf0"][v]
    b += f'<rect x="{x0-12}" y="{y0-12}" width="{x1-x0+24}" height="{y1-y0+24}" rx="12" fill="none" stroke="{frame}" stroke-width="16"/>'
    b += f'<rect x="{x0-20}" y="{y0-20}" width="{x1-x0+40}" height="{y1-y0+40}" rx="16" fill="none" {S(5)}/>'
    b += f'<rect x="{x0-4}" y="{y0-4}" width="{x1-x0+8}" height="{y1-y0+8}" rx="8" fill="none" {S(4)}/>'
    mx = (x0 + x1) // 2
    b += f'<rect x="{mx-6}" y="{y0}" width="12" height="{y1-y0}" fill="{frame}" {S(3)}/>'
    # 창턱 (물건 놓는 자리)
    b += f'<rect x="{x0-36}" y="{y1+28}" width="{x1-x0+72}" height="22" rx="6" fill="{frame}" {S(5)}/>'
    b += f'<rect x="{x0-28}" y="{y1+48}" width="{x1-x0+56}" height="10" rx="4" fill="#000" opacity=".1"/>'
    if v == 0:  # 테이프 붙은 깨진 유리 + 누렇게 바랜 찢어진 커튼
        b += f'<path d="M{x1-60} {y0+20} l-20 30 l24 14 l-30 40" fill="none" {S(3)}/>'
        b += f'<rect x="{x1-80}" y="{y0+40}" width="50" height="14" fill="#e6d9a8" opacity=".9" transform="rotate(35 {x1-55} {y0+47})"/>'
        b += f'<rect x="{x1-82}" y="{y0+40}" width="50" height="14" fill="#e6d9a8" opacity=".9" transform="rotate(-35 {x1-57} {y0+47})"/>'
        b += f'<line x1="{x0-20}" y1="{y0+150}" x2="{x1+20}" y2="{y0+156}" stroke="#7d7264" stroke-width="6"/>'
        cur = (f'M{x0-6} {y0+150} L{mx-10} {y0+152} L{mx-14} {y0+230} L{mx-40} {y0+250} '
               f'L{mx-70} {y0+226} L{x0+30} {y0+250} L{x0-4} {y0+232} Z')
        b += f'<path d="{cur}" fill="#cbbf9e" {S(4)}/>'
        b += f'<circle cx="{x0+40}" cy="{y0+200}" r="10" fill="#b5a985"/>'
        b += f'<ellipse cx="{mx+60}" cy="{y0+160}" rx="40" ry="10" fill="#cbbf9e" {S(3)} transform="rotate(8 {mx+60} {y0+160})"/>'
        return b
    # 위쪽 짧은 덮개(밸런스) + 아래 카페 커튼 두 장
    col, deep, rod = [None, ("#ff8f8f", "#e86f6f", "#c98f5a"),
                      ("#fff3c4", "#f2dc8a", "#fffaf0"),
                      ("#a9e0c8", "#86cbb0", "#f7a8b8")][v]
    b += f'<rect x="{x0-44}" y="{y0+148}" width="{x1-x0+88}" height="10" rx="5" fill="{rod}" {S(3)}/>'
    for side in (0, 1):
        if side == 0:
            p = f'M{x0-26} {y0+152} L{mx-4} {y0+152} Q{mx-20} {y0+210} {mx-10} {y1+12} L{x0-26} {y1+12} Z'
        else:
            p = f'M{x1+26} {y0+152} L{mx+4} {y0+152} Q{mx+20} {y0+210} {mx+10} {y1+12} L{x1+26} {y1+12} Z'
        b += f'<path d="{p}" fill="{col}" {S(4)}/>'
        if v == 1:  # 깅엄
            xa, xb = (x0 - 22, mx - 14) if side == 0 else (mx + 14, x1 + 22)
            for gx in range(xa + 6, xb, 22):
                b += f'<rect x="{gx}" y="{y0+158}" width="10" height="{y1-y0-148}" fill="#ffffff" opacity=".45"/>'
            for gy in range(y0 + 166, y1 + 6, 22):
                b += f'<rect x="{xa}" y="{gy}" width="{xb-xa}" height="10" fill="#ffffff" opacity=".45"/>'
        elif v == 2:  # 레이스 구멍
            xa, xb = (x0 - 16, mx - 22) if side == 0 else (mx + 22, x1 + 16)
            for gy in range(y0 + 176, y1, 36):
                for gx in range(xa + 12, xb - 4, 30):
                    b += f'<circle cx="{gx}" cy="{gy}" r="6" fill="#ffffff" stroke="{deep}" stroke-width="2"/>'
        else:  # 작은 꽃
            xa, xb = (x0 - 16, mx - 22) if side == 0 else (mx + 22, x1 + 16)
            for k, gy in enumerate(range(y0 + 180, y1, 44)):
                for gx in range(xa + 14 + (k % 2) * 18, xb - 6, 38):
                    b += flower(gx, gy, 5, "#ffffff", "#f7a8b8", stroke=False)
    # 밸런스(위 덮개)
    top = y0 - 30
    sc = ''
    n = 8
    wv = (x1 - x0 + 100) / n
    for i in range(n):
        sx = x0 - 50 + i * wv
        sc += f' Q{sx+wv/2:.1f} {top+92} {sx+wv:.1f} {top+68}'
    b += f'<path d="M{x0-50} {top} L{x1+50} {top} L{x1+50} {top+68} L{x0-50} {top+68}" fill="none"/>'
    b += f'<path d="M{x0-50} {top} L{x1+50} {top} L{x1+50} {top+68}{"".join([])} L{x1+50} {top+68} Z" fill="none"/>'
    val = f'M{x0-50} {top} L{x1+50} {top} L{x1+50} {top+68}'
    for i in range(n - 1, -1, -1):
        sx = x0 - 50 + i * wv
        val += f' Q{sx+wv/2:.1f} {top+92} {sx:.1f} {top+68}'
    val += ' Z'
    b += f'<path d="{val}" fill="{col}" {S(4)}/>'
    b += f'<rect x="{x0-50}" y="{top+6}" width="{x1-x0+100}" height="8" fill="{deep}"/>'
    if v == 1:
        for gx in range(x0 - 40, x1 + 50, 22):
            b += f'<rect x="{gx}" y="{top+14}" width="10" height="56" fill="#ffffff" opacity=".45"/>'
        b += f'<rect x="{x0-50}" y="{top+30}" width="{x1-x0+100}" height="10" fill="#ffffff" opacity=".45"/>'
    elif v == 2:
        for i in range(n):
            sx = x0 - 50 + i * wv + wv / 2
            b += f'<circle cx="{sx:.1f}" cy="{top+74}" r="6" fill="#ffffff" stroke="{deep}" stroke-width="2"/>'
        b += lemon(mx, top + 40, 13)
    else:
        for i in range(n):
            sx = x0 - 50 + i * wv + wv / 2
            b += flower(sx, top + 40, 6, "#ffffff", "#f7a8b8", stroke=False)
    b += f'<rect x="{x0-60}" y="{top-8}" width="{x1-x0+120}" height="12" rx="6" fill="{rod}" {S(3)}/>'
    return b


# ───────────── 위 수납장 (왼쪽 벽, x 20~250, y 60~330) ─────────────
def cabinet(v):
    x0, y0, x1, y1 = 22, 64, 252, 330
    col, deep, knob = [("#b3a790", "#9e927b", "#7d7264"), ("#fffaf0", "#eadfce", "#c98f5a"),
                       ("#a9e0c8", "#86cbb0", "#fffaf0"), ("#ffc2cf", "#f5a3b6", "#ffd36e")][v]
    b = f'<rect x="{x0+6}" y="{y1-4}" width="{x1-x0-12}" height="14" fill="#000" opacity=".1"/>'
    b += f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="8" fill="{deep}" {S(5)}/>'
    b += f'<rect x="{x0-10}" y="{y0-16}" width="{x1-x0+20}" height="20" rx="6" fill="{col}" {S(5)}/>'
    mx = (x0 + x1) // 2
    doors = [(x0 + 8, mx - 3), (mx + 3, x1 - 8)]
    for i, (a, c) in enumerate(doors):
        dy0, dy1 = y0 + 10, y1 - 10
        tr = ''
        if v == 0 and i == 1:  # 한쪽 문짝이 비뚤게 처짐
            tr = f' transform="rotate(4 {a} {dy0})"'
        b += f'<g{tr}><rect x="{a}" y="{dy0}" width="{c-a}" height="{dy1-dy0}" rx="6" fill="{col}" {S(4)}/>'
        if v == 2:  # 유리문 안의 접시
            b += f'<rect x="{a+14}" y="{dy0+16}" width="{c-a-28}" height="{dy1-dy0-32}" rx="6" fill="#e6f6ff" {S(3)}/>'
            b += f'<line x1="{a+14}" y1="{(dy0+dy1)//2}" x2="{c-14}" y2="{(dy0+dy1)//2}" {S(3)}/>'
            for k, px in enumerate(range(a + 28, c - 18, 26)):
                b += f'<circle cx="{px}" cy="{(dy0+dy1)//2-24}" r="16" fill="{["#ffb3c1","#ffd36e","#fffaf0"][k%3]}" {S(2.5)}/>'
            for k, px in enumerate(range(a + 26, c - 20, 30)):
                b += f'<path d="M{px-10} {dy1-50} L{px+10} {dy1-50} L{px+7} {dy1-24} L{px-7} {dy1-24} Z" fill="{["#8ec5ff","#fffaf0","#ff8f8f"][k%3]}" {S(2.5)}/>'
            b += f'<path d="M{a+22} {dy0+30} l18 -10" stroke="#ffffff" stroke-width="5"/>'
        else:
            b += f'<rect x="{a+12}" y="{dy0+14}" width="{c-a-24}" height="{dy1-dy0-28}" rx="5" fill="none" stroke="{deep}" stroke-width="5"/>'
        if v == 3:  # 하트 무늬
            b += heart((a + c) / 2, (dy0 + dy1) / 2 - 4, 13, "#ffffff", 2.5)
        if v == 1:
            b += f'<rect x="{a+20}" y="{dy0+24}" width="10" height="70" rx="5" fill="#ffffff" opacity=".7"/>'
        kx = c - 16 if i == 0 else a + 16
        if v == 0 and i == 0:
            pass  # 손잡이 빠짐
        elif v == 3:
            b += heart(kx, dy1 - 50, 6, knob, 2.5)
        else:
            b += f'<circle cx="{kx}" cy="{dy1-46}" r="8" fill="{knob}" {S(3)}/>'
        b += '</g>'
    if v == 0:
        b += f'<path d="M{x0+30} {y0+60} l14 26 l-10 18" fill="none" {S(3)} opacity=".6"/>'
        b += f'<path d="M{x0+150} {y0-14} q20 30 6 60" fill="none" stroke="#9e927b" stroke-width="2"/>'  # 거미줄
        b += f'<path d="M{x1+10} {y0-6} l-40 0 m40 0 l-30 30 m30 -30 l0 40 m-14 -14 q-10 6 -14 -10" fill="none" stroke="#8a7c6a" stroke-width="2"/>'
    if v == 3:  # 위에 물결 장식
        for sx in range(x0 - 10, x1 + 10, 25):
            b += f'<path d="M{sx} {y0+4} q12.5 18 25 0" fill="#ffffff" {S(3)}/>'
    if v == 1:  # 잎사귀 몰딩 장식 대신 나무 띠
        b += f'<rect x="{x0-10}" y="{y0-16}" width="{x1-x0+20}" height="8" rx="4" fill="#d9a46c"/>'
    return b


# ───────────── 조리대 (윗면 y 520~540, x 0~770) ─────────────
CTOP = 520


def counter(v):
    x0, x1 = -10, 772
    top, edge, body, door, deep, toe = [
        ("#c2b9a6", "#a99f8b", "#b3a790", "#c2b59c", "#9e927b", "#6f6555"),
        ("#e2b07a", "#c98f5a", "#fffaf0", "#fffaf0", "#eadfce", "#b8804a"),
        ("#f5f3ee", "#dcd8cf", "#a9e0c8", "#bfead6", "#86cbb0", "#6fb597"),
        ("#ffd0da", "#f5a3b6", "#fff1b8", "#fff6d0", "#f3dc8a", "#e0bc5a"),
    ][v]
    y = CTOP
    b = ''
    # 몸통
    b += f'<rect x="{x0}" y="{y+30}" width="{x1-x0}" height="{772-y-30}" fill="{body}" {S(5)}/>'
    b += f'<rect x="{x0}" y="758" width="{x1-x0}" height="20" fill="{toe}" {S(4)}/>'
    # 오븐 (x 40~240)
    ox0, ox1 = 40, 240
    oven = ["#9c9484", "#fffaf0", "#fffaf0", "#fffaf0"][v]
    b += f'<rect x="{ox0}" y="{y+44}" width="{ox1-ox0}" height="{748-y-44}" rx="8" fill="{oven}" {S(4)}/>'
    for k, kx in enumerate(range(ox0 + 30, ox1, 46)):
        kc = "#6f6555" if v == 0 else ["", "#c98f5a", "#86cbb0", "#f7a8b8"][v]
        if not (v == 0 and k == 2):
            b += f'<circle cx="{kx}" cy="{y+62}" r="9" fill="{kc}" {S(3)}/>'
    b += f'<rect x="{ox0+16}" y="{y+84}" width="{ox1-ox0-32}" height="{748-y-84-18}" rx="10" fill="{"#5e584e" if v == 0 else "#4a3f3a"}" {S(4)}/>'
    b += f'<rect x="{ox0+30}" y="{y+100}" width="{ox1-ox0-60}" height="{748-y-84-50}" rx="8" fill="{"#7a7264" if v == 0 else "#6d5f58"}"/>'
    b += f'<path d="M{ox0+40} {y+112} l26 -0 M{ox0+40} {y+124} l14 0" stroke="#ffffff" stroke-width="5" opacity=".4"/>'
    b += f'<rect x="{ox0+40}" y="{y+72}" width="{ox1-ox0-80}" height="10" rx="5" fill="{"#7d7264" if v == 0 else "#d9d2c6"}" {S(3)}/>'
    # 문짝 + 서랍 (x 250~770)
    doors = [(258, 380), (388, 510), (518, 640), (648, 764)]
    for i, (a, c) in enumerate(doors):
        b += f'<rect x="{a}" y="{y+44}" width="{c-a}" height="40" rx="6" fill="{door}" {S(4)}/>'
        b += f'<rect x="{(a+c)//2-18}" y="{y+59}" width="36" height="9" rx="4.5" fill="{deep}" {S(3)}/>'
        b += f'<rect x="{a}" y="{y+92}" width="{c-a}" height="{748-y-92}" rx="6" fill="{door}" {S(4)}/>'
        b += f'<rect x="{a+12}" y="{y+104}" width="{c-a-24}" height="{748-y-116}" rx="5" fill="none" stroke="{deep}" stroke-width="5"/>'
        kx = c - 18 if i % 2 == 0 else a + 18
        if v == 3:
            b += heart(kx, y + 120, 6, "#f7a8b8", 2.5)
        else:
            b += f'<circle cx="{kx}" cy="{y+122}" r="7" fill="{["#7d7264", "#c98f5a", "#fffaf0", "#f7a8b8"][v]}" {S(3)}/>'
        if v == 2:  # 가운데 작은 창살 무늬
            b += f'<line x1="{(a+c)//2}" y1="{y+112}" x2="{(a+c)//2}" y2="{740}" stroke="{deep}" stroke-width="4"/>'
        if v == 1:
            b += f'<rect x="{a+18}" y="{y+112}" width="8" height="60" rx="4" fill="#ffffff" opacity=".8"/>'
    if v == 0:  # 망가진 문짝, 얼룩
        b += f'<g transform="rotate(-6 518 {y+92})"><rect x="518" y="{y+92}" width="122" height="{748-y-92}" rx="6" fill="#cdbfa3" {S(4)}/></g>'
        b += f'<path d="M300 {y+150} l18 30 l-12 22" fill="none" {S(3)} opacity=".6"/>'
        b += f'<ellipse cx="700" cy="{y+200}" rx="30" ry="14" fill="#9e927b" opacity=".7"/>'
    if v == 3:  # 체리 장식
        for cx in (319, 449, 579, 706):
            b += f'<path d="M{cx-8} {y+186} q4 -24 14 -30 q-2 18 10 30" fill="none" stroke="#5aa86e" stroke-width="3"/>'
            b += f'<circle cx="{cx-8}" cy="{y+192}" r="7" fill="#ff8f8f" {S(2.5)}/><circle cx="{cx+16}" cy="{y+192}" r="7" fill="#ff8f8f" {S(2.5)}/>'
    # 상판: 윗면 + 앞 모서리
    b += f'<rect x="{x0}" y="{y}" width="{x1-x0+4}" height="22" fill="{top}" {S(5)}/>'
    b += f'<rect x="{x0}" y="{y+18}" width="{x1-x0+4}" height="18" rx="3" fill="{edge}" {S(5)}/>'
    if v == 2:  # 대리석 결
        b += f'<path d="M40 {y+6} q40 10 80 2 t100 6 M420 {y+14} q30 -8 70 0 t80 -4" fill="none" stroke="#c9c3b6" stroke-width="2.5"/>'
    if v == 1:
        b += f'<rect x="20" y="{y+4}" width="200" height="5" rx="2.5" fill="#ffffff" opacity=".45"/>'
    if v == 3:
        for sx in range(0, 772, 30):
            b += f'<circle cx="{sx+15}" cy="{y+27}" r="4" fill="#ffffff" opacity=".8"/>'
    if v == 0:  # 이 빠진 모서리
        b += f'<path d="M600 {y+18} l12 10 l14 -10 Z" fill="#6f6555"/>'
    # 화구 2개 (오븐 위)
    for bx in (90, 190):
        b += f'<ellipse cx="{bx}" cy="{y+9}" rx="36" ry="7" fill="{"#5e584e" if v == 0 else "#4a3f3a"}"/>'
        b += f'<ellipse cx="{bx}" cy="{y+9}" rx="20" ry="3.5" fill="none" stroke="{"#8a8070" if v == 0 else "#a08c80"}" stroke-width="3"/>'
    # 개수대 (x 340~520) + 수도꼭지
    sx0, sx1 = 330, 520
    b += f'<rect x="{sx0}" y="{y+3}" width="{sx1-sx0}" height="12" rx="6" fill="{"#8f8778" if v == 0 else "#b9c6cc"}" {S(3)}/>'
    tap = ["#8c8577", "#d8dfe3", "#d8dfe3", "#ffb3c1"][v]
    fx = 425
    b += f'<path d="M{fx} {y} L{fx} {y-56} Q{fx} {y-76} {fx+22} {y-76} Q{fx+42} {y-76} {fx+42} {y-56} L{fx+42} {y-46}" fill="none" {S(14)}/>'
    b += f'<path d="M{fx} {y} L{fx} {y-56} Q{fx} {y-76} {fx+22} {y-76} Q{fx+42} {y-76} {fx+42} {y-56} L{fx+42} {y-46}" fill="none" stroke="{tap}" stroke-width="6"/>'
    b += f'<rect x="{fx-30}" y="{y-14}" width="20" height="14" rx="4" fill="{tap}" {S(3)}/>'
    b += f'<rect x="{fx+52}" y="{y-14}" width="20" height="14" rx="4" fill="{tap}" {S(3)}/>'
    b += f'<rect x="{fx-12}" y="{y-6}" width="24" height="8" rx="3" fill="{tap}" {S(3)}/>'
    if v == 0:  # 새는 물방울
        b += f'<path d="M{fx+42} {y-36} q-5 8 0 10 q5 -2 0 -10 z" fill="#8ec5ff" {S(2)}/>'
    return b


# ───────────── 냉장고 (오른쪽, x 780~975, 윗면 y=170) ─────────────
def fridge(v):
    x0, y0, x1, y1 = 780, 170, 975, 782
    col, deep, light = [("#d9d0bc", "#c2b8a2", "#e8e0cf"), ("#a9e0c8", "#86cbb0", "#d0f0e2"),
                        ("#ffc2cf", "#f5a3b6", "#ffdbe3"), ("#bfe1f7", "#9cccec", "#ddf0fb")][v]
    b = ''
    for lx in (x0 + 24, x1 - 44):
        b += f'<rect x="{lx}" y="{y1-6}" width="20" height="18" rx="4" fill="#7a6a5a" {S(3)}/>'
    b += f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="34" fill="{col}" {S(6)}/>'
    b += f'<path d="M{x1-40} {y0+12} Q{x1-8} {y0+16} {x1-8} {y0+60} L{x1-8} {y1-40} Q{x1-10} {y1-8} {x1-40} {y1-8} Z" fill="{deep}"/>'
    split = 372
    b += f'<line x1="{x0+3}" y1="{split}" x2="{x1-3}" y2="{split}" {S(5)}/>'
    b += f'<rect x="{x0+16}" y="{y0+20}" width="16" height="120" rx="8" fill="{light}"/>'
    b += f'<rect x="{x0+16}" y="{split+24}" width="16" height="200" rx="8" fill="{light}"/>'
    hc = ["#8a7c6a", "#fffaf0", "#fffaf0", "#fffaf0"][v]
    b += f'<rect x="{x0+44}" y="{split-90}" width="16" height="70" rx="8" fill="{hc}" {S(4)}/>'
    b += f'<rect x="{x0+44}" y="{split+24}" width="16" height="110" rx="8" fill="{hc}" {S(4)}/>'
    if v == 0:  # 녹, 테이프, 떨어진 자석
        b += f'<ellipse cx="{x0+120}" cy="{y1-50}" rx="34" ry="14" fill="#b58a5a" opacity=".6"/>'
        b += f'<rect x="{x0+90}" y="{split+70}" width="60" height="78" fill="#efe8d6" {S(3)} transform="rotate(-10 {x0+120} {split+110})"/>'
        b += f'<rect x="{x0+100}" y="{split+62}" width="40" height="12" fill="#e6d9a8" opacity=".9" transform="rotate(-10 {x0+120} {split+68})"/>'
        b += f'<path d="M{x0+104} {split+96} l36 -6 M{x0+106} {split+112} l30 -5 M{x0+108} {split+128} l24 -4" stroke="#a89f8a" stroke-width="3"/>'
        b += f'<path d="M{x0+150} {y0+40} l-14 24 l10 16" fill="none" {S(3)} opacity=".6"/>'
        b += f'<rect x="{x0+70}" y="{y0+110}" width="80" height="12" fill="#e6d9a8" opacity=".9" transform="rotate(20 {x0+110} {y0+116})"/>'
        return b
    if v == 1:  # 레트로 로고 + 자석
        b += f'<rect x="{x0+82}" y="{y0+40}" width="76" height="24" rx="12" fill="#fffaf0" {S(3)}/>'
        b += f'<path d="M{x0+92} {y0+52} q8 -10 16 0 t16 0 t16 0 t16 0" fill="none" stroke="#ff8f8f" stroke-width="3"/>'
        b += flower(x0 + 110, split + 120, 9, "#ffd36e", "#ff8f8f")
        b += lemon(x0 + 150, split + 190, 13)
        b += f'<rect x="{x0+88}" y="{split+230}" width="66" height="84" rx="4" fill="#fffaf0" {S(3)} transform="rotate(6 {x0+120} {split+270})"/>'
        b += f'<path d="M{x0+100} {split+256} q20 -16 40 0 M{x0+100} {split+280} l40 4" fill="none" stroke="#ff8f8f" stroke-width="3" transform="rotate(6 {x0+120} {split+270})"/>'
        b += f'<circle cx="{x0+122}" cy="{split+228}" r="7" fill="#8ec5ff" {S(2.5)}/>'
    elif v == 2:  # 딸기 우유
        b += f'<path d="M{x0+90} {y0+120} q30 -40 70 -6" fill="none" stroke="#ffffff" stroke-width="5" opacity=".7"/>'
        for (sx, sy, r) in ((x0 + 120, y0 + 80, 18), (x0 + 124, split + 130, 22), (x0 + 150, split + 260, 16), (x0 + 96, split + 330, 14)):
            b += f'<path d="M{sx-r} {sy-r*0.4} Q{sx} {sy-r*1.1} {sx+r} {sy-r*0.4} Q{sx+r*0.8} {sy+r} {sx} {sy+r*1.2} Q{sx-r*0.8} {sy+r} {sx-r} {sy-r*0.4} Z" fill="#ff8f8f" {S(3)}/>'
            b += f'<path d="M{sx-r*0.7} {sy-r*0.5} l{r*0.35} {-r*0.5} l{r*0.35} {r*0.35} l{r*0.35} {-r*0.35} l{r*0.35} {r*0.5} Z" fill="#7cc490" {S(2.5)}/>'
            for dx, dy in ((-0.4, 0.1), (0.3, 0.2), (-0.05, 0.6), (0.4, -0.15)):
                b += f'<circle cx="{sx+dx*r:.1f}" cy="{sy+dy*r:.1f}" r="{max(1.8,r*0.09):.1f}" fill="#fff4dc"/>'
    else:  # 하늘 스티커
        b += f'<ellipse cx="{x0+120}" cy="{y0+90}" rx="36" ry="18" fill="#ffffff" {S(3)}/><ellipse cx="{x0+140}" cy="{y0+78}" rx="22" ry="16" fill="#ffffff"/>'
        b += f'<path d="M{x0+84} {y0+90} Q{x0+86} {y0+72} {x0+104} {y0+76} Q{x0+118} {y0+58} {x0+140} {y0+64} Q{x0+160} {y0+66} {x0+156} {y0+90}" fill="none" {S(3)}/>'
        for (sx, sy, r, c) in ((x0 + 100, split + 110, 14, "#ffd36e"), (x0 + 150, split + 170, 11, "#ffb3c1"),
                               (x0 + 110, split + 250, 12, "#c7a6ff"), (x0 + 152, split + 320, 14, "#ffd36e")):
            b += (f'<path d="M{sx} {sy-r*1.6} L{sx+r*0.5} {sy-r*0.5} L{sx+r*1.6} {sy-r*0.4} L{sx+r*0.75} {sy+r*0.35} '
                  f'L{sx+r} {sy+r*1.5} L{sx} {sy+r*0.85} L{sx-r} {sy+r*1.5} L{sx-r*0.75} {sy+r*0.35} '
                  f'L{sx-r*1.6} {sy-r*0.4} L{sx-r*0.5} {sy-r*0.5} Z" fill="{c}" {S(2.5)}/>')
        b += heart(x0 + 150, split + 60, 10, "#ff8f8f", 2.5)
    b += f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="34" fill="none" {S(6)}/>'
    return b


# ───────────── 열린 선반 (창문과 냉장고 사이, 윗판 y=250, 아래판 y=410) ─────────────
def shelf(v):
    x0, x1 = 612, 760
    boards = (250, 410)
    if v == 0:  # 처진 판자, 휜 받침
        b = ''
        for i, y in enumerate(boards):
            b += f'<path d="M{x0+20} {y+20} L{x0+20} {y+54} L{x0+46} {y+20}" fill="#8a8070" {S(4)}/>'
            if i == 1:
                b += f'<path d="M{x1-40} {y+20} L{x1-36} {y+44}" {S(4)}/>'
            b += f'<path d="M{x0} {y} L{x1} {y+(6 if i else 3)} L{x1} {y+(26 if i else 23)} L{x0} {y+20} Z" fill="#b49a7c" {S(4)}/>'
        b += f'<path d="M{x0+30} {boards[1]+24} q20 40 -4 60" fill="none" stroke="#9e927b" stroke-width="2"/>'
        return b
    col, deep = [None, ("#d9a46c", "#c0864f"), ("#fffaf0", "#eadfce"), ("#ffc2cf", "#f5a3b6")][v]
    b = ''
    # 옆판
    for sx in (x0 + 6, x1 - 20):
        b += f'<rect x="{sx}" y="{boards[0]}" width="14" height="{boards[1]-boards[0]+20}" rx="5" fill="{deep}" {S(4)}/>'
    for y in boards:
        b += f'<rect x="{x0}" y="{y}" width="{x1-x0}" height="22" rx="6" fill="{col}" {S(5)}/>'
        b += f'<rect x="{x0+8}" y="{y+14}" width="{x1-x0-16}" height="5" rx="2.5" fill="{deep}"/>'
    yb = boards[1] + 22
    if v == 1:  # 걸린 컵들
        for i, hx in enumerate((x0 + 38, x0 + 74, x0 + 110)):
            b += f'<path d="M{hx} {yb} l0 10 q0 6 6 6" fill="none" {S(3)}/>'
            c = ["#ff8f8f", "#ffd36e", "#8ec5ff"][i]
            b += f'<path d="M{hx-10} {yb+16} L{hx+16} {yb+16} L{hx+14} {yb+40} Q{hx+13} {yb+46} {hx+7} {yb+46} L{hx-3} {yb+46} Q{hx-9} {yb+46} {hx-9} {yb+40} Z" fill="{c}" {S(3)}/>'
    elif v == 2:  # 물결 테두리 + 허브 다발
        for y in boards:
            for sx in range(x0, x1, 21):
                b += f'<path d="M{sx} {y+22} q10.5 12 21 0" fill="{col}" {S(3)}/>'
        for i, hx in enumerate((x0 + 44, x0 + 104)):
            b += f'<line x1="{hx}" y1="{yb+8}" x2="{hx}" y2="{yb+20}" {S(3)}/>'
            for dx in (-12, 0, 12):
                b += f'<path d="M{hx} {yb+20} L{hx+dx} {yb+64}" {S(3)}/>'
                b += f'<ellipse cx="{hx+dx}" cy="{yb+56}" rx="8" ry="12" fill="{"#7cc490" if i else "#9fd88a"}" {S(2.5)}/>'
            b += f'<rect x="{hx-8}" y="{yb+18}" width="16" height="8" rx="3" fill="#ff8f8f" {S(2.5)}/>'
    else:  # 하트 가랜드
        b += f'<path d="M{x0+4} {yb+2} Q{(x0+x1)/2} {yb+46} {x1-4} {yb+2}" fill="none" {S(3)}/>'
        for i in range(5):
            t = (i + 0.5) / 5
            px = x0 + 4 + (x1 - x0 - 8) * t
            py = yb + 2 + 4 * 44 * t * (1 - t) / 2 * 2
            b += heart(px, py + 6, 7, ["#ff8f8f", "#ffffff", "#ffd36e", "#ffffff", "#ff8f8f"][i], 2.5)
    return b


# ───────────── 매달린 등 (식탁 위, 천장 → y 690) ─────────────
def lamp(v):
    x = 500
    if v == 0:  # 엉킨 전선 + 맨 전구
        b = f'<path d="M{x} 0 L{x} 420 Q{x-30} 450 {x} 470 Q{x+30} 490 {x} 510 L{x} 600" fill="none" stroke="#5e584e" stroke-width="5"/>'
        b += f'<rect x="{x-12}" y="598" width="24" height="26" rx="4" fill="#8a8070" {S(4)}/>'
        b += f'<path d="M{x-22} 640 Q{x-22} 622 {x} 622 Q{x+22} 622 {x+22} 640 Q{x+22} 660 {x+8} 672 L{x-8} 672 Q{x-22} 660 {x-22} 640 Z" fill="#e8e0cf" {S(4)}/>'
        b += f'<rect x="{x-8}" y="672" width="16" height="10" rx="3" fill="#8a8070" {S(3)}/>'
        b += f'<path d="M{x-40} 20 l12 30 m-6 -15 l14 -6" stroke="#9e927b" stroke-width="2" fill="none"/>'
        return b
    b = f'<line x1="{x}" y1="0" x2="{x}" y2="600" {S(9)}/><line x1="{x}" y1="0" x2="{x}" y2="600" stroke="{["", "#c98f5a", "#fffaf0", "#7cc490"][v]}" stroke-width="3"/>'
    b += f'<ellipse cx="{x}" cy="720" rx="150" ry="40" fill="#fff3a8" opacity=".3"/>'
    if v == 1:  # 라탄 돔
        b += f'<rect x="{x-14}" y="590" width="28" height="22" rx="6" fill="#c98f5a" {S(4)}/>'
        b += f'<path d="M{x-100} 690 Q{x-100} 600 {x} 600 Q{x+100} 600 {x+100} 690 Z" fill="#e8c38e" {S(5)}/>'
        for k in range(-80, 90, 22):
            b += f'<path d="M{x+k*0.5} 604 Q{x+k} 640 {x+k*1.15} 688" fill="none" stroke="#c99a5e" stroke-width="3"/>'
        for yy in (630, 660):
            b += f'<path d="M{x-92+(690-yy)*0.15} {yy} Q{x} {yy-10} {x+92-(690-yy)*0.15} {yy}" fill="none" stroke="#c99a5e" stroke-width="3"/>'
        b += f'<rect x="{x-106}" y="684" width="212" height="12" rx="6" fill="#d9a46c" {S(4)}/>'
        b += f'<ellipse cx="{x}" cy="698" rx="26" ry="10" fill="#fff3a8" {S(3)}/>'
    elif v == 2:  # 하얀 법랑 갓 + 빨간 테두리
        b += f'<rect x="{x-14}" y="590" width="28" height="24" rx="6" fill="#fffaf0" {S(4)}/>'
        b += f'<path d="M{x-24} 612 L{x+24} 612 L{x+96} 684 L{x-96} 684 Z" fill="#fffaf0" {S(5)}/>'
        b += f'<path d="M{x+14} 616 L{x+24} 612 L{x+96} 684 L{x+70} 684 Z" fill="#eadfce"/>'
        b += f'<rect x="{x-100}" y="680" width="200" height="12" rx="6" fill="#ff8f8f" {S(4)}/>'
        b += f'<ellipse cx="{x}" cy="694" rx="28" ry="10" fill="#fff3a8" {S(3)}/>'
        for dx in (-50, 0, 50):
            b += f'<circle cx="{x+dx}" cy="652" r="6" fill="#ff8f8f"/>'
    else:  # 튤립 꽃 등
        b += f'<path d="M{x} 600 q-30 -20 -50 -6 q20 6 50 6 z" fill="#7cc490" {S(3)}/>'
        b += f'<path d="M{x-80} 620 Q{x-90} 690 {x-40} 698 Q{x} 708 {x+40} 698 Q{x+90} 690 {x+80} 620 Q{x+50} 640 {x+40} 610 Q{x+20} 636 {x} 600 Q{x-20} 636 {x-40} 610 Q{x-50} 640 {x-80} 620 Z" fill="#ffb3c1" {S(5)}/>'
        b += f'<path d="M{x-40} 612 Q{x-30} 660 {x-40} 698 M{x+40} 612 Q{x+30} 660 {x+40} 698" fill="none" stroke="#f594a8" stroke-width="5"/>'
        b += f'<path d="M{x-62} 640 q-4 26 10 44" fill="none" stroke="#ffffff" stroke-width="6" opacity=".7"/>'
        b += f'<ellipse cx="{x}" cy="704" rx="24" ry="9" fill="#fff3a8" {S(3)}/>'
    return b


# ───────────── 식탁 + 의자 두 개 (윗면 y 952~975, x 320~680) ─────────────
TTOP = 952


def chair(cx, side, v):
    """side=-1 왼쪽 의자(등받이 바깥쪽 왼편), +1 오른쪽."""
    col, deep, seat = [("#9c8e7c", "#857963", "#b8aa98"), ("#d9a46c", "#c0864f", "#ff8f8f"),
                       ("#a9e0c8", "#86cbb0", "#fffaf0"), ("#ffd36e", "#f2bf4e", "#ffb3c1")][v]
    b = ''
    bx = cx + side * 52  # 등받이 기둥 x
    ix = cx - side * 52  # 앞다리 x
    if v == 0:  # 플라스틱 등받이 의자, 금 간 것
        b += f'<path d="M{bx} 1050 L{bx-side*4} 1190 M{ix} 1050 L{ix+side*6} 1190" {S(12)}/>'
        b += f'<path d="M{bx} 1050 L{bx-side*4} 1190 M{ix} 1050 L{ix+side*6} 1190" stroke="{col}" stroke-width="6"/>'
        b += f'<rect x="{bx-10 if side < 0 else bx-12}" y="892" width="22" height="170" rx="8" fill="{col}" {S(5)}/>'
        b += f'<rect x="{cx-64}" y="1040" width="128" height="26" rx="10" fill="{seat}" {S(5)}/>'
        b += f'<path d="M{cx-20} 1044 l10 10 l-6 10" fill="none" {S(3)}/>'
        return b
    for lx, dx in ((bx, -side * 4), (ix, side * 6)):
        b += f'<path d="M{lx} 1056 L{lx+dx} 1190" {S(14)}/><path d="M{lx} 1056 L{lx+dx} 1190" stroke="{deep}" stroke-width="7"/>'
    b += f'<line x1="{cx-50}" y1="1140" x2="{cx+50}" y2="1140" {S(9)}/><line x1="{cx-50}" y1="1140" x2="{cx+50}" y2="1140" stroke="{deep}" stroke-width="4"/>'
    # 등받이
    b += f'<rect x="{bx-11}" y="880" width="22" height="180" rx="10" fill="{col}" {S(5)}/>'
    if v == 1:  # 가로살
        for yy in (912, 952):
            b += f'<rect x="{bx-18}" y="{yy}" width="36" height="12" rx="5" fill="{col}" {S(4)}/>'
    elif v == 2:  # 둥근 머리
        b += f'<circle cx="{bx}" cy="880" r="16" fill="{col}" {S(5)}/>'
        b += f'<circle cx="{bx-4}" cy="876" r="5" fill="#ffffff" opacity=".7"/>'
    else:  # 하트 머리
        b += heart(bx, 878, 14, "#ff8f8f", 4)
    # 좌석 + 방석
    b += f'<rect x="{cx-66}" y="1046" width="132" height="22" rx="8" fill="{col}" {S(5)}/>'
    b += f'<path d="M{cx-60} 1048 Q{cx-62} 1024 {cx-40} 1024 L{cx+40} 1024 Q{cx+62} 1024 {cx+60} 1048 Z" fill="{seat}" {S(4)}/>'
    if v == 1:
        for k in range(-40, 50, 20):
            b += f'<line x1="{cx+k}" y1="1028" x2="{cx+k}" y2="1046" stroke="#ffffff" stroke-width="5" opacity=".6"/>'
    if v == 3:
        b += flower(cx, 1036, 5, "#ffffff", "#ffd36e", stroke=False)
    return b


def table(v):
    x0, x1 = 318, 682
    b = chair(255, -1, v) + chair(745, 1, v)
    if v == 0:  # 접이식 상, 다리 하나는 테이프
        for lx, dx in ((350, -10), (650, 10)):
            b += f'<path d="M{lx} 990 L{lx+dx} 1180" {S(14)}/><path d="M{lx} 990 L{lx+dx} 1180" stroke="#8a8070" stroke-width="7"/>'
        b += f'<rect x="{641}" y="1080" width="28" height="24" fill="#e6d9a8" {S(3)}/>'
        b += f'<rect x="{x0}" y="{TTOP}" width="{x1-x0}" height="40" rx="6" fill="#c7b9a0" {S(5)}/>'
        b += f'<rect x="{x0}" y="{TTOP+26}" width="{x1-x0}" height="14" rx="4" fill="#ad9f86"/>'
        b += f'<rect x="{x0}" y="{TTOP}" width="{x1-x0}" height="40" rx="6" fill="none" {S(5)}/>'
        b += f'<ellipse cx="560" cy="{TTOP+12}" rx="36" ry="6" fill="#a8977c" opacity=".7"/>'
        b += f'<path d="M380 {TTOP+6} l20 14 l-8 14" fill="none" {S(3)} opacity=".6"/>'
        return b
    top, side, leg = [None, ("#d9a46c", "#c0864f", "#b8804a"), ("#fffaf0", "#eadfce", "#86cbb0"),
                      ("#c98f5a", "#b07a48", "#a06c3e")][v]
    for lx, dx in ((344, -8), (656, 8)):
        b += f'<path d="M{lx} 990 L{lx+dx} 1182" {S(20)}/><path d="M{lx} 990 L{lx+dx} 1182" stroke="{leg}" stroke-width="11"/>'
    b += f'<rect x="{x0+16}" y="{TTOP+30}" width="{x1-x0-32}" height="30" rx="6" fill="{side}" {S(4)}/>'
    b += f'<rect x="{x0}" y="{TTOP}" width="{x1-x0}" height="38" rx="10" fill="{top}" {S(5)}/>'
    b += f'<rect x="{x0+4}" y="{TTOP+22}" width="{x1-x0-8}" height="12" rx="6" fill="{side}"/>'
    if v == 1:  # 체크 식탁보
        cl = (f'M{x0-10} {TTOP+4} L{x1+10} {TTOP+4} L{x1+16} {TTOP+70} '
              f'Q{x1-20} {TTOP+60} {x1-56} {TTOP+74} Q{x1-100} {TTOP+60} {500} {TTOP+60} '
              f'Q{x0+100} {TTOP+60} {x0+56} {TTOP+74} Q{x0+20} {TTOP+60} {x0-16} {TTOP+70} Z')
        b += f'<path d="{cl}" fill="#ff8f8f" {S(5)}/>'
        for gx in range(x0, x1, 28):
            b += f'<rect x="{gx}" y="{TTOP+6}" width="13" height="62" fill="#ffffff" opacity=".5"/>'
        for gy in (TTOP + 18, TTOP + 46):
            b += f'<rect x="{x0-10}" y="{gy}" width="{x1-x0+20}" height="13" fill="#ffffff" opacity=".5"/>'
        b += f'<path d="{cl}" fill="none" {S(5)}/>'
        b += f'<rect x="{x0-10}" y="{TTOP}" width="{x1-x0+20}" height="12" rx="6" fill="#ff8f8f" {S(4)}/>'
    elif v == 2:  # 민트 런너
        b += f'<rect x="440" y="{TTOP}" width="120" height="80" rx="4" fill="#a9e0c8" {S(4)}/>'
        b += f'<rect x="452" y="{TTOP+10}" width="96" height="6" rx="3" fill="#ffffff" opacity=".8"/>'
        for tx in range(448, 556, 14):
            b += f'<line x1="{tx}" y1="{TTOP+80}" x2="{tx}" y2="{TTOP+92}" {S(3)}/>'
        b += f'<rect x="{x0+12}" y="{TTOP+4}" width="90" height="6" rx="3" fill="#ffffff"/>'
    else:  # 원목 + 레이스 테두리
        for sx in range(x0 + 6, x1 - 10, 24):
            b += f'<path d="M{sx} {TTOP+36} q12 18 24 0" fill="#fffaf0" {S(3)}/>'
            b += f'<circle cx="{sx+12}" cy="{TTOP+42}" r="3" fill="#ffd0da"/>'
        b += f'<rect x="{x0}" y="{TTOP}" width="{x1-x0}" height="38" rx="10" fill="none" {S(5)}/>'
        b += f'<rect x="{x0+14}" y="{TTOP+6}" width="120" height="6" rx="3" fill="#ffffff" opacity=".45"/>'
    return b


# ───────────── 러그 (식탁 밑) ─────────────
def rug(v):
    if v == 0:
        return ''
    if v == 1:  # 땋은 타원 러그
        b = ''
        for i, (rx, ry, c) in enumerate(((420, 120, "#f3c9a0"), (360, 98, "#ffb3c1"), (296, 76, "#fff1b8"), (230, 56, "#a9e0c8"), (160, 36, "#f3c9a0"))):
            b += f'<ellipse cx="500" cy="1170" rx="{rx}" ry="{ry}" fill="{c}" {S(5) if i == 0 else ""}/>'
            b += f'<ellipse cx="500" cy="1170" rx="{rx-6}" ry="{ry-5}" fill="none" stroke="#ffffff" stroke-width="3" stroke-dasharray="10 10" opacity=".7"/>'
        return b
    if v == 2:  # 줄무늬 사각 러그 + 술
        b = f'<rect x="110" y="1060" width="780" height="220" rx="14" fill="#fffaf0" {S(5)}/>'
        for i, y in enumerate(range(1080, 1270, 38)):
            b += f'<rect x="124" y="{y}" width="752" height="16" fill="{["#a9e0c8", "#8ec5ff"][i % 2]}"/>'
        for x in range(120, 890, 26):
            b += f'<line x1="{x}" y1="1062" x2="{x}" y2="1044" {S(4)}/>'
            b += f'<line x1="{x}" y1="1280" x2="{x}" y2="1298" {S(4)}/>'
        b += f'<rect x="110" y="1060" width="780" height="220" rx="14" fill="none" {S(5)}/>'
        return b
    # 꽃 모양 러그
    b = ''
    cx, cy = 500, 1170
    for a in range(10):
        b += f'<ellipse cx="{cx}" cy="{cy}" rx="90" ry="46" fill="#ffd0da" {S(5)} transform="translate({cx} {cy}) scale(1 0.42) rotate({a*36}) translate(-{cx} -{cy}) translate(0 -190)"/>'
    b += f'<ellipse cx="{cx}" cy="{cy}" rx="320" ry="92" fill="#ffd0da"/>'
    b += f'<ellipse cx="{cx}" cy="{cy}" rx="230" ry="62" fill="#ffffff" opacity=".6"/>'
    b += f'<ellipse cx="{cx}" cy="{cy}" rx="120" ry="34" fill="#ffd36e" {S(4)}/>'
    return b


SLOTS = [("wall", wall), ("floor", floor), ("window", window), ("cabinet", cabinet), ("counter", counter),
         ("fridge", fridge), ("shelf", shelf), ("lamp", lamp), ("table", table), ("rug", rug)]
# 그리는 순서 (뒤 → 앞): 러그는 식탁 밑에 깔려야 해서 식탁보다 먼저
LAYERS = ["wall", "floor", "rug", "window", "cabinet", "counter", "fridge", "shelf", "table", "lamp"]

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    fns = dict(SLOTS)
    for name, fn in SLOTS:
        for v in range(4):
            (OUT / f"kitchen_{name}_{v}.svg").write_text(svg(fn(v)))
    prev = OUT.parent / ".render"
    prev.mkdir(exist_ok=True)
    for v in range(4):
        (prev / f"kitchen_all_{v}.svg").write_text(svg("\n".join(fns[n](v) for n in LAYERS)))
    print("ok")
