#!/usr/bin/env python3
"""앱 아이콘 SVG: 주문 상자에서 물건들이 톡톡 튀어나오는 그림 (게임의 물건 그림을 그대로 쓴다)."""
import pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
INK = "#4a3426"


def item(name, x, y, size, rot=0):
    src = (ROOT / "items" / f"{name}.svg").read_text()
    inner = re.sub(r"^.*?<svg[^>]*>", "", src, flags=re.S).rsplit("</svg>", 1)[0]
    return (f'<g transform="rotate({rot} {x + size/2} {y + size/2})">'
            f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 256 256">{inner}</svg></g>')


body = f'''<rect width="1024" height="1024" fill="#ffd9cc"/>
<circle cx="512" cy="470" r="400" fill="#ffe8de"/>
{''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#ffffff" opacity=".8"/>' for x, y, r in ((170,190,18),(860,240,14),(820,140,9),(140,620,11),(900,560,16)))}
{item("toy_2", 300, 150, 300, -14)}
{item("candle_3", 520, 120, 280, 12)}
{item("mug_3", 175, 330, 250, -18)}
{item("clock_1", 600, 330, 250, 16)}
<g stroke="{INK}" stroke-width="20" stroke-linejoin="round">
  <path d="M190 560 L834 560 L800 900 Q796 930 766 930 L258 930 Q228 930 224 900 Z" fill="#7db8f5"/>
  <path d="M150 520 L874 520 Q894 520 894 540 L894 590 Q894 610 874 610 L150 610 Q130 610 130 590 L130 540 Q130 520 150 520 Z" fill="#4f92db"/>
</g>
<path d="M740 625 L800 625 L770 905 L720 905 Z" fill="#000" opacity=".12"/>
<rect x="260" y="640" width="40" height="180" rx="20" fill="#fff" opacity=".35"/>
<g stroke="{INK}" stroke-width="16" stroke-linejoin="round" fill="#ffd36e">
  <path d="M512 680 l26 54 l60 8 l-44 42 l11 59 l-53 -28 l-53 28 l11 -59 l-44 -42 l60 -8 Z"/>
</g>
<g fill="#ffffff"><path d="M830 380 l10 30 l30 10 l-30 10 l-10 30 l-10 -30 l-30 -10 l30 -10 Z"/>
<path d="M190 300 l8 24 l24 8 l-24 8 l-8 24 l-8 -24 l-24 -8 l24 -8 Z"/></g>
'''
out = ROOT / ".render"
out.mkdir(exist_ok=True)
(out / "icon.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">{body}</svg>')
print(out / "icon.svg")
