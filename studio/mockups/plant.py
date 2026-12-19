"""An original hanging plant in a soft watercolour style: rope from the ceiling, a terracotta pot, trailing vines
with heart-shaped leaves in mixed greens. Drawn at 2x and scaled down so the edges stay soft."""
import math, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops

def _cr(pts, n=6):
    out = []; P = [pts[-1]] + pts + pts[:2]
    for k in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[k - 1], P[k], P[k + 1], P[k + 2]
        for t in [i / n for i in range(n)]:
            t2, t3 = t * t, t * t * t
            out.append(tuple(.5 * (2 * p1[q] + (-p0[q] + p2[q]) * t + (2 * p0[q] - 5 * p1[q] + 4 * p2[q] - p3[q]) * t2 + (-p0[q] + 3 * p1[q] - 3 * p2[q] + p3[q]) * t3) for q in (0, 1)))
    return out

HALF = [(0.0, -0.5), (0.42, -0.82), (0.82, -0.58), (0.92, -0.1), (0.66, 0.45), (0.3, 0.85), (0.0, 1.15)]
LEAF = _cr(HALF + [(-x, y) for x, y in reversed(HALF[1:-1])])

def heart(d, x, y, r, ang, col, vein):
    """A pothos leaf: shallow notch at the stem, wide shoulders, long pointed tip hanging down."""
    c, s = math.cos(ang), math.sin(ang)
    rot = lambda px, py: (x + (px * c - py * s) * r, y + (px * s + py * c) * r)
    d.polygon([rot(px, py) for px, py in LEAF], fill=col)
    d.line([rot(0, -.45), rot(0, .2), rot(.02, 1.0)], fill=vein, width=max(2, int(r / 10)), joint='curve')
    for sy in (-.1, .35):
        for sx in (-1, 1): d.line([rot(0, sy), rot(sx * .5, sy - .25)], fill=vein, width=max(1, int(r / 16)))

def plant(seed=4, S=2):
    rnd = random.Random(seed)
    W, H = 420 * S, 900 * S
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    rope = (0x8A, 0x6A, 0x4A, 255)
    px, py = 200 * S, 230 * S                               # pot centre top
    for dx in (-48, 0, 48):                                 # three ropes meeting at the hook
        d.line([(px, 0), (px + dx * S, py + 6 * S)], fill=rope, width=3 * S)
    # pot (terracotta, slightly tapered) with a darker rim
    pw, ph = 64 * S, 92 * S
    pot = [(px - pw, py), (px + pw, py), (px + pw * .78, py + ph), (px - pw * .78, py + ph)]
    d.polygon(pot, fill=(0xD9, 0x7B, 0x5A, 255))
    d.polygon([(px + pw * .25, py), (px + pw, py), (px + pw * .78, py + ph), (px + pw * .2, py + ph)], fill=(0xC6, 0x68, 0x4A, 255))
    d.rectangle((px - pw - 4 * S, py - 4 * S, px + pw + 4 * S, py + 14 * S), fill=(0xC9, 0x6A, 0x4C, 255))
    d.ellipse((px - pw, py - 12 * S, px + pw, py + 12 * S), fill=(0x6B, 0x45, 0x30, 255))
    greens = [(0x3E, 0x7A, 0x4A), (0x5B, 0x95, 0x5A), (0x7C, 0xAE, 0x6E), (0x2F, 0x63, 0x3D), (0x9C, 0xC2, 0x82)]
    stem = (0x4F, 0x86, 0x4E, 255)
    leaves = []
    # a crown of leaves over the rim
    for k in range(9):
        a = -1.2 + k * .3
        leaves.append((px + math.sin(a) * pw * .95, py - 18 * S + rnd.uniform(-10, 10) * S, rnd.uniform(26, 34) * S, a * .5))
    # trailing vines
    for v in range(5):
        x = px + rnd.uniform(-.9, .9) * pw; y = py + 10 * S
        length = rnd.uniform(.45, 1.0) * (H - py - 40 * S)
        drift = rnd.uniform(-1, 1)
        pts = [(x, y)]; steps = int(length / (14 * S))
        for i in range(steps):
            y += 14 * S; x += (drift * 3 + 7 * math.sin(i / 3.5 + v)) * S * .6
            pts.append((x, y))
        d.line(pts, fill=stem, width=3 * S, joint='curve')
        for i in range(2, len(pts), 3):
            sx, sy = pts[i]; side = 1 if (i // 3) % 2 else -1
            r = rnd.uniform(18, 30) * S * (1 - .35 * i / len(pts))
            leaves.append((sx + side * r * .6, sy + r * .5, r, -side * rnd.uniform(.25, .6)))
    rnd.shuffle(leaves)
    for (x, y, r, a) in leaves:
        c = rnd.choice(greens)
        heart(d, x, y, r, a, c + (235,), tuple(min(255, v + 45) for v in c) + (200,))
    # watercolour feel: soft edge darkening and a slight paper bloom
    al = L.getchannel('A')
    edge = ImageChops.subtract(al, al.filter(ImageFilter.MinFilter(5)))
    dark = Image.new('RGBA', L.size, (0x24, 0x40, 0x2A, 0)); dark.putalpha(edge.point(lambda p: p * 55 // 255))
    L.alpha_composite(dark)
    L = L.filter(ImageFilter.GaussianBlur(.8 * S))
    return L.resize((W // S, H // S), Image.LANCZOS)

if __name__ == '__main__':
    p = plant(); bg = Image.new('RGBA', p.size, (250, 248, 242, 255)); bg.alpha_composite(p); bg.save('/tmp/fcv/plant_test.png')
