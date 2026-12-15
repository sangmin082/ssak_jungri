#!/usr/bin/env python3
"""거실 방 그림 레이어를 SVG로 만든다 → art/room/living_<슬롯>_<스타일>.svg

캔버스 1000×1350. 레이어는 모두 같은 크기, 투명 배경이라 겹쳐 그리면 방이 된다.
스타일 0은 '낡은 상태'(꾸미기 전), 1~3은 고를 수 있는 꾸민 상태.
가구의 위치·모양은 스타일과 상관없이 같다 → 물건 놓는 자리(Engine/Rooms.swift)가 변하지 않는다.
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


# ───────────── 벽 ─────────────
def wall(v):
    base = ["#d8cdbd", "#fbe7d3", "#d3efe0", "#f9d6da"][v]
    deep = ["#c9bca9", "#f3d7bf", "#bfe3d0", "#f1c0c7"][v]
    panel = ["#cbbfae", "#f6dcc4", "#c4e6d4", "#f3c7cd"][v]
    b = f'<rect x="0" y="0" width="{W}" height="660" fill="{base}"/>'
    if v == 0:  # 얼룩과 금
        b += f'<ellipse cx="520" cy="160" rx="70" ry="40" fill="{deep}"/>'
        b += f'<ellipse cx="900" cy="560" rx="60" ry="30" fill="{deep}"/>'
        b += f'<path d="M470 40 L490 90 L470 120 L500 170" fill="none" {S(4)} opacity=".6"/>'
        b += f'<path d="M940 300 L910 340 L930 380" fill="none" {S(4)} opacity=".6"/>'
    elif v == 1:  # 세로 줄무늬
        for x in range(0, W, 60):
            b += f'<rect x="{x}" y="0" width="26" height="520" fill="{deep}"/>'
    elif v == 2:  # 물방울
        for row, y in enumerate(range(30, 520, 70)):
            for x in range(30 + (35 if row % 2 else 0), W, 70):
                b += f'<circle cx="{x}" cy="{y}" r="9" fill="#ffffff" opacity=".75"/>'
    else:  # 작은 꽃
        for row, y in enumerate(range(40, 520, 90)):
            for x in range(40 + (45 if row % 2 else 0), W, 90):
                for a in range(5):
                    b += f'<circle cx="{x}" cy="{y}" r="7" fill="#ffffff" opacity=".8" transform="rotate({a*72} {x} {y}) translate(0 -9)"/>'
                b += f'<circle cx="{x}" cy="{y}" r="5" fill="#ffd36e"/>'
    # 아래 판넬 + 몰딩
    b += f'<rect x="0" y="520" width="{W}" height="140" fill="{panel}"/>'
    for x in range(30, W, 190):
        b += f'<rect x="{x}" y="545" width="150" height="90" rx="8" fill="none" stroke="{deep}" stroke-width="6"/>'
    b += f'<rect x="-10" y="510" width="{W+20}" height="16" fill="#fffaf0" {S(4)}/>'
    b += f'<rect x="-10" y="640" width="{W+20}" height="26" fill="#fffaf0" {S(4)}/>'
    return b


# ───────────── 바닥 ─────────────
def floor(v):
    b = ''
    if v == 0:
        b += f'<rect x="0" y="660" width="{W}" height="{H-660}" fill="#b8aa98"/>'
        for i, y in enumerate(range(660, H, 70)):
            b += f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="#9c8e7c" stroke-width="5"/>'
            for x in range((i % 3) * 110 + 60, W, 330):
                b += f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y+70}" stroke="#9c8e7c" stroke-width="5"/>'
        b += f'<path d="M640 1240 l30 10 l-12 22 l28 6" fill="none" stroke="#8a7c6a" stroke-width="4"/>'
    elif v == 1:
        b += f'<rect x="0" y="660" width="{W}" height="{H-660}" fill="#e0aa72"/>'
        for i, y in enumerate(range(660, H, 70)):
            b += f'<rect x="0" y="{y+52}" width="{W}" height="18" fill="#d39a61"/>'
            b += f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="#c0864f" stroke-width="4"/>'
            for x in range((i % 3) * 120 + 80, W, 360):
                b += f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y+70}" stroke="#c0864f" stroke-width="4"/>'
    elif v == 2:  # 헤링본
        b += f'<rect x="0" y="660" width="{W}" height="{H-660}" fill="#f0cf9e"/>'
        for row, y in enumerate(range(660, H, 50)):
            for x in range(-50, W + 50, 100):
                c = "#e6bf88" if (row + x // 100) % 2 else "#f0cf9e"
                b += f'<polygon points="{x},{y} {x+50},{y} {x+100},{y+50} {x+50},{y+50}" fill="{c}" stroke="#d3a970" stroke-width="3"/>'
    else:  # 체크 타일
        for row, y in enumerate(range(660, H, 85)):
            for col, x in enumerate(range(0, W, 85)):
                c = "#cdeedd" if (row + col) % 2 else "#fffaf0"
                b += f'<rect x="{x}" y="{y}" width="85" height="85" fill="{c}"/>'
        b += f'<rect x="0" y="660" width="{W}" height="{H-660}" fill="none" stroke="#b9dcc9" stroke-width="0"/>'
    b += f'<rect x="0" y="660" width="{W}" height="14" fill="#000" opacity=".08"/>'
    return b


# ───────────── 창문 ─────────────
def window(v):
    x0, y0, x1, y1 = 110, 90, 380, 430
    b = f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="10" fill="#bfe6ff" {S(6)}/>'
    b += f'<ellipse cx="190" cy="170" rx="44" ry="22" fill="#ffffff"/><ellipse cx="225" cy="160" rx="34" ry="24" fill="#ffffff"/>'
    b += f'<ellipse cx="320" cy="400" rx="90" ry="70" fill="#8fd3a0"/><ellipse cx="160" cy="420" rx="70" ry="50" fill="#7cc490"/>'
    b += f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="10" fill="none" {S(6)}/>'
    frame = "#9a8f84" if v == 0 else "#fffaf0"
    b += f'<rect x="{x0-14}" y="{y0-14}" width="{x1-x0+28}" height="{y1-y0+28}" rx="16" fill="none" stroke="{frame}" stroke-width="18"/>'
    b += f'<rect x="{x0-23}" y="{y0-23}" width="{x1-x0+46}" height="{y1-y0+46}" rx="20" fill="none" {S(5)}/>'
    b += f'<line x1="{(x0+x1)//2}" y1="{y0}" x2="{(x0+x1)//2}" y2="{y1}" stroke="{frame}" stroke-width="12"/>'
    b += f'<line x1="{x0}" y1="{(y0+y1)//2}" x2="{x1}" y2="{(y0+y1)//2}" stroke="{frame}" stroke-width="12"/>'
    # 창턱 (물건 놓는 자리)
    b += f'<rect x="{x0-40}" y="{y1+18}" width="{x1-x0+80}" height="24" rx="6" fill="{frame}" {S(5)}/>'
    if v == 0:  # 부러진 블라인드
        for i, y in enumerate(range(y0 + 6, 300, 22)):
            tilt = 10 if i in (4, 7) else 0
            b += f'<rect x="{x0+4}" y="{y}" width="{x1-x0-8}" height="12" rx="3" fill="#cfc7bc" stroke="#9a8f84" stroke-width="3" transform="rotate({tilt} {x0+60} {y})"/>'
        return b
    col, deep = [None, ("#ffb3c1", "#f594a8"), ("#ffd36e", "#f2bf4e"), ("#c7a6ff", "#b18ef0")][v]
    b += f'<rect x="{x0-60}" y="{y0-50}" width="{x1-x0+120}" height="14" rx="7" fill="#c98f5a" {S(4)}/>'
    for side in (0, 1):
        if side == 0:
            p = f'M{x0-60} {y0-36} L{x0+50} {y0-36} Q{x0+30} 260 {x0+56} 300 Q{x0+20} 400 {x0+10} {y1+10} L{x0-64} {y1+10} Z'
        else:
            p = f'M{x1+60} {y0-36} L{x1-50} {y0-36} Q{x1-30} 260 {x1-56} 300 Q{x1-20} 400 {x1-10} {y1+10} L{x1+64} {y1+10} Z'
        b += f'<path d="{p}" fill="{col}" {S(5)}/>'
        fx = x0 - 30 if side == 0 else x1 + 30
        b += f'<path d="M{fx} {y0-30} Q{fx+(8 if side==0 else -8)} 300 {fx} {y1}" fill="none" stroke="{deep}" stroke-width="10"/>'
        if v == 2:
            for yy in range(y0, y1, 40):
                b += f'<line x1="{fx-24}" y1="{yy}" x2="{fx+24}" y2="{yy}" stroke="#ffffff" stroke-width="6" opacity=".7"/>'
        ty = 300
        tx = x0 + 30 if side == 0 else x1 - 30
        b += f'<ellipse cx="{tx}" cy="{ty}" rx="22" ry="12" fill="{deep}" {S(4)}/>'
    if v == 3:
        for i, x in enumerate(range(x0 - 50, x1 + 60, 36)):
            c = ["#ffd36e", "#ff8f8f", "#8ec5ff", "#8fd3b6"][i % 4]
            b += f'<circle cx="{x}" cy="{y0-12 + (8 if i % 2 else 0)}" r="8" fill="{c}" {S(3)}/>'
    return b


# ───────────── 액자 ─────────────
def frame(v):
    x, y, w, h = 650, 120, 230, 190
    if v == 0:
        return (f'<g transform="rotate(-8 {x+w/2} {y+h/2})"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#e8e0d4" {S(5)}/>'
                f'<rect x="{x+18}" y="{y+18}" width="{w-36}" height="{h-36}" fill="#d9cfc0" {S(4)}/>'
                f'<path d="M{x+40} {y+40} L{x+w-40} {y+h-40}" stroke="#bfb3a2" stroke-width="5"/></g>'
                f'<circle cx="{x+w/2}" cy="{y-20}" r="6" fill="{INK}"/>')
    fc = ["", "#c98f5a", "#fffaf0", "#ffd36e"][v]
    b = f'<path d="M{x+w/2} {y-30} L{x+40} {y} M{x+w/2} {y-30} L{x+w-40} {y}" fill="none" {S(4)}/>'
    b += f'<circle cx="{x+w/2}" cy="{y-30}" r="6" fill="{INK}"/>'
    b += f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fc}" {S(5)}/>'
    ix, iy, iw, ih = x + 20, y + 20, w - 40, h - 40
    if v == 1:  # 하트
        b += f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="#fff4ec" {S(4)}/>'
        cx, cy = x + w / 2, y + h / 2 + 8
        b += f'<path d="M{cx} {cy+40} C{cx-80} {cy-10} {cx-40} {cy-70} {cx} {cy-30} C{cx+40} {cy-70} {cx+80} {cy-10} {cx} {cy+40} Z" fill="#ff8fa3" {S(4)}/>'
    elif v == 2:  # 산
        b += f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="#cfeaff" {S(4)}/>'
        b += f'<path d="M{ix} {iy+ih} L{ix+60} {iy+50} L{ix+100} {iy+90} L{ix+140} {iy+40} L{ix+iw} {iy+ih} Z" fill="#8fd3b6" {S(4)}/>'
        b += f'<path d="M{ix+124} {iy+62} L{ix+140} {iy+40} L{ix+156} {iy+64} Z" fill="#ffffff"/>'
        b += f'<circle cx="{ix+40}" cy="{iy+34}" r="14" fill="#ffd36e" {S(3)}/>'
    else:  # 고양이
        b += f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="#ffe7ef" {S(4)}/>'
        cx, cy = x + w / 2, y + h / 2 + 14
        b += f'<path d="M{cx-44} {cy-20} L{cx-40} {cy-62} L{cx-14} {cy-38} L{cx+14} {cy-38} L{cx+40} {cy-62} L{cx+44} {cy-20} Q{cx+48} {cy+40} {cx} {cy+40} Q{cx-48} {cy+40} {cx-44} {cy-20} Z" fill="#ffb648" {S(4)}/>'
        b += f'<circle cx="{cx-18}" cy="{cy-4}" r="5" fill="{INK}"/><circle cx="{cx+18}" cy="{cy-4}" r="5" fill="{INK}"/>'
        b += f'<path d="M{cx-8} {cy+10} Q{cx} {cy+18} {cx+8} {cy+10}" fill="none" {S(3)}/>'
    return b


# ───────────── 선반 (윗면 y=430, x 600~900) ─────────────
def shelf(v):
    x0, x1, y = 590, 910, 430
    if v == 0:
        b = f'<g transform="rotate(3 {x0} {y})"><rect x="{x0}" y="{y}" width="{x1-x0}" height="26" fill="#b49a7c" {S(5)}/></g>'
        b += f'<path d="M{x0+40} {y+26} L{x0+40} {y+70} L{x0+80} {y+26}" fill="#9c8e7c" {S(4)}/>'
        return b
    col, deep = [None, ("#fffaf0", "#eadfce"), ("#d9a46c", "#c0864f"), ("#a9e0c8", "#8fcdb2")][v]
    b = ''
    for bx in (x0 + 50, x1 - 70):
        b += f'<path d="M{bx} {y+26} L{bx} {y+80} L{bx+40} {y+26} Z" fill="{deep}" {S(4)}/>'
    b += f'<rect x="{x0}" y="{y}" width="{x1-x0}" height="28" rx="6" fill="{col}" {S(5)}/>'
    b += f'<rect x="{x0+8}" y="{y+18}" width="{x1-x0-16}" height="6" rx="3" fill="{deep}"/>'
    if v == 2:  # 늘어진 아이비
        for i, x in enumerate(range(x0 + 20, x1, 70)):
            L = 60 + (i % 3) * 30
            b += f'<path d="M{x} {y+28} Q{x+10} {y+28+L/2} {x} {y+28+L}" fill="none" stroke="#5aa86e" stroke-width="5"/>'
            for k in range(1, 4):
                b += f'<ellipse cx="{x+(8 if k%2 else -8)}" cy="{y+28+L*k/4}" rx="10" ry="7" fill="#7cc490" {S(3)}/>'
    if v == 3:  # 전구 장식
        b += f'<path d="M{x0} {y+40} Q{(x0+x1)/2} {y+90} {x1} {y+40}" fill="none" {S(3)}/>'
        for i in range(8):
            t = (i + 0.5) / 8
            px = x0 + (x1 - x0) * t
            py = y + 40 + 4 * 50 * t * (1 - t)
            c = ["#ffd36e", "#ff8f8f", "#8ec5ff", "#c7a6ff"][i % 4]
            b += f'<circle cx="{px}" cy="{py+8}" r="8" fill="{c}" {S(3)}/>'
    return b


# ───────────── 스탠드 (왼쪽, 소파 옆) ─────────────
def lamp(v):
    x = 70
    if v == 0:  # 휘어진 맨 전구
        return (f'<path d="M{x} 900 L{x} 560 Q{x} 520 {x+30} 510" fill="none" stroke="#8a7c6a" stroke-width="10"/>'
                f'<ellipse cx="{x}" cy="905" rx="40" ry="10" fill="#8a7c6a" {S(4)}/>'
                f'<circle cx="{x+40}" cy="522" r="16" fill="#e8e0d4" {S(4)}/>')
    b = ''
    if v == 1:
        b += f'<line x1="{x}" y1="560" x2="{x}" y2="900" {S(12)}/><line x1="{x}" y1="560" x2="{x}" y2="900" stroke="#c98f5a" stroke-width="6"/>'
        b += f'<ellipse cx="{x}" cy="905" rx="44" ry="12" fill="#c98f5a" {S(4)}/>'
        b += f'<path d="M{x-60} 570 L{x-34} 460 L{x+34} 460 L{x+60} 570 Z" fill="#fff4dc" {S(5)}/>'
        b += f'<path d="M{x+20} 460 L{x+34} 460 L{x+60} 570 L{x+40} 570 Z" fill="#f3dfb8"/>'
    elif v == 2:  # 삼각대
        for dx in (-40, 0, 40):
            b += f'<line x1="{x}" y1="580" x2="{x+dx}" y2="905" {S(10)}/><line x1="{x}" y1="580" x2="{x+dx}" y2="905" stroke="#d9a46c" stroke-width="4"/>'
        b += f'<path d="M{x-58} 590 Q{x-60} 480 {x} 470 Q{x+60} 480 {x+58} 590 Z" fill="#ffd36e" {S(5)}/>'
        b += f'<path d="M{x+20} 474 Q{x+58} 484 {x+58} 590 L{x+34} 590 Z" fill="#f2bf4e"/>'
    else:  # 버섯 램프
        b += f'<rect x="{x-14}" y="560" width="28" height="340" rx="10" fill="#fff4dc" {S(5)}/>'
        b += f'<ellipse cx="{x}" cy="905" rx="46" ry="14" fill="#fff4dc" {S(5)}/>'
        b += f'<path d="M{x-70} 580 Q{x-70} 470 {x} 470 Q{x+70} 470 {x+70} 580 Z" fill="#ff8fa3" {S(5)}/>'
        for cx, cy, r in ((x - 30, 520, 10), (x + 20, 500, 8), (x + 40, 550, 9)):
            b += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#ffffff"/>'
    b += f'<ellipse cx="{x}" cy="600" rx="90" ry="30" fill="#fff3a8" opacity=".35"/>'
    return b


# ───────────── 큰 화분 (오른쪽 구석) ─────────────
def plant(v):
    x, y = 912, 968
    pot = ["#a89884", "#d9845a", "#fffaf0", "#8ec5ff"][v]
    b = ''
    if v == 0:  # 시든 식물
        b += f'<path d="M{x} {y-120} Q{x-20} {y-200} {x-60} {y-190}" fill="none" stroke="#9c8e5c" stroke-width="7"/>'
        b += f'<path d="M{x} {y-120} Q{x+10} {y-220} {x+40} {y-170}" fill="none" stroke="#9c8e5c" stroke-width="7"/>'
        b += f'<ellipse cx="{x-66}" cy="{y-180}" rx="20" ry="10" fill="#c9b77a" {S(3)}/>'
        b += f'<ellipse cx="{x+44}" cy="{y-160}" rx="18" ry="9" fill="#c9b77a" {S(3)}/>'
    elif v == 1:  # 떡갈나무 고무나무
        b += f'<path d="M{x} {y-120} L{x} {y-420}" stroke="#7a5a3a" stroke-width="10"/>'
        for i, (dx, dy, r) in enumerate(((-50, -230, -30), (45, -280, 30), (-40, -350, -20), (40, -390, 25), (0, -440, 0), (-55, -170, -40), (50, -190, 40))):
            b += f'<ellipse cx="{x+dx}" cy="{y+dy}" rx="40" ry="30" fill="{"#7cc490" if i%2 else "#5aa86e"}" {S(4)} transform="rotate({r} {x+dx} {y+dy})"/>'
    elif v == 2:  # 산세베리아
        for i, (dx, h, r) in enumerate(((-40, 300, -10), (-15, 360, -3), (12, 330, 4), (38, 280, 12))):
            b += f'<path d="M{x+dx-16} {y-110} Q{x+dx-20} {y-110-h*0.6} {x+dx} {y-110-h} Q{x+dx+20} {y-110-h*0.6} {x+dx+16} {y-110} Z" fill="{"#6dbb7e" if i%2 else "#4f9c62"}" {S(4)} transform="rotate({r} {x+dx} {y-110})"/>'
            b += f'<path d="M{x+dx-6} {y-140} Q{x+dx} {y-110-h*0.5} {x+dx+4} {y-120-h*0.8}" fill="none" stroke="#d8f0a8" stroke-width="4" transform="rotate({r} {x+dx} {y-110})"/>'
    else:  # 야자
        b += f'<path d="M{x} {y-120} Q{x+10} {y-280} {x-6} {y-380}" fill="none" stroke="#7a5a3a" stroke-width="12"/>'
        for r in (-150, -110, -70, -30, 10):
            b += f'<path d="M{x-6} {y-380} q50 -34 100 8 q-50 -8 -100 -8 z" fill="#7cc490" {S(4)} transform="rotate({r+90} {x-6} {y-380})"/>'
    b += f'<path d="M{x-62} {y-130} L{x+62} {y-130} L{x+48} {y} L{x-48} {y} Z" fill="{pot}" {S(5)}/>'
    b += f'<rect x="{x-70}" y="{y-150}" width="140" height="28" rx="8" fill="{pot}" {S(5)}/>'
    b += f'<path d="M{x+30} {y-122} L{x+56} {y-122} L{x+44} {y-4} L{x+24} {y-4} Z" fill="#000" opacity=".1"/>'
    if v == 0:
        b += f'<path d="M{x-20} {y-100} l14 30 l-10 20" fill="none" {S(3)}/>'
    return b


# ───────────── 소파 (좌석 윗면 y≈760, x 210~790) ─────────────
def sofa(v):
    col, deep, light = [("#a08a74", "#8c7660", "#b8a28c"), ("#8ec5ff", "#73aee9", "#b5d9ff"),
                        ("#ffd36e", "#f2bf4e", "#ffe4a0"), ("#ffb3c1", "#f594a8", "#ffd0da")][v]
    b = ''
    for lx in (170, 820):
        b += f'<rect x="{lx}" y="900" width="18" height="40" rx="4" fill="#7a5a3a" {S(4)}/>'
    b += f'<rect x="150" y="560" width="700" height="230" rx="40" fill="{col}" {S(6)}/>'
    if v == 3:
        for bx in range(250, 800, 125):
            b += f'<circle cx="{bx}" cy="650" r="7" fill="{deep}" {S(3)}/>'
    b += f'<rect x="130" y="760" width="740" height="150" rx="30" fill="{deep}" {S(6)}/>'
    b += f'<rect x="200" y="735" width="300" height="70" rx="22" fill="{light}" {S(5)}/>'
    b += f'<rect x="500" y="735" width="300" height="70" rx="22" fill="{light}" {S(5)}/>'
    for ax in (100, 800):
        b += f'<rect x="{ax}" y="640" width="100" height="270" rx="36" fill="{col}" {S(6)}/>'
        b += f'<rect x="{ax+14}" y="652" width="20" height="120" rx="10" fill="#ffffff" opacity=".35"/>'
    b += f'<rect x="180" y="580" width="24" height="140" rx="12" fill="#ffffff" opacity=".3"/>'
    if v == 0:  # 헝겊 덧댐
        b += f'<rect x="560" y="610" width="70" height="56" rx="6" fill="#c9b08f" {S(4)} transform="rotate(8 595 638)"/>'
        b += f'<path d="M575 615 l0 50 M615 620 l-4 50" stroke="{INK}" stroke-width="3" stroke-dasharray="6 6"/>'
        b += f'<path d="M300 760 l30 10 l-20 15" fill="none" {S(3)}/>'
    if v == 2:
        for sx in range(180, 860, 40):
            b += f'<line x1="{sx}" y1="790" x2="{sx}" y2="900" stroke="#ffe4a0" stroke-width="5" opacity=".7"/>'
    return b


# ───────────── 러그 ─────────────
def rug(v):
    if v == 0:
        return ''
    if v == 1:
        return (f'<ellipse cx="500" cy="1160" rx="430" ry="130" fill="#f3dfb8" {S(5)}/>'
                f'<ellipse cx="500" cy="1160" rx="370" ry="100" fill="none" stroke="#e2c690" stroke-width="10"/>'
                f'<ellipse cx="500" cy="1160" rx="300" ry="74" fill="none" stroke="#e2c690" stroke-width="8"/>')
    if v == 2:
        b = f'<rect x="90" y="1030" width="820" height="260" rx="18" fill="#cdeedd" {S(5)}/>'
        for i, x in enumerate(range(130, 880, 75)):
            b += f'<rect x="{x}" y="1040" width="34" height="240" fill="#a9e0c8"/>'
        for x in range(100, 910, 30):
            b += f'<line x1="{x}" y1="1290" x2="{x}" y2="1310" {S(4)}/>'
        return b
    b = f'<rect x="90" y="1030" width="820" height="260" rx="18" fill="#3d4a7a" {S(5)}/>'
    for sx, sy, r in ((180, 1090, 12), (300, 1240, 9), (420, 1070, 7), (780, 1100, 11), (850, 1240, 8), (640, 1260, 10), (220, 1180, 6)):
        b += f'<path d="M{sx} {sy-r*2} L{sx+r*0.6} {sy-r*0.6} L{sx+r*2} {sy} L{sx+r*0.6} {sy+r*0.6} L{sx} {sy+r*2} L{sx-r*0.6} {sy+r*0.6} L{sx-r*2} {sy} L{sx-r*0.6} {sy-r*0.6} Z" fill="#ffd36e"/>'
    b += f'<circle cx="560" cy="1150" r="50" fill="#ffb648" {S(4)}/>'
    b += f'<ellipse cx="560" cy="1150" rx="90" ry="20" fill="none" stroke="#ff8f8f" stroke-width="8" transform="rotate(-12 560 1150)"/>'
    return b


# ───────────── 탁자 (윗면 y≈1000, x 280~720) ─────────────
def table(v):
    if v == 0:  # 종이 상자 탁자
        return (f'<rect x="300" y="1000" width="400" height="190" rx="4" fill="#d3a971" {S(5)}/>'
                f'<rect x="290" y="985" width="420" height="30" rx="4" fill="#e2bd86" {S(5)}/>'
                f'<line x1="500" y1="985" x2="500" y2="1015" {S(4)}/>'
                f'<rect x="420" y="1060" width="160" height="40" fill="#f3e6cf" {S(4)}/>'
                f'<path d="M330 1030 l40 60 M640 1050 l20 30" stroke="#b9925d" stroke-width="5"/>')
    if v == 1:
        b = ''
        for lx in (310, 670):
            b += f'<rect x="{lx}" y="1010" width="26" height="170" rx="6" fill="#b8804a" {S(5)}/>'
        b += f'<rect x="280" y="1060" width="440" height="20" rx="6" fill="#c98f5a" {S(4)}/>'
        b += f'<rect x="270" y="985" width="460" height="40" rx="12" fill="#d9a46c" {S(5)}/>'
        b += f'<rect x="285" y="992" width="160" height="8" rx="4" fill="#ffffff" opacity=".35"/>'
        return b
    if v == 2:
        b = f'<path d="M490 1030 L470 1180 M510 1030 L530 1180" {S(10)}/>'
        b += f'<path d="M490 1030 L470 1180 M510 1030 L530 1180" stroke="#fffaf0" stroke-width="4"/>'
        b += f'<ellipse cx="500" cy="1185" rx="70" ry="14" fill="#fffaf0" {S(4)}/>'
        b += f'<ellipse cx="500" cy="1010" rx="240" ry="40" fill="#fffaf0" {S(5)}/>'
        b += f'<path d="M260 1010 Q260 1050 500 1050 Q740 1050 740 1010" fill="#eadfce" {S(5)}/>'
        return b
    b = ''
    for lx in (300, 680):
        b += f'<path d="M{lx} 1010 L{lx+(-10 if lx<500 else 10)} 1185" {S(12)}/><path d="M{lx} 1010 L{lx+(-10 if lx<500 else 10)} 1185" stroke="#8fcdb2" stroke-width="6"/>'
    b += f'<rect x="270" y="1000" width="460" height="80" rx="14" fill="#a9e0c8" {S(5)}/>'
    b += f'<rect x="400" y="1030" width="200" height="38" rx="8" fill="#cdeedd" {S(4)}/>'
    b += f'<circle cx="500" cy="1049" r="7" fill="#ffd36e" {S(3)}/>'
    b += f'<rect x="262" y="985" width="476" height="28" rx="10" fill="#cdeedd" {S(5)}/>'
    return b


SLOTS = [("wall", wall), ("floor", floor), ("window", window), ("frame", frame), ("shelf", shelf),
         ("lamp", lamp), ("sofa", sofa), ("plant", plant), ("rug", rug), ("table", table)]

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in SLOTS:
        for v in range(4):
            (OUT / f"living_{name}_{v}.svg").write_text(svg(fn(v)))
    # 미리보기용 합본 (스타일 0 / 1 / 2 / 3 전부)
    prev = OUT.parent / ".render"
    prev.mkdir(exist_ok=True)
    for v in range(4):
        (prev / f"living_all_{v}.svg").write_text(svg("\n".join(fn(v) for _, fn in SLOTS)))
    print("ok")
