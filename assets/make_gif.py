import os, math, sys
from PIL import Image, ImageDraw, ImageFont

S = 2
W, H = 880 * S, 520 * S
BG = (251, 251, 249)
WHITE = (255, 255, 255)
INK = (28, 27, 26)
MUTED = (107, 106, 102)
LINE = (223, 221, 216)
ACCENT = (47, 111, 95)
REJECT = (154, 59, 54)

FD = "/usr/share/fonts/truetype/dejavu"
def f(n, s): return ImageFont.truetype(os.path.join(FD, n), s * S)
SANS_B = lambda s: f("DejaVuSans-Bold.ttf", s)
SANS   = lambda s: f("DejaVuSans.ttf", s)
MONO   = lambda s: f("DejaVuSansMono.ttf", s)
MONO_B = lambda s: f("DejaVuSansMono-Bold.ttf", s)

def mix(c, a):
    a = max(0.0, min(1.0, a))
    return tuple(int(BG[i] + (c[i] - BG[i]) * a) for i in range(3))

SLOTS_Y = [120 * S, 220 * S, 320 * S, 420 * S]
LX, RX = 180 * S, 700 * S
L = [(LX, y) for y in SLOTS_Y]
Rn = [(RX, y) for y in SLOTS_Y]
LNAMES = ["planner", "scanner", "router", "worker"]
RNAMES = ["executor", "archive", "billing", "mailer"]

PAIRS = [
    (0, 0, ACCENT),
    (0, 1, ACCENT),
    (1, 0, ACCENT),
    (1, 2, REJECT),
    (2, 1, ACCENT),
    (1, 1, ACCENT),
    (2, 3, ACCENT),
    (3, 2, ACCENT),
    (3, 3, ACCENT),
    (0, 2, ACCENT),
]

T = 66
SPACING = 20 * S
SPEEDK = 12
DOT_R = 4 * S
REFF = 36 * S

def count(t):
    if t < 0.12: return 1.0
    if t < 0.42: return 1.0 + 3.0 * ((t - 0.12) / 0.30)
    if t < 0.60: return 4.0
    if t < 0.88: return 4.0 - 3.0 * ((t - 0.60) / 0.28)
    return 1.0

def head(d, cx, cy, label, a):
    if a <= 0.02: return
    sc = 0.65 + 0.35 * a
    hw, hh = 26 * S * sc, 23 * S * sc
    d.rounded_rectangle([cx - hw, cy - hh, cx + hw, cy + hh], radius=8 * S,
                        fill=mix(WHITE, a), outline=mix(MUTED, a), width=2 * S)
    d.line([cx, cy - hh, cx, cy - hh - 11 * S * sc], fill=mix(MUTED, a), width=2 * S)
    ar = 3 * S
    ay = cy - hh - 11 * S * sc
    d.ellipse([cx - ar, ay - ar, cx + ar, ay + ar], fill=mix(ACCENT, a))
    ex = 10 * S * sc
    er = 4 * S * sc
    for sx in (-ex, ex):
        d.ellipse([cx + sx - er, cy - 4 * S - er, cx + sx + er, cy - 4 * S + er], fill=mix(ACCENT, a))
    d.line([cx - 9 * S * sc, cy + 9 * S * sc, cx + 9 * S * sc, cy + 9 * S * sc], fill=mix(MUTED, a), width=2 * S)
    w = d.textlength(label, font=MONO_B(12))
    d.text((cx - w / 2, cy + hh + 6 * S), label, font=MONO_B(12), fill=mix(INK, a))

def edge(a, b):
    ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay
    dist = math.hypot(dx, dy)
    ux, uy = dx / dist, dy / dist
    return (ax + ux * REFF, ay + uy * REFF), dist - 2 * REFF, (ux, uy)

def frame(fi):
    t = fi / T
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((60 * S, 34 * S), "agenTalk", font=SANS_B(30), fill=INK)
    d.text((62 * S, 74 * S), "one JSON message, from 1:1 to n:m", font=SANS(15), fill=MUTED)

    c = count(t)
    alpha = [max(0.0, min(1.0, c - i)) for i in range(4)]
    phase = (fi / T) * SPACING * SPEEDK

    for idx, (i, j, col) in enumerate(PAIRS):
        a = min(alpha[i], alpha[j])
        if a <= 0.02: continue
        src, dst = (L[i], Rn[j]) if idx % 2 == 0 else (Rn[j], L[i])
        p0, length, (ux, uy) = edge(src, dst)
        d.line([p0, (p0[0] + ux * length, p0[1] + uy * length)], fill=mix(LINE, a), width=1 * S)
        start = phase % SPACING
        k = 0
        while True:
            dd = k * SPACING + start
            k += 1
            if dd > length: break
            x, y = p0[0] + ux * dd, p0[1] + uy * dd
            d.ellipse([x - DOT_R, y - DOT_R, x + DOT_R, y + DOT_R], fill=mix(col, a))

    for i in range(4):
        head(d, L[i][0], L[i][1], LNAMES[i], alpha[i])
        head(d, Rn[i][0], Rn[i][1], RNAMES[i], alpha[i])

    n = sum(1 for a in alpha if a >= 0.5)
    cap = "%d senders     %d recipients" % (n, n)
    w = d.textlength(cap, font=MONO_B(15))
    d.text((W / 2 - w / 2, 470 * S), cap, font=MONO_B(15), fill=MUTED)
    return img.resize((W // S, H // S), Image.LANCZOS)

frames = [frame(i) for i in range(T)]
name = sys.argv[1] if len(sys.argv) > 1 else "agentalk-exchange.gif"
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), name)
frames[0].save(out, save_all=True, append_images=frames[1:], duration=60, loop=0, optimize=True)
print("wrote", out, "frames:", len(frames))
