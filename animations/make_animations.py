"""Render the Kaelix, Cortex and Offline Mesh animations used on the site.

Run from the repository root:
    uv run --with pillow animations/make_animations.py
Writes GIFs to assets/.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, S, FPS = 720, 480, 2, 20
INK, GREY, LINE, BLUE, RED = "#1a1a1a", "#6b6b6b", "#c4c4c4", "#1772d0", "#d93a3a"
OUT = Path(__file__).resolve().parent.parent / "assets"


def span(t, start, end):
    p = max(0.0, min(1.0, (t - start) / (end - start)))
    return p * p * (3 - 2 * p)


def lerp(p, q, t):
    return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t


class Page:
    def __init__(self, t):
        self.t = t
        self.img = Image.new("RGB", (W * S, H * S), "#ffffff")
        self.d = ImageDraw.Draw(self.img)

    def text(self, x, y, s, size, color=INK):
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size * S)
        self.d.text((x * S, y * S), s, font=font, fill=color, anchor="mm")

    def rect(self, x, y, w, h, active, r=8):
        self.d.rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S], r * S, fill="#ffffff",
                                 outline=BLUE if active else LINE, width=(4 if active else 2) * S)

    def box(self, x, y, w, h, title, note, active):
        self.rect(x, y, w, h, active)
        self.text(x + w / 2, y + h / 2 - 15, title, 34)
        self.text(x + w / 2, y + h / 2 + 23, note, 22, GREY)

    def line(self, pts, arrow=True):
        self.d.line([(x * S, y * S) for x, y in pts], fill=LINE, width=2 * S)
        if arrow:
            (px, py), (x, y) = pts[-2], pts[-1]
            a = math.atan2(y - py, x - px)
            head = [(x, y)] + [(x - 13 * math.cos(a + k), y - 13 * math.sin(a + k)) for k in (.45, -.45)]
            self.d.polygon([(hx * S, hy * S) for hx, hy in head], fill=GREY)

    def travel(self, pts, start, end, color=BLUE):
        if not start <= self.t < end:
            return
        lengths = [math.dist(p, q) for p, q in zip(pts, pts[1:])]
        left = span(self.t, start, end) * sum(lengths)
        for (p, q), n in zip(zip(pts, pts[1:]), lengths):
            if left <= n:
                x, y = lerp(p, q, left / n)
                self.d.ellipse([(x - 9) * S, (y - 9) * S, (x + 9) * S, (y + 9) * S], fill=color)
                return
            left -= n

    def done(self):
        self.d.rectangle([0, 0, W * S - 1, H * S - 1], outline="#dddddd", width=3 * S)
        return self.img.resize((W, H), Image.LANCZOS)


def kaelix(t):
    p = Page(t)
    deploy, ship = [(215, 223), (265, 223)], [(450, 223), (500, 223)]
    p.line(deploy)
    p.line(ship)
    p.box(35, 168, 180, 110, "Deploy", "one click", t < .5)
    p.box(270, 168, 180, 110, "Kaelix", "builds", 1.0 <= t < 1.9)
    p.rect(505, 108, 180, 230, 2.4 <= t < 2.8)
    p.text(595, 140, "Your server", 26)
    for i, name in enumerate(("blog", "api", "web")):
        if name == "web" and t < 2.6:
            continue
        y = 172 + i * 52
        p.rect(525, y, 140, 38, name == "web" and t < 4.2, r=6)
        p.text(595, y + 19, name, 22, GREY)
    p.travel(deploy, .5, 1.0)
    p.travel(ship, 1.9, 2.4)
    return p.done()


def cortex(t):
    p = Page(t)
    ask, run = [(215, 223), (265, 223)], [(455, 223), (505, 223)]
    log = [(360, 278), (360, 340)]
    back = [(595, 168), (595, 90), (125, 90), (125, 168)]
    for pts in (ask, run, log, back):
        p.line(pts)
    p.text(360, 66, "result", 22, GREY)
    p.box(35, 168, 180, 110, "Model", "proposes", t < .5 or t >= 4.4)
    p.box(270, 168, 180, 110, "Cortex", "checks", 1.0 <= t < 1.7)
    p.box(505, 168, 180, 110, "Tools", "sandboxed", 2.2 <= t < 3.1)
    p.box(270, 340, 180, 100, "SQLite", "run log", 3.4 <= t < 4.0)
    p.travel(ask, .5, 1.0)
    p.travel(run, 1.7, 2.2)
    p.travel(log, 2.9, 3.4)
    p.travel(back, 3.4, 4.4)
    return p.done()


def mesh(t):
    p = Page(t)
    phones = [(95, 290), (275, 170), (450, 290), (625, 170)]
    hops = [(.6, 1.4), (1.8, 2.6), (3.0, 3.8)]
    holds = [(0, .6), (1.4, 1.8), (2.6, 3.0), (3.8, 4.7)]
    for a, b in zip(phones, phones[1:]):
        p.line([a, b], arrow=False)
    for (x, y), name, (start, end) in zip(phones, "ABCD", holds):
        p.rect(x - 38, y - 58, 76, 116, start <= t < end, r=12)
        p.text(x, y, name, 34)
    for (start, end), a, b in zip(hops, phones, phones[1:]):
        p.travel([lerp(a, b, .22), lerp(a, b, .78)], start, end, RED)
    p.text(360, 420, "SOS over Bluetooth, no internet", 22, GREY)
    return p.done()


def save(name, scene, seconds=5):
    frames = [scene(i / FPS) for i in range(seconds * FPS)]
    sheet = Image.new("RGB", (W, H * 8))
    for k in range(8):
        sheet.paste(frames[k * len(frames) // 8], (0, k * H))
    palette = sheet.quantize(colors=64)
    frames = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    OUT.mkdir(exist_ok=True)
    path = OUT / f"{name}.gif"
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0, optimize=True)
    print(f"{path.name}: {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    save("kaelix", kaelix)
    save("cortex", cortex)
    save("offline-mesh", mesh)
