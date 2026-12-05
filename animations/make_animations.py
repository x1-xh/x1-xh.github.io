"""Render the project thumbnails for Kaelix, Cortex and Offline Mesh as looping GIFs.

Run from the repository root:
    uv run --with pillow animations/make_animations.py
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, S = 720, 480, 2          # output size, supersampling factor
FPS = 20
OUT = Path(__file__).resolve().parent.parent / "assets"

BG, PANEL, EDGE = "#0b1020", "#151d33", "#2c3a5e"
TEXT, MUTED = "#eef2ff", "#8391b5"
BLUE, GREEN, RED, ORANGE = "#4cc2ff", "#3ddc97", "#ff5d6c", "#ffa24c"


def font(size, bold=True):
    return ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", size * S, index=1 if bold else 0)


def mix(a, b, t):
    a, b = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b))
    t = max(0.0, min(1.0, t))
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def span(t, start, end):
    """Eased 0..1 progress of time t through the window [start, end]."""
    p = max(0.0, min(1.0, (t - start) / (end - start)))
    return p * p * (3 - 2 * p)


def lerp(p, q, t):
    return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (W * S, H * S), BG)
        self.d = ImageDraw.Draw(self.img)
        for x in range(24, W, 32):
            for y in range(24, H, 32):
                self.dot((x, y), 1.5, "#1b2440")

    def box(self, x, y, w, h, r=12, fill=PANEL, line=EDGE, width=3):
        self.d.rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S], r * S,
                                 fill=fill, outline=line, width=width * S)

    def dot(self, c, r, fill=None, line=None, width=3):
        self.d.ellipse([(c[0] - r) * S, (c[1] - r) * S, (c[0] + r) * S, (c[1] + r) * S],
                       fill=fill, outline=line, width=width * S)

    def arc(self, c, r, start, end, color, width=5):
        self.d.arc([(c[0] - r) * S, (c[1] - r) * S, (c[0] + r) * S, (c[1] + r) * S],
                   start, end, fill=color, width=width * S)

    def line(self, pts, color, width=4):
        self.d.line([(x * S, y * S) for x, y in pts], fill=color, width=width * S, joint="curve")

    def dashed(self, p, q, color, phase=0.0, width=4):
        length = math.dist(p, q)
        s = (phase % 22) - 22
        while s < length:
            a, b = max(s, 0), min(s + 12, length)
            if b > a:
                self.line([lerp(p, q, a / length), lerp(p, q, b / length)], color, width)
            s += 22

    def text(self, c, s, size, color=TEXT, anchor="mm", bold=True):
        self.d.text((c[0] * S, c[1] * S), s, font=font(size, bold), fill=color, anchor=anchor)

    def done(self):
        return self.img.resize((W, H), Image.LANCZOS)


# ------------------------------------------------------------------ Kaelix
def kaelix(t):
    """6s loop: click deploy, Kaelix builds, Docker runs it on your server, traffic flows."""
    c = Canvas()
    click, build, ship, live = span(t, .5, .8), span(t, .9, 2.6), span(t, 2.7, 3.6), span(t, 3.6, 4.0)
    fade = 1 - span(t, 5.55, 5.95)          # reset the new container before looping
    live *= fade

    c.text((36, 46), "kaelix", 40, anchor="lm")
    c.text((684, 48), "self-hosted PaaS", 22, MUTED, anchor="rm", bold=False)

    # dashboard with deploy button
    c.box(30, 130, 180, 200)
    for i, wdt in enumerate((110, 140, 80)):
        c.box(50, 158 + i * 26, wdt, 10, 5, EDGE, EDGE, 0)
    pressed = 0.4 <= t <= 0.85
    c.box(50, 250 + (3 if pressed else 0), 140, 52, 10, mix(BLUE, "#ffffff", .35 if pressed else 0), BLUE, 0)
    c.text((120, 276 + (3 if pressed else 0)), "deploy", 24, BG)
    cur = lerp((190, 360), (145, 280), span(t, 0, .45))
    cur = lerp(cur, (190, 360), span(t, 1.0, 1.6))
    if 0.45 < t < 1.0:
        c.dot((145, 280), 10 + 40 * click, line=mix(TEXT, BG, click))

    x, y = cur
    c.d.polygon([(px * S, py * S) for px, py in
                 ((x, y), (x, y + 34), (x + 9, y + 26), (x + 15, y + 40), (x + 23, y + 36), (x + 17, y + 23), (x + 28, y + 22))],
                fill=TEXT, outline=BG, width=2 * S)

    # engine
    core = (330, 230)
    c.dashed((210, 230), (278, 230), EDGE, t * 60)
    c.dashed((382, 230), (468, 230), EDGE, t * 60)
    c.dot(core, 52, PANEL, EDGE)
    c.text(core, "K", 48, ORANGE)
    if .9 <= t < 2.7:
        c.arc(core, 66, t * 360, t * 360 + 100, ORANGE, 7)
    if .5 < t < .9:
        c.dot(lerp((210, 230), (278, 230), span(t, .5, .9)), 9, BLUE)

    # build progress
    c.box(260, 318, 140, 16, 8, PANEL, EDGE, 2)
    if build * fade > .06:
        c.box(260, 318, 140 * build, 16, 8, mix(BG, GREEN if build >= 1 else ORANGE, fade), EDGE, 0)

    # your server
    c.box(468, 100, 224, 276, 16)
    c.text((580, 126), "your server", 22, MUTED)
    slots = [152, 224, 296]
    for i, name in enumerate(("blog", "api")):
        y = slots[i]
        c.box(488, y, 184, 58, 10, "#1d2946", GREEN, 3)
        c.dot((514, y + 29), 8 + 1.5 * math.sin(t * math.tau / 1.5 + i * 2), GREEN)
        c.text((538, y + 29), name, 24, anchor="lm")
    y = slots[2]
    c.box(488, y, 184, 58, 10, BG, EDGE, 2)
    if t >= 2.7 and fade > 0:
        pos = lerp((298, 201), (488, y), ship)
        w, h = 64 + 120 * ship, 58
        pos = (pos[0], pos[1] - 60 * math.sin(math.pi * ship))
        edge = mix(ORANGE, GREEN, live) if fade >= 1 else mix(BG, GREEN, fade)
        c.box(pos[0], pos[1], w, h, 10, mix(BG, "#1d2946", fade), edge, 3)
        if ship >= 1:
            c.dot((514, y + 29), 8, mix(BG, mix(ORANGE, GREEN, live), fade))
            c.text((538, y + 29), "web", 24, mix(BG, TEXT, fade), anchor="lm")

    # requests flowing back once live
    if 4.0 <= t <= 5.5:
        for k in range(3):
            p = ((t - 4.0) * 1.4 + k / 3) % 1
            c.dot(lerp((468, 230), (382, 230), p), 7, GREEN)

    if t < .9:
        label, col = "1. click deploy", BLUE
    elif t < 2.7:
        label, col = "2. kaelix builds it", ORANGE
    elif t < 3.8:
        label, col = "3. docker runs it", ORANGE
    else:
        label, col = "4. live on your hardware", GREEN
    c.text((360, 430), label, 32, col)
    return c.done()


# ------------------------------------------------------------------ Cortex
def cortex(t):
    """5s loop: the model asks, Cortex checks, a tool runs, the result goes back."""
    c = Canvas()
    c.text((36, 46), "cortex", 40, anchor="lm")
    c.text((684, 48), "terminal AI agent", 22, MUTED, anchor="rm", bold=False)

    ask, run = [(200, 215), (280, 215)], [(440, 215), (520, 215)]
    back = [(600, 270), (600, 335), (120, 335), (120, 270)]
    for pts in (ask, run):
        c.dashed(pts[0], pts[1], EDGE)
    for p, q in zip(back, back[1:]):
        c.dashed(p, q, EDGE)

    def node(x, name, color, active):
        c.box(x, 160, 160, 110, 14, mix(PANEL, color, .18 * active), mix(EDGE, color, active), 4)
        c.text((x + 80, 215), name, 28, mix(MUTED, TEXT, active))

    node(40, "model", BLUE, max(1 - span(t, .6, .8), span(t, 4.4, 4.7)))
    node(280, "cortex", ORANGE, span(t, 1.2, 1.4) * (1 - span(t, 2.2, 2.4)))
    node(520, "tools", GREEN, span(t, 2.8, 3.0) * (1 - span(t, 3.6, 3.8)))

    def travel(pts, start, end, color):
        if not start <= t < end:
            return
        lengths = [math.dist(p, q) for p, q in zip(pts, pts[1:])]
        left = span(t, start, end) * sum(lengths)
        for (p, q), n in zip(zip(pts, pts[1:]), lengths):
            if left <= n:
                c.dot(lerp(p, q, left / n), 11, color)
                return
            left -= n

    travel(ask, .7, 1.3, BLUE)
    travel(run, 2.2, 2.9, ORANGE)
    travel(back, 3.6, 4.5, GREEN)

    if t < 1.2:
        label, col = "model asks", BLUE
    elif t < 2.8:
        label, col = "cortex checks", ORANGE
    elif t < 3.6:
        label, col = "tool runs", GREEN
    elif t < 4.6:
        label, col = "result goes back", GREEN
    else:
        label, col = "model asks", BLUE
    c.text((360, 430), label, 32, col)
    return c.done()


# ------------------------------------------------------------- Offline Mesh
NODES = [(95, 330), (275, 205), (450, 330), (625, 205)]
HOPS = [(.8, 1.8), (2.1, 3.1), (3.4, 4.4)]      # when the packet crosses each link


def phone(c, pos, name, color, glow):
    x, y = pos
    if glow > 0:
        c.dot(pos, 66, mix(BG, color, .2 * glow))
    c.box(x - 32, y - 52, 64, 104, 14, PANEL, mix(EDGE, color, glow), 4)
    c.box(x - 11, y - 44, 22, 5, 2, EDGE, EDGE, 0)
    c.text((x, y + 5), name, 36, mix(MUTED, TEXT, glow))


def mesh(t):
    """6s loop: an SOS hops A -> B -> C -> D over Bluetooth with TTL counting down."""
    c = Canvas()
    fade = 1 - span(t, 5.5, 5.95)
    c.text((36, 46), "offline mesh", 36, anchor="lm")
    # crossed-out signal bars
    for i in range(4):
        c.box(598 + i * 20, 62 - 12 * (i + 1), 12, 12 * (i + 1), 3, EDGE, EDGE, 0)
    c.line([(590, 12), (682, 68)], RED, 6)
    c.text((684, 90), "no internet", 20, RED, anchor="rm")

    for i, (start, end) in enumerate(HOPS):
        a, b = NODES[i], NODES[i + 1]
        c.dashed(a, b, EDGE, 0)
        done = span(t, start, end)
        if done > 0:
            c.line([a, lerp(a, b, done)], mix(BG, RED, fade), 5)

    arrivals = [.25] + [end for _, end in HOPS]
    for i, pos in enumerate(NODES):
        # Bluetooth advertising rings from whichever phone currently holds the message
        since = t - arrivals[i]
        for k in range(3):
            age = since - k * .22
            if 0 < age < .9:
                c.dot(pos, 55 + 80 * age, line=mix(RED, BG, age / .9), width=3)
    for i, pos in enumerate(NODES):
        phone(c, pos, "ABCD"[i], GREEN if i == 3 else RED, span(t, arrivals[i] - .1, arrivals[i] + .2) * fade)

    for i, (start, end) in enumerate(HOPS):
        if start <= t < end:
            x, y = lerp(NODES[i], NODES[i + 1], span(t, start, end))
            c.box(x - 40, y - 23, 80, 46, 23, RED, "#ffffff", 3)
            c.text((x, y), "SOS", 24, "#ffffff")
            c.box(x - 46, y - 68, 92, 34, 8, BG, ORANGE, 2)
            c.text((x, y - 51), f"TTL {5 - i}", 22, ORANGE)

    if t >= 4.4 and fade > 0:
        pop = span(t, 4.4, 4.7)
        c.dot((662, 150), 26 * pop, mix(BG, GREEN, fade))
        if pop > .8:
            c.line([(650, 150), (659, 160), (676, 140)], BG, 6)

    if t < .8:
        label, col = "A sends an SOS", RED
    elif t < 4.4:
        hop = 1 + sum(t >= s for s, _ in HOPS[1:])
        label, col = f"hop {hop} over Bluetooth LE", TEXT
    else:
        label, col = "delivered to D, 3 hops", GREEN
    c.text((360, 430), label, 32, col)
    return c.done()


def save(name, scene, seconds=6):
    frames = [scene(i / FPS) for i in range(int(seconds * FPS))]
    # one shared palette keeps colours from flickering between frames
    sheet = Image.new("RGB", (W, H * 8))
    for k in range(8):
        sheet.paste(frames[k * len(frames) // 8], (0, k * H))
    palette = sheet.quantize(colors=128)
    frames = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    path = OUT / f"{name}.gif"
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0, optimize=True)
    print(f"{path.name}: {len(frames)} frames, {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    save("kaelix", kaelix)
    save("cortex", cortex, seconds=5)
    save("offline-mesh", mesh)
