#!/usr/bin/env python3
"""침실 방 그림 레이어를 SVG로 만든다 → art/room/bedroom_<슬롯>_<스타일>.svg

방 주인: 꿈 많은 대학생 소라.
캔버스 1000×1350 (벽 0~660, 바닥 660~1350). 레이어는 모두 같은 크기, 투명 배경이라 겹쳐 그리면 방이 된다.
스타일 0은 '낡은 상태'(꾸미기 전), 1~3은 고를 수 있는 꾸민 상태.
가구의 위치·모양은 스타일과 상관없이 같다 → 물건 놓는 자리(Engine/Rooms.swift)가 변하지 않는다.

물건 놓는 자리(밑면 기준):
  옷장 위 y≈160 (x 40~185) · 창턱 y≈398 (x 745~930) · 책상 위 y≈550 (x 770~950)
  협탁 위 y≈580 (x 292~326) · 침대 이불 y 780~880 · 바닥(왼쪽/오른쪽/앞)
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


def star(cx, cy, r, fill, extra=''):
    pts = []
    import math
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append(f'{cx + rr * math.cos(a):.1f},{cy + rr * math.sin(a):.1f}')
    return f'<polygon points="{" ".join(pts)}" fill="{fill}" {extra}/>'


def heart(cx, cy, s, fill, extra=''):
    return (f'<path d="M{cx} {cy+s} C{cx-2*s} {cy-s/4} {cx-s} {cy-1.75*s} {cx} {cy-0.75*s} '
            f'C{cx+s} {cy-1.75*s} {cx+2*s} {cy-s/4} {cx} {cy+s} Z" fill="{fill}" {extra}/>')


def cloud(cx, cy, s, fill, extra=''):
    return (f'<path d="M{cx-1.6*s} {cy+0.5*s} Q{cx-2.2*s} {cy+0.5*s} {cx-2.1*s} {cy-0.1*s} Q{cx-2*s} {cy-0.7*s} {cx-1.3*s} {cy-0.5*s} '
            f'Q{cx-1.1*s} {cy-1.3*s} {cx-0.2*s} {cy-1.1*s} Q{cx+0.3*s} {cy-1.6*s} {cx+1*s} {cy-0.9*s} '
            f'Q{cx+1.9*s} {cy-1*s} {cx+1.9*s} {cy-0.1*s} Q{cx+2.4*s} {cy+0.5*s} {cx+1.6*s} {cy+0.5*s} Z" fill="{fill}" {extra}/>')


# ───────────── 벽 ─────────────
def wall(v):
    base = ["#d6cfc2", "#e6dcfa", "#d6ecfb", "#ffe1d2"][v]
    deep = ["#c6bdae", "#d6c8f3", "#c2e0f5", "#ffd0bc"][v]
    panel = ["#c9c0b1", "#d9ccf5", "#c7e3f6", "#ffd6c4"][v]
    b = f'<rect x="0" y="0" width="{W}" height="660" fill="{base}"/>'
    if v == 0:  # 누런 얼룩, 금, 벗겨진 벽지
        b += f'<ellipse cx="420" cy="120" rx="80" ry="44" fill="{deep}"/>'
        b += f'<ellipse cx="660" cy="470" rx="50" ry="26" fill="#c9bb98" opacity=".6"/>'
        b += f'<path d="M560 30 L580 80 L560 110 L590 160 L575 190" fill="none" {S(4)} opacity=".55"/>'
        b += f'<path d="M300 420 L330 450 L318 480" fill="none" {S(4)} opacity=".55"/>'
        b += f'<path d="M640 260 L700 250 L690 330 Q660 300 640 260 Z" fill="#ece6da" {S(4)}/>'
        b += f'<path d="M690 330 L700 250 L716 262 Z" fill="#b8ae9e"/>'
        b += f'<path d="M0 0 L70 0 M0 0 L0 70 M0 0 L60 50 M18 0 Q14 14 0 18 M40 0 Q34 32 0 40 M58 0 Q52 50 0 60" fill="none" stroke="#a89f90" stroke-width="2.5"/>'
    elif v == 1:  # 별과 달
        for row, y in enumerate(range(40, 520, 80)):
            for i, x in enumerate(range(40 + (50 if row % 2 else 0), W, 100)):
                if (row + i) % 3 == 0:
                    b += f'<path d="M{x-9} {y-12} A14 14 0 1 0 {x+9} {y+10} A11 11 0 1 1 {x-9} {y-12} Z" fill="#fff6c8" opacity=".95"/>'
                else:
                    b += star(x, y, 10, "#ffffff", 'opacity=".85"')
        for row, y in enumerate(range(80, 520, 80)):
            for x in range(90 + (50 if row % 2 else 0), W, 100):
                b += f'<circle cx="{x}" cy="{y}" r="3" fill="#c7b2f0"/>'
    elif v == 2:  # 구름
        for row, y in enumerate(range(70, 520, 110)):
            for x in range(70 + (90 if row % 2 else 0), W + 60, 180):
                b += cloud(x, y, 18, "#ffffff", 'opacity=".9"')
    else:  # 깅엄 체크
        for x in range(0, W, 60):
            b += f'<rect x="{x}" y="0" width="30" height="520" fill="#ffc7ae" opacity=".5"/>'
        for y in range(0, 520, 60):
            b += f'<rect x="0" y="{y}" width="{W}" height="30" fill="#ffc7ae" opacity=".5"/>'
        for row, y in enumerate(range(45, 520, 120)):
            for x in range(45 + (60 if row % 2 else 0), W, 120):
                b += heart(x, y, 7, "#ffffff", 'opacity=".9"')
    # 아래 판넬 + 몰딩
    b += f'<rect x="0" y="520" width="{W}" height="140" fill="{panel}"/>'
    for x in range(0, W, 40):
        b += f'<line x1="{x+20}" y1="526" x2="{x+20}" y2="640" stroke="{deep}" stroke-width="5"/>'
    mold = "#e9e2d6" if v == 0 else "#fffaf0"
    b += f'<rect x="-10" y="510" width="{W+20}" height="16" fill="{mold}" {S(4)}/>'
    b += f'<rect x="-10" y="640" width="{W+20}" height="26" fill="{mold}" {S(4)}/>'
    if v == 0:
        b += f'<path d="M460 520 l10 40 l-8 30" fill="none" {S(3)} opacity=".5"/>'
    return b


# ───────────── 바닥 ─────────────
def floor(v):
    b = ''
    if v == 0:  # 낡은 장판
        b += f'<rect x="0" y="660" width="{W}" height="{H-660}" fill="#bdb19d"/>'
        for y in range(700, H, 90):
            b += f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="#ada18c" stroke-width="4"/>'
        b += f'<ellipse cx="160" cy="1130" rx="90" ry="26" fill="#a89a84" opacity=".7"/>'
        b += f'<ellipse cx="820" cy="1240" rx="70" ry="20" fill="#a89a84" opacity=".7"/>'
        b += f'<path d="M560 1300 L640 1270 L700 1300 L660 1350 L540 1350 Z" fill="#d8cdb9" {S(4)}/>'
        b += f'<path d="M600 1300 l40 -10" stroke="#a89a84" stroke-width="4"/>'
        b += f'<path d="M260 760 l40 10 l-14 22 l30 8" fill="none" stroke="#8f826d" stroke-width="4"/>'
    elif v == 1:  # 꿀색 마루
        b += f'<rect x="0" y="660" width="{W}" height="{H-660}" fill="#e7b47e"/>'
        for i, y in enumerate(range(660, H, 64)):
            b += f'<rect x="0" y="{y+48}" width="{W}" height="16" fill="#dba56d"/>'
            b += f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="#c68d55" stroke-width="4"/>'
            for x in range((i % 3) * 130 + 70, W, 390):
                b += f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y+64}" stroke="#c68d55" stroke-width="4"/>'
    elif v == 2:  # 하얀 넓은 마루
        b += f'<rect x="0" y="660" width="{W}" height="{H-660}" fill="#f4ebdf"/>'
        for i, y in enumerate(range(660, H, 86)):
            b += f'<rect x="0" y="{y+66}" width="{W}" height="20" fill="#ece0cf"/>'
            b += f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="#dccbb4" stroke-width="4"/>'
            for x in range((i % 2) * 250 + 180, W, 500):
                b += f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y+86}" stroke="#dccbb4" stroke-width="4"/>'
            for x in range((i % 3) * 90 + 60, W, 330):
                b += f'<path d="M{x} {y+30} q30 -8 60 0" fill="none" stroke="#e6d8c4" stroke-width="3"/>'
    else:  # 다이아 타일
        b += f'<rect x="0" y="660" width="{W}" height="{H-660}" fill="#fff6ec"/>'
        for row, y in enumerate(range(660, H + 60, 60)):
            for x in range(-60 + (60 if row % 2 else 0), W + 60, 120):
                b += f'<polygon points="{x},{y-30} {x+60},{y} {x},{y+30} {x-60},{y}" fill="#ffd9dc"/>'
        for row, y in enumerate(range(660, H + 60, 60)):
            for x in range((60 if row % 2 else 0), W + 60, 120):
                b += f'<circle cx="{x}" cy="{y}" r="5" fill="#ffffff"/>'
    b += f'<rect x="0" y="660" width="{W}" height="14" fill="#000" opacity=".08"/>'
    return b


# ───────────── 창문 (책상 위, 창턱 윗면 y=398) ─────────────
def window(v):
    x0, y0, x1, y1 = 755, 120, 920, 380
    sky = "#2f3f7a" if v == 2 else "#bfe6ff"
    b = f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="10" fill="{sky}"/>'
    if v == 2:  # 밤하늘
        b += f'<circle cx="{x0+50}" cy="{y0+60}" r="24" fill="#fff6c8"/><circle cx="{x0+62}" cy="{y0+52}" r="22" fill="{sky}"/>'
        for sx, sy in ((x0 + 120, y0 + 40), (x0 + 140, y0 + 150), (x0 + 30, y0 + 170), (x0 + 100, y0 + 100)):
            b += star(sx, sy, 7, "#fff6c8")
        b += f'<path d="M{x0} {y1-40} Q{x0+60} {y1-80} {x0+110} {y1-50} Q{x0+140} {y1-70} {x1} {y1-50} L{x1} {y1} L{x0} {y1} Z" fill="#45578f"/>'
    else:
        b += f'<ellipse cx="{x0+50}" cy="{y0+60}" rx="34" ry="16" fill="#ffffff"/><ellipse cx="{x0+78}" cy="{y0+52}" rx="26" ry="18" fill="#ffffff"/>'
        b += f'<ellipse cx="{x0+130}" cy="{y1-20}" rx="70" ry="50" fill="#8fd3a0"/><ellipse cx="{x0+20}" cy="{y1-10}" rx="60" ry="40" fill="#7cc490"/>'
    b += f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="10" fill="none" {S(6)}/>'
    frame = "#9a8f84" if v == 0 else "#fffaf0"
    b += f'<rect x="{x0-12}" y="{y0-12}" width="{x1-x0+24}" height="{y1-y0+24}" rx="14" fill="none" stroke="{frame}" stroke-width="16"/>'
    b += f'<rect x="{x0-20}" y="{y0-20}" width="{x1-x0+40}" height="{y1-y0+40}" rx="18" fill="none" {S(5)}/>'
    b += f'<line x1="{(x0+x1)//2}" y1="{y0}" x2="{(x0+x1)//2}" y2="{y1}" stroke="{frame}" stroke-width="10"/>'
    b += f'<line x1="{x0}" y1="{(y0+y1)//2}" x2="{x1}" y2="{(y0+y1)//2}" stroke="{frame}" stroke-width="10"/>'
    # 창턱 (물건 놓는 자리, 윗면 y=398)
    b += f'<rect x="{x0-28}" y="398" width="{x1-x0+56}" height="22" rx="6" fill="{frame}" {S(5)}/>'
    if v == 0:  # 부러진 블라인드
        b += f'<rect x="{x0-6}" y="{y0-8}" width="{x1-x0+12}" height="14" rx="4" fill="#cfc7bc" {S(4)}/>'
        for i, y in enumerate(range(y0 + 10, 300, 20)):
            tilt = -9 if i in (3, 6) else 0
            b += f'<rect x="{x0+4}" y="{y}" width="{x1-x0-8}" height="11" rx="3" fill="#d8d0c4" stroke="#9a8f84" stroke-width="3" transform="rotate({tilt} {x1-20} {y})"/>'
        b += f'<line x1="{x0+30}" y1="{y0}" x2="{x0+30}" y2="330" stroke="#9a8f84" stroke-width="3"/>'
        b += f'<circle cx="{x0+30}" cy="336" r="6" fill="#cfc7bc" stroke="#9a8f84" stroke-width="3"/>'
        return b
    col, deep = [None, ("#fffaf4", "#f1e3d6"), ("#5b6fb8", "#4a5ca3"), ("#a9e0c8", "#8fcdb2")][v]
    rod = ["", "#e8b7c4", "#ffd36e", "#c98f5a"][v]
    b += f'<rect x="{x0-62}" y="{y0-46}" width="{x1-x0+124}" height="14" rx="7" fill="{rod}" {S(4)}/>'
    b += f'<circle cx="{x0-66}" cy="{y0-39}" r="11" fill="{rod}" {S(4)}/><circle cx="{x1+66}" cy="{y0-39}" r="11" fill="{rod}" {S(4)}/>'
    for side in (0, 1):
        if side == 0:
            p = f'M{x0-56} {y0-32} L{x0+34} {y0-32} Q{x0+20} 230 {x0+40} 260 Q{x0+12} 330 {x0+4} {y1+10} L{x0-60} {y1+10} Z'
        else:
            p = f'M{x1+56} {y0-32} L{x1-34} {y0-32} Q{x1-20} 230 {x1-40} 260 Q{x1-12} 330 {x1-4} {y1+10} L{x1+60} {y1+10} Z'
        b += f'<path d="{p}" fill="{col}" {S(5)}/>'
        fx = x0 - 22 if side == 0 else x1 + 22
        b += f'<path d="M{fx} {y0-26} Q{fx+(6 if side==0 else -6)} 260 {fx} {y1}" fill="none" stroke="{deep}" stroke-width="9"/>'
        if v == 1:  # 레이스 끝단
            for k in range(5):
                xx = (x0 - 52 + k * 14) if side == 0 else (x1 + 52 - k * 14)
                b += f'<circle cx="{xx}" cy="{y1+12}" r="6" fill="{col}" {S(3)}/>'
            for yy in range(y0, y1, 46):
                b += f'<circle cx="{fx}" cy="{yy}" r="5" fill="#f3c1cf"/>'
        if v == 2:  # 별 무늬
            for k, yy in enumerate(range(y0 + 10, y1, 58)):
                b += star(fx + (10 if k % 2 else -10) * (1 if side == 0 else -1), yy, 9, "#ffd36e")
        tx = x0 + 22 if side == 0 else x1 - 22
        tie = ["", "#ff9fb4", "#ffd36e", "#ff9fb4"][v]
        b += f'<ellipse cx="{tx}" cy="262" rx="18" ry="10" fill="{tie}" {S(4)}/>'
    if v == 3:  # 가랜드
        b += f'<path d="M{x0-50} {y0-28} Q{(x0+x1)/2} {y0+40} {x1+50} {y0-28}" fill="none" {S(3)}/>'
        for i in range(7):
            t = (i + 0.5) / 7
            px = x0 - 50 + (x1 - x0 + 100) * t
            py = y0 - 28 + 4 * 68 * t * (1 - t) / 2 * 2 * 0.5
            c = ["#ffd36e", "#ff9fb4", "#8ec5ff", "#fffaf0"][i % 4]
            b += f'<path d="M{px-11} {py} L{px+11} {py} L{px} {py+22} Z" fill="{c}" {S(3)}/>'
    return b


# ───────────── 액자 (침대 위 벽) ─────────────
def frame(v):
    x, y, w, h = 450, 220, 160, 170
    cx = x + w / 2
    if v == 0:  # 찢어진 포스터, 테이프
        b = f'<g transform="rotate(-6 {cx} {y+h/2})">'
        b += f'<path d="M{x} {y} L{x+w} {y} L{x+w} {y+h-40} L{x+w-30} {y+h-20} L{x+w-50} {y+h} L{x} {y+h} Z" fill="#e6dccb" {S(5)}/>'
        b += f'<path d="M{x+w} {y+h-40} L{x+w-26} {y+h-46} L{x+w-30} {y+h-20}" fill="#cfc3ae" {S(4)}/>'
        b += f'<circle cx="{cx}" cy="{y+70}" r="34" fill="#d3c7b4"/>'
        b += f'<rect x="{x+30}" y="{y+120}" width="{w-60}" height="10" rx="5" fill="#d3c7b4"/>'
        b += f'<rect x="{x-12}" y="{y-8}" width="44" height="18" fill="#efe6c4" opacity=".85" transform="rotate(-30 {x+10} {y})"/>'
        b += '</g>'
        b += f'<rect x="{x+w-30}" y="{y-14}" width="44" height="18" fill="#efe6c4" opacity=".85" transform="rotate(35 {x+w-8} {y-5})"/>'
        return b
    if v == 2:  # 폴라로이드 줄
        b = f'<path d="M{x-50} {y+10} Q{cx} {y+60} {x+w+50} {y+10}" fill="none" {S(4)}/>'
        b += f'<circle cx="{x-50}" cy="{y+10}" r="6" fill="{INK}"/><circle cx="{x+w+50}" cy="{y+10}" r="6" fill="{INK}"/>'
        pics = (("#ffd9dc", -8), ("#d6ecfb", 4), ("#d9f2e4", -3))
        for i, (bg, r) in enumerate(pics):
            px = x - 30 + i * 90
            py = y + 26 + (18 if i == 1 else 4)
            b += f'<g transform="rotate({r} {px+38} {py})">'
            b += f'<rect x="{px}" y="{py}" width="76" height="92" rx="4" fill="#ffffff" {S(4)}/>'
            b += f'<rect x="{px+8}" y="{py+8}" width="60" height="58" fill="{bg}" {S(3)}/>'
            if i == 0:
                b += heart(px + 38, py + 38, 12, "#ff8fa3", S(3))
            elif i == 1:
                b += cloud(px + 38, py + 44, 9, "#ffffff", S(3))
            else:
                b += f'<circle cx="{px+38}" cy="{py+37}" r="14" fill="#ffd36e" {S(3)}/>'
            b += f'<rect x="{px+30}" y="{py-8}" width="16" height="18" rx="3" fill="#c98f5a" {S(3)}/>'
            b += '</g>'
        return b
    fc = ["", "#fffaf0", "", "#ffd36e"][v]
    b = f'<path d="M{cx} {y-30} L{x+30} {y} M{cx} {y-30} L{x+w-30} {y}" fill="none" {S(4)}/>'
    b += f'<circle cx="{cx}" cy="{y-30}" r="6" fill="{INK}"/>'
    if v == 1:  # 둥근 액자 속 달과 별
        b += f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{w/2}" fill="{fc}" {S(5)}/>'
        b += f'<rect x="{x+16}" y="{y+16}" width="{w-32}" height="{h-32}" rx="{(w-32)/2}" fill="#3d4a7a" {S(4)}/>'
        b += f'<path d="M{cx-6} {y+50} A40 40 0 1 0 {cx+30} {y+120} A32 32 0 1 1 {cx-6} {y+50} Z" fill="#fff1a8" {S(3)}/>'
        for sx, sy, r in ((cx + 30, y + 60, 9), (cx - 40, y + 120, 6), (cx + 20, y + 140, 5)):
            b += star(sx, sy, r, "#ffd36e")
        return b
    # 무지개
    b += f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fc}" {S(5)}/>'
    b += f'<rect x="{x+16}" y="{y+16}" width="{w-32}" height="{h-32}" fill="#fffaf0" {S(4)}/>'
    for i, c in enumerate(("#ff8f8f", "#ffb648", "#ffe07a", "#8fd3b6", "#8ec5ff")):
        r = 54 - i * 9
        b += f'<path d="M{cx-r} {y+122} A{r} {r} 0 0 1 {cx+r} {y+122}" fill="none" stroke="{c}" stroke-width="9" stroke-linecap="butt"/>'
    b += cloud(cx - 46, y + 120, 9, "#ffffff", S(3))
    b += cloud(cx + 46, y + 120, 9, "#ffffff", S(3))
    return b


# ───────────── 옷장 (왼쪽, 윗면 y=160, x 25~200) ─────────────
def wardrobe(v):
    x0, x1, top, bot = 30, 195, 182, 712
    col, deep, light, knob = [("#8c7660", "#76624e", "#a08a74", "#c9bca9"),
                              ("#fffaf0", "#eadfce", "#ffffff", "#ffd36e"),
                              ("#a9e0c8", "#8fcdb2", "#cdeedd", "#fffaf0"),
                              ("#d6c3f5", "#bfa8ea", "#e9dcfb", "#ffd36e")][v]
    b = ''
    for fx in (x0 + 12, x1 - 30):  # 발
        b += f'<rect x="{fx}" y="{bot-10}" width="18" height="24" rx="4" fill="{deep}" {S(4)}/>'
    b += f'<rect x="{x0}" y="{top}" width="{x1-x0}" height="{bot-top}" rx="8" fill="{col}" {S(6)}/>'
    b += f'<rect x="{x1-30}" y="{top+6}" width="24" height="{bot-top-12}" rx="6" fill="{deep}"/>'
    # 머리 장식 (윗판)
    b += f'<rect x="{x0-10}" y="160" width="{x1-x0+20}" height="26" rx="8" fill="{light if v else col}" {S(5)}/>'
    if v == 3:  # 아치 장식
        b += f'<path d="M{x0+30} 160 Q{(x0+x1)/2} 118 {x1-30} 160 Z" fill="{light}" {S(5)}/>'
        b += heart((x0 + x1) / 2, 148, 7, "#ff9fb4", S(3))
    # 문 두 짝
    mid = (x0 + x1) // 2
    dy0, dy1 = top + 22, 600
    if v == 0:  # 한 짝이 살짝 열림
        b += f'<rect x="{x0+12}" y="{dy0}" width="{mid-x0-14}" height="{dy1-dy0}" rx="6" fill="{col}" {S(4)}/>'
        b += f'<rect x="{mid+2}" y="{dy0}" width="{x1-mid-14}" height="{dy1-dy0}" rx="6" fill="#4f3f32" {S(4)}/>'
        b += f'<path d="M{mid+8} {dy0+30} L{mid+40} {dy0+40} L{mid+46} {dy0+180} Q{mid+30} {dy0+200} {mid+10} {dy0+170} Z" fill="#b0a7c0" {S(4)}/>'
        b += f'<path d="M{mid+2} {dy0} L{mid+28} {dy0+14} L{mid+28} {dy1+10} L{mid+2} {dy1} Z" fill="{light}" {S(4)}/>'
        b += f'<path d="M{x0+30} {dy0+80} l30 50 M{x0+40} {dy0+280} l20 -30" stroke="{deep}" stroke-width="4"/>'
        b += f'<circle cx="{mid-12}" cy="{(dy0+dy1)//2}" r="7" fill="{knob}" {S(3)}/>'
    else:
        for dx0, dx1 in ((x0 + 12, mid - 2), (mid + 2, x1 - 12)):
            b += f'<rect x="{dx0}" y="{dy0}" width="{dx1-dx0}" height="{dy1-dy0}" rx="6" fill="{col}" {S(4)}/>'
            b += f'<rect x="{dx0+12}" y="{dy0+16}" width="{dx1-dx0-24}" height="{dy1-dy0-32}" rx="6" fill="none" stroke="{deep}" stroke-width="5"/>'
            if v == 2:
                b += heart((dx0 + dx1) / 2, dy0 + 70, 10, "#fffaf0", S(3))
            if v == 3:
                b += star((dx0 + dx1) / 2, dy0 + 70, 12, "#fff1a8", S(3))
        for kx in (mid - 12, mid + 12):
            b += f'<circle cx="{kx}" cy="{(dy0+dy1)//2}" r="7" fill="{knob}" {S(3)}/>'
        b += f'<rect x="{x0+20}" y="{dy0+12}" width="10" height="200" rx="5" fill="#ffffff" opacity=".45"/>'
    # 아래 서랍
    b += f'<rect x="{x0+12}" y="{dy1+12}" width="{x1-x0-24}" height="{bot-dy1-30}" rx="6" fill="{col}" {S(4)}/>'
    b += f'<rect x="{mid-22}" y="{(dy1+bot)//2-8}" width="44" height="12" rx="6" fill="{knob}" {S(3)}/>'
    if v == 0:
        b += f'<path d="M{x0+20} {top+40} l26 -6 l-6 22 z" fill="#e8d36a" {S(3)}/>'  # 낡은 스티커
    return b


# ───────────── 책상 + 의자 (오른쪽, 윗면 y=550, x 745~985) ─────────────
def desk(v):
    x0, x1, top, bot = 745, 985, 550, 712
    col, deep, light = [("#a89e92", "#8f8578", "#bdb4a8"), ("#d9a46c", "#c0864f", "#e8bd8c"),
                        ("#fffaf0", "#eadfce", "#ffffff"), ("#a7d3f5", "#86bce8", "#c9e5fb")][v]
    ch, chd = [("#8a8f96", "#72777e"), ("#fff4dc", "#f3dfb8"), ("#ffb3c1", "#f594a8"), ("#ffd36e", "#f2bf4e")][v]
    b = ''
    # 다리 + 서랍장
    b += f'<rect x="{x0+12}" y="{top+20}" width="20" height="{bot-top-14}" rx="5" fill="{deep}" {S(4)}/>'
    b += f'<rect x="{x1-110}" y="{top+20}" width="98" height="{bot-top-14}" rx="6" fill="{col}" {S(5)}/>'
    for i in range(3):
        yy = top + 34 + i * 44
        b += f'<rect x="{x1-100}" y="{yy}" width="78" height="36" rx="5" fill="{light}" {S(4)}/>'
        b += f'<rect x="{x1-72}" y="{yy+13}" width="22" height="9" rx="4" fill="{deep}" {S(3)}/>'
    b += f'<rect x="{x0+30}" y="{top+22}" width="{x1-x0-140}" height="14" fill="{deep}" {S(4)}/>'
    # 상판
    b += f'<rect x="{x0-6}" y="{top}" width="{x1-x0+12}" height="26" rx="8" fill="{col}" {S(5)}/>'
    b += f'<rect x="{x0+6}" y="{top+5}" width="120" height="7" rx="3" fill="#ffffff" opacity=".4"/>'
    if v == 0:
        b += f'<path d="M{x0+150} {top+4} l14 18 M{x0+40} {top+30} l10 40" stroke="{deep}" stroke-width="4"/>'
        b += f'<rect x="{x1-100}" y="{top+78}" width="78" height="36" rx="5" fill="#6f665c" {S(4)} transform="rotate(4 {x1-60} {top+96})"/>'
    # 의자 (책상 앞)
    cx = 850
    b += f'<rect x="{cx-44}" y="626" width="88" height="96" rx="20" fill="{ch}" {S(5)}/>'
    if v == 1:
        for k in (-20, 0, 20):
            b += f'<line x1="{cx+k}" y1="640" x2="{cx+k}" y2="708" stroke="{chd}" stroke-width="6"/>'
    if v == 2:
        b += heart(cx, 670, 14, "#fffaf0", S(3))
    if v == 3:
        b += star(cx, 672, 18, "#fffaf0", S(3))
    b += f'<rect x="{cx-10}" y="718" width="20" height="30" fill="{chd}" {S(4)}/>'
    for lx, ly in ((cx - 54, 880), (cx + 40, 880)):
        b += f'<rect x="{lx}" y="760" width="14" height="{ly-760}" rx="5" fill="{chd}" {S(4)}/>'
    b += f'<rect x="{cx-66}" y="738" width="132" height="34" rx="12" fill="{ch}" {S(5)}/>'
    b += f'<rect x="{cx-56}" y="744" width="50" height="7" rx="3" fill="#ffffff" opacity=".45"/>'
    if v == 0:  # 테이프로 붙인 방석
        b += f'<path d="M{cx-20} 738 l26 34 M{cx+4} 738 l-24 34" stroke="#d8d3c4" stroke-width="10"/>'
    return b


# ───────────── 침대 (가운데, 이불 윗면 y 760~890) ─────────────
def bed(v):
    col, deep, light = [("#9a8f84", "#827769", "#b0a598"), ("#fffaf0", "#eadfce", "#ffffff"),
                        ("#d9a46c", "#c0864f", "#e8bd8c"), ("#a9e0c8", "#8fcdb2", "#cdeedd")][v]
    bl, bld, blt = [("#a7a39b", "#8f8b83", "#bfbcb5"), ("#ffc2cf", "#f7a3b6", "#ffdfe6"),
                    ("#8fa8e8", "#7590d8", "#b9c9f2"), ("#ffe07a", "#f4c94e", "#fff0b0")][v]
    b = ''
    # 머리판
    b += f'<path d="M345 700 L345 520 Q345 450 420 450 L640 450 Q715 450 715 520 L715 700 Z" fill="{col}" {S(6)}/>'
    if v == 0:
        b += f'<path d="M380 480 l20 30 l-14 20" fill="none" {S(3)} opacity=".6"/>'
    elif v == 1:
        for k, xx in enumerate(range(400, 680, 70)):
            b += f'<rect x="{xx}" y="478" width="30" height="150" rx="15" fill="{deep}"/>'
    elif v == 2:
        b += f'<path d="M380 520 Q530 470 680 520" fill="none" stroke="{deep}" stroke-width="10"/>'
        b += star(530, 505, 16, "#ffd36e", S(3))
    else:
        for xx in range(395, 680, 48):
            b += f'<circle cx="{xx}" cy="520" r="9" fill="{light}" {S(3)}/>'
    b += f'<path d="M370 510 Q372 480 398 472" fill="none" stroke="#ffffff" stroke-width="8" opacity=".5"/>'
    # 매트리스 윗면 (사다리꼴)
    b += f'<path d="M360 632 L700 632 L752 902 L308 902 Z" fill="{"#e8e2d8" if v == 0 else "#fffdf8"}" {S(5)}/>'
    # 베개
    pc = ["#d9d3c7", "#ffffff", "#fff6c8", "#ffffff"][v]
    if v == 0:
        b += f'<path d="M408 652 Q402 642 420 640 L620 646 Q640 648 636 664 L632 716 Q630 728 612 726 L420 722 Q404 722 404 708 Z" fill="{pc}" {S(5)} transform="rotate(-4 520 684)"/>'
        b += f'<ellipse cx="560" cy="690" rx="26" ry="12" fill="#c4b89f" opacity=".7"/>'
    else:
        for px in (390, 530):
            b += f'<rect x="{px}" y="644" width="140" height="80" rx="30" fill="{pc}" {S(5)}/>'
            b += f'<path d="M{px+20} 664 Q{px+70} 656 {px+120} 664" fill="none" stroke="{blt if v != 1 else "#ffe3ea"}" stroke-width="6"/>'
        if v == 1:
            b += heart(600, 686, 11, "#ff9fb4", S(3))
        if v == 3:
            b += f'<rect x="452" y="660" width="116" height="60" rx="22" fill="#ffb3c1" {S(4)}/>'
    # 몸판 (앞면)
    b += f'<rect x="300" y="905" width="460" height="98" rx="14" fill="{col}" {S(6)}/>'
    for lx in (322, 714):
        b += f'<rect x="{lx}" y="998" width="24" height="24" rx="5" fill="{deep}" {S(4)}/>'
    # 이불
    if v == 0:  # 구겨진 회색 이불, 한쪽이 흘러내림
        p = ('M343 738 Q400 724 450 744 Q520 728 590 746 Q650 730 717 742 L752 900 Q760 950 744 962 '
             'Q700 952 660 966 Q600 952 540 968 Q480 950 420 966 Q360 954 318 964 Q300 950 308 900 Z')
        b += f'<path d="{p}" fill="{bl}" {S(5)}/>'
        b += f'<path d="M310 860 Q280 920 292 1010 Q300 1030 330 1024 Q340 960 330 900 Z" fill="{bld}" {S(5)}/>'
        for d in ('M380 790 Q420 800 450 780', 'M520 820 Q560 800 600 830', 'M420 870 Q470 856 500 880',
                  'M630 770 Q660 790 690 780', 'M600 900 Q640 920 690 900', 'M470 760 l20 20'):
            b += f'<path d="{d}" fill="none" stroke="{bld}" stroke-width="6"/>'
        b += f'<rect x="560" y="850" width="44" height="34" rx="4" fill="#bfb6a6" {S(3)} transform="rotate(10 582 867)"/>'
        return b
    p = 'M345 740 L715 740 L752 902 Q758 940 752 966 L308 966 Q302 940 308 902 Z'
    b += f'<path d="{p}" fill="{bl}" {S(5)}/>'
    b += f'<path d="M308 902 L752 902 Q758 940 752 966 L308 966 Q302 940 308 902 Z" fill="{bld}" {S(5)}/>'
    if v == 1:  # 하트
        for hx, hy in ((420, 800), (540, 820), (650, 795), (470, 870), (610, 875), (360, 870), (700, 865)):
            b += heart(hx, hy, 10, "#ffffff", 'opacity=".9"')
        for hx in range(340, 740, 50):
            b += heart(hx + 10, 934, 8, "#ffffff", 'opacity=".9"')
    elif v == 2:  # 별 무늬
        for sx, sy, r in ((410, 800, 12), (530, 830, 10), (650, 800, 13), (460, 875, 9), (600, 878, 11), (700, 868, 8), (360, 862, 8)):
            b += star(sx, sy, r, "#fff1a8")
        for sx in range(340, 740, 60):
            b += f'<circle cx="{sx}" cy="934" r="5" fill="#fff1a8"/>'
    else:  # 체크 퀼트
        for k in range(1, 6):
            t = k / 6
            b += f'<path d="M{345 + (530-345)*t*2 if t <= .5 else 530 + (715-530)*(t-.5)*2} 740 L{308 + (530-308)*t*2 if t <= .5 else 530 + (752-530)*(t-.5)*2} 902" stroke="{bld}" stroke-width="6" opacity=".8"/>'
        for yy in (794, 848):
            lx = 345 - (yy - 740) * 37 / 162
            b += f'<line x1="{lx}" y1="{yy}" x2="{1060-lx}" y2="{yy}" stroke="{bld}" stroke-width="6" opacity=".8"/>'
        for k in range(1, 8):
            xx = 308 + k * 444 / 8
            b += f'<line x1="{xx}" y1="904" x2="{xx}" y2="964" stroke="{blt}" stroke-width="6"/>'
    # 접힌 윗단
    b += f'<path d="M343 736 L717 736 L724 768 L336 768 Z" fill="{blt}" {S(5)}/>'
    b += f'<path d="M330 780 Q326 830 314 880" fill="none" stroke="#ffffff" stroke-width="8" opacity=".45"/>'
    return b


# ───────────── 협탁 + 스탠드 (침대 왼쪽, 윗면 y=580) ─────────────
def lamp(v):
    x0, x1, top, bot = 212, 336, 580, 712
    col, deep, light = [("#8c7660", "#76624e", "#a08a74"), ("#fffaf0", "#eadfce", "#ffffff"),
                        ("#d9a46c", "#c0864f", "#e8bd8c"), ("#a9e0c8", "#8fcdb2", "#cdeedd")][v]
    b = ''
    for fx in (x0 + 10, x1 - 28):
        b += f'<rect x="{fx}" y="{bot-10}" width="18" height="22" rx="4" fill="{deep}" {S(4)}/>'
    b += f'<rect x="{x0+6}" y="{top+16}" width="{x1-x0-12}" height="{bot-top-14}" rx="8" fill="{col}" {S(5)}/>'
    b += f'<rect x="{x1-30}" y="{top+22}" width="18" height="{bot-top-26}" rx="5" fill="{deep}"/>'
    for i in range(2):
        yy = top + 30 + i * 46
        b += f'<rect x="{x0+18}" y="{yy}" width="{x1-x0-36}" height="38" rx="6" fill="{light}" {S(4)}/>'
        b += f'<circle cx="{(x0+x1)//2}" cy="{yy+19}" r="6" fill="{"#ffd36e" if v else "#c9bca9"}" {S(3)}/>'
    b += f'<rect x="{x0-4}" y="{top}" width="{x1-x0+8}" height="22" rx="7" fill="{col}" {S(5)}/>'
    lx = 246
    if v == 0:  # 구부러진 맨 전구 스탠드
        b += f'<ellipse cx="{lx}" cy="{top-4}" rx="26" ry="8" fill="#8a7c6a" {S(4)}/>'
        b += f'<path d="M{lx} {top-6} L{lx} {top-90} Q{lx} {top-120} {lx+30} {top-110}" fill="none" stroke="#8a7c6a" stroke-width="9"/>'
        b += f'<circle cx="{lx+36}" cy="{top-100}" r="13" fill="#e8e0d4" {S(4)}/>'
        b += f'<path d="M{x0+40} {top+60} l20 10" stroke="{deep}" stroke-width="4"/>'
        return b
    if v == 1:  # 버섯 램프
        b += f'<ellipse cx="{lx}" cy="{top-90}" rx="70" ry="50" fill="#fff3a8" opacity=".35"/>'
        b += f'<path d="M{lx-14} {top-2} L{lx-10} {top-70} L{lx+10} {top-70} L{lx+14} {top-2} Z" fill="#fff4dc" {S(5)}/>'
        b += f'<path d="M{lx-46} {top-66} Q{lx-46} {top-130} {lx} {top-130} Q{lx+46} {top-130} {lx+46} {top-66} Z" fill="#ff9fb4" {S(5)}/>'
        for cx, cy, r in ((lx - 22, top - 96, 7), (lx + 12, top - 110, 6), (lx + 26, top - 82, 6)):
            b += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#ffffff"/>'
    elif v == 2:  # 달 무드등
        b += f'<ellipse cx="{lx}" cy="{top-60}" rx="74" ry="60" fill="#fff3a8" opacity=".4"/>'
        b += f'<path d="M{lx-24} {top-2} L{lx-16} {top-18} L{lx+16} {top-18} L{lx+24} {top-2} Z" fill="#c0864f" {S(4)}/>'
        b += f'<circle cx="{lx}" cy="{top-62}" r="44" fill="#fff1a8" {S(5)}/>'
        b += f'<circle cx="{lx-14}" cy="{top-74}" r="9" fill="#f6e08a"/><circle cx="{lx+16}" cy="{top-50}" r="7" fill="#f6e08a"/><circle cx="{lx+10}" cy="{top-84}" r="5" fill="#f6e08a"/>'
        b += f'<path d="M{lx-30} {top-80} Q{lx-26} {top-96} {lx-12} {top-100}" fill="none" stroke="#ffffff" stroke-width="6"/>'
    else:  # 구름 조명
        b += f'<ellipse cx="{lx}" cy="{top-60}" rx="76" ry="54" fill="#fff3a8" opacity=".35"/>'
        b += f'<rect x="{lx-5}" y="{top-40}" width="10" height="38" fill="#fffaf0" {S(4)}/>'
        b += f'<ellipse cx="{lx}" cy="{top-4}" rx="24" ry="7" fill="#fffaf0" {S(4)}/>'
        b += cloud(lx, top - 62, 22, "#ffffff", S(5))
        b += f'<circle cx="{lx-12}" cy="{top-68}" r="3" fill="{INK}"/><circle cx="{lx+12}" cy="{top-68}" r="3" fill="{INK}"/>'
        b += f'<path d="M{lx-6} {top-60} Q{lx} {top-54} {lx+6} {top-60}" fill="none" {S(3)}/>'
        b += f'<ellipse cx="{lx-22}" cy="{top-60}" rx="6" ry="4" fill="#ffb3c1"/><ellipse cx="{lx+22}" cy="{top-60}" rx="6" ry="4" fill="#ffb3c1"/>'
    return b


# ───────────── 러그 (침대 앞) ─────────────
def rug(v):
    cx, cy = 530, 1170
    if v == 0:
        return ''
    if v == 1:  # 동그란 크림 + 술
        b = ''
        for k in range(36):
            import math
            a = k / 36 * 2 * math.pi
            x, y = cx + 360 * math.cos(a), cy + 120 * math.sin(a)
            x2, y2 = cx + 384 * math.cos(a), cy + 134 * math.sin(a)
            b += f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" {S(4)}/>'
        b += f'<ellipse cx="{cx}" cy="{cy}" rx="362" ry="122" fill="#fff4dc" {S(5)}/>'
        b += f'<ellipse cx="{cx}" cy="{cy}" rx="300" ry="96" fill="none" stroke="#f3dfb8" stroke-width="12"/>'
        b += f'<ellipse cx="{cx}" cy="{cy}" rx="220" ry="66" fill="none" stroke="#ffc2cf" stroke-width="8"/>'
        return b
    if v == 2:  # 구름 러그
        b = (f'<g transform="translate({cx} {cy}) scale(1 .52) translate({-cx} {-cy})">'
             + cloud(cx, cy + 60, 165, "#e9f4fd", S(9)) + cloud(cx, cy + 60, 130, "#ffffff", '') + '</g>')
        return b
    # 별 러그
    b = f'<g transform="translate({cx} {cy}) scale(1 .42) translate({-cx} {-cy})">'
    b += star(cx, cy + 20, 330, "#ffd36e", S(10))
    b += star(cx, cy + 20, 250, "none", 'stroke="#fff1a8" stroke-width="16"')
    b += '</g>'
    return b


# ───────────── 화분 (왼쪽 앞 구석) ─────────────
def plant(v):
    x, y = 92, 1310
    pot = ["#a89884", "#ffffff", "#d9845a", "#ffc2cf"][v]
    b = ''
    if v == 0:  # 시든 식물
        b += f'<path d="M{x} {y-110} Q{x-20} {y-200} {x-60} {y-190}" fill="none" stroke="#9c8e5c" stroke-width="7"/>'
        b += f'<path d="M{x} {y-110} Q{x+10} {y-220} {x+44} {y-180}" fill="none" stroke="#9c8e5c" stroke-width="7"/>'
        b += f'<path d="M{x} {y-110} Q{x+4} {y-170} {x-10} {y-240}" fill="none" stroke="#9c8e5c" stroke-width="6"/>'
        b += f'<ellipse cx="{x-66}" cy="{y-180}" rx="20" ry="10" fill="#c9b77a" {S(3)}/>'
        b += f'<ellipse cx="{x+50}" cy="{y-172}" rx="18" ry="9" fill="#c9b77a" {S(3)}/>'
        b += f'<ellipse cx="{x+60}" cy="{y-8}" rx="16" ry="6" fill="#c9b77a" {S(3)} transform="rotate(20 {x+60} {y-8})"/>'
    elif v == 1:  # 몬스테라
        for i, (ang, L) in enumerate(((-48, 230), (-20, 270), (6, 285), (28, 245), (44, 195))):
            b += f'<g transform="rotate({ang} {x} {y-110})">'
            b += f'<path d="M{x} {y-110} L{x} {y-110-L+60}" stroke="#4f9c62" stroke-width="7"/>'
            b += f'<path d="M{x} {y-110-L} Q{x+70} {y-110-L+20} {x+52} {y-110-L+90} Q{x+20} {y-110-L+110} {x} {y-110-L+80} Q{x-20} {y-110-L+110} {x-52} {y-110-L+90} Q{x-70} {y-110-L+20} {x} {y-110-L} Z" fill="{"#5aa86e" if i % 2 else "#6dbb7e"}" {S(4)}/>'
            b += f'<path d="M{x} {y-110-L+6} L{x} {y-110-L+80}" stroke="#3f8a52" stroke-width="4"/>'
            for s in (-1, 1):
                b += f'<path d="M{x+s*52} {y-110-L+50} L{x+s*22} {y-110-L+48}" {S(4)}/>'
            b += '</g>'
    elif v == 2:  # 선인장
        b += f'<path d="M{x-24} {y-110} L{x-24} {y-300} Q{x-24} {y-330} {x} {y-330} Q{x+24} {y-330} {x+24} {y-300} L{x+24} {y-110} Z" fill="#6dbb7e" {S(5)}/>'
        b += f'<path d="M{x-24} {y-190} L{x-50} {y-190} Q{x-62} {y-190} {x-62} {y-205} L{x-62} {y-250} Q{x-62} {y-266} {x-48} {y-266} Q{x-36} {y-266} {x-36} {y-250} L{x-36} {y-214} L{x-24} {y-214} Z" fill="#6dbb7e" {S(5)}/>'
        b += f'<path d="M{x+24} {y-160} L{x+50} {y-160} Q{x+62} {y-160} {x+62} {y-175} L{x+62} {y-220} Q{x+62} {y-236} {x+48} {y-236} Q{x+36} {y-236} {x+36} {y-220} L{x+36} {y-184} L{x+24} {y-184} Z" fill="#6dbb7e" {S(5)}/>'
        b += f'<path d="M{x} {y-320} L{x} {y-120}" stroke="#4f9c62" stroke-width="5"/>'
        for fx, fy in ((x, y - 336), (x - 48, y - 272), (x + 48, y - 242)):
            for a in range(5):
                b += f'<ellipse cx="{fx}" cy="{fy-6}" rx="5" ry="9" fill="#ff8fa3" transform="rotate({a*72} {fx} {fy})"/>'
            b += f'<circle cx="{fx}" cy="{fy}" r="4" fill="#ffd36e"/>'
    else:  # 튤립
        for i, (dx, h, c) in enumerate(((-40, 200, "#ff8fa3"), (-12, 250, "#ffd36e"), (16, 225, "#c7a6ff"), (42, 190, "#ff8fa3"))):
            fx, fy = x + dx, y - 110 - h
            b += f'<path d="M{x+dx*0.4} {y-110} Q{fx} {y-110-h*0.5} {fx} {fy}" fill="none" stroke="#4f9c62" stroke-width="6"/>'
            b += f'<path d="M{fx-18} {fy-30} L{fx-9} {fy-18} L{fx} {fy-32} L{fx+9} {fy-18} L{fx+18} {fy-30} Q{fx+20} {fy+8} {fx} {fy+8} Q{fx-20} {fy+8} {fx-18} {fy-30} Z" fill="{c}" {S(4)}/>'
        for dx, r in ((-30, -20), (30, 20)):
            b += f'<path d="M{x} {y-110} Q{x+dx} {y-180} {x+dx*1.6} {y-220} Q{x+dx*0.4} {y-170} {x} {y-110} Z" fill="#6dbb7e" {S(4)}/>'
    b += f'<path d="M{x-58} {y-120} L{x+58} {y-120} L{x+44} {y} L{x-44} {y} Z" fill="{pot}" {S(5)}/>'
    b += f'<rect x="{x-66}" y="{y-140}" width="132" height="28" rx="8" fill="{pot}" {S(5)}/>'
    b += f'<path d="M{x+28} {y-112} L{x+52} {y-112} L{x+40} {y-4} L{x+22} {y-4} Z" fill="#000" opacity=".1"/>'
    if v == 1:
        b += f'<path d="M{x-40} {y-70} L{x+40} {y-70}" stroke="#ffc2cf" stroke-width="8"/>'
    if v == 3:
        b += heart(x - 6, y - 64, 12, "#ffffff", S(3))
    if v == 0:
        b += f'<path d="M{x-20} {y-90} l14 30 l-10 20" fill="none" {S(3)}/>'
    return b


SLOTS = [("wall", wall), ("floor", floor), ("window", window), ("frame", frame), ("wardrobe", wardrobe),
         ("desk", desk), ("bed", bed), ("lamp", lamp), ("rug", rug), ("plant", plant)]

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in SLOTS:
        for v in range(4):
            (OUT / f"bedroom_{name}_{v}.svg").write_text(svg(fn(v)))
    # 미리보기용 합본 (스타일 0 / 1 / 2 / 3 전부)
    prev = OUT.parent / ".render"
    prev.mkdir(exist_ok=True)
    for v in range(4):
        (prev / f"bedroom_all_{v}.svg").write_text(svg("\n".join(fn(v) for _, fn in SLOTS)))
    print("ok")
