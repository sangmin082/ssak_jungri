#!/usr/bin/env python3
"""효과음을 합성해 SsakJungri/Audio/*.wav 로 쓴다 (외부 음원 없음, 라이선스 걱정 없음)."""
import math, pathlib, random, struct, wave

RATE = 44100
OUT = pathlib.Path(__file__).resolve().parent.parent / "SsakJungri/Audio"


def write(name, samples):
    OUT.mkdir(parents=True, exist_ok=True)
    peak = max(1e-9, max(abs(s) for s in samples))
    with wave.open(str(OUT / f"{name}.wav"), "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(s / peak * 0.85 * 32767)) for s in samples))


def env(t, a, d):
    return min(1, t / a) * math.exp(-t / d) if a > 0 else math.exp(-t / d)


def tone(freq, dur, a=0.004, d=0.08, harmonics=((1, 1), (2, .3), (3, .1)), bend=0.0):
    out = []
    phase = 0.0
    for i in range(int(dur * RATE)):
        t = i / RATE
        f = freq * (1 + bend * math.exp(-t / 0.03))
        phase += 2 * math.pi * f / RATE
        out.append(env(t, a, d) * sum(g * math.sin(h * phase) for h, g in harmonics))
    return out


def mix(*tracks):
    n = max(len(t) for t, _ in tracks)
    out = [0.0] * n
    for t, offset in tracks:
        o = int(offset * RATE)
        for i, s in enumerate(t):
            if o + i < n:
                out[o + i] += s
            else:
                out.append(s)
    return out


# 담기: 통통 튀는 "뽁" — 콤보마다 반음씩 올라간다
for k in range(10):
    f = 520 * (2 ** (k * 2 / 12))
    write(f"pop_{k}", tone(f, 0.16, d=0.045, bend=0.6, harmonics=((1, 1), (2, .25))))

# 보관 칸: 부드러운 "톡"
write("tray", tone(260, 0.14, d=0.04, bend=0.3, harmonics=((1, 1), (1.5, .2))))

# 상자 닫힘: 딸깍 + 반짝
random.seed(3)
click = [random.uniform(-1, 1) * math.exp(-i / RATE / 0.006) * 0.6 for i in range(int(0.03 * RATE))]
write("box", mix((click, 0), (tone(1047, 0.35, d=0.12), 0.03), (tone(1568, 0.35, d=0.12), 0.09)))

# 클리어: 도미솔도 아르페지오
notes = [523, 659, 784, 1047, 1319]
write("win", mix(*[(tone(f, 0.6, d=0.25, harmonics=((1, 1), (2, .2), (4, .05))), i * 0.09) for i, f in enumerate(notes)]))

# 실패: 내려가는 "뿌우"
fail = []
phase = 0.0
for i in range(int(0.5 * RATE)):
    t = i / RATE
    f = 330 * (1 - 0.45 * t / 0.5) * (1 + 0.03 * math.sin(2 * math.pi * 9 * t))
    phase += 2 * math.pi * f / RATE
    fail.append(math.exp(-t / 0.3) * (math.sin(phase) + 0.3 * math.sin(2 * phase)))
write("fail", fail)

# 코인: 짧은 두 음
write("coin", mix((tone(1319, 0.12, d=0.05), 0), (tone(1760, 0.3, d=0.1), 0.07)))

# 버튼: 아주 짧은 틱
write("tap", tone(880, 0.06, d=0.015, harmonics=((1, 1),)))

# 꾸미기 완료: 반짝반짝
write("decor", mix(*[(tone(f, 0.5, d=0.2), i * 0.06) for i, f in enumerate([1047, 1319, 1568, 2093, 1568, 2093])]))
print("ok")
