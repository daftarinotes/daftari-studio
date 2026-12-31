"""More rugs for the café floor, in the spirit of classic Persian rugs (invented patterns):
sage floral with a cream border, red tree-of-life style with a navy border, a navy medallion, and a long runner."""
import math, random
from PIL import Image, ImageDraw, ImageFilter

def leaf(d, x, y, ang, L, col, w=.38):
    pts = []
    for t in range(0, 21):
        u = t / 20; r_ = math.sin(u * math.pi) * L * w
        pts.append((x + math.cos(ang) * u * L - math.sin(ang) * r_, y + math.sin(ang) * u * L + math.cos(ang) * r_))
    for t in range(20, -1, -1):
        u = t / 20; r_ = math.sin(u * math.pi) * L * w
        pts.append((x + math.cos(ang) * u * L + math.sin(ang) * r_, y + math.sin(ang) * u * L - math.cos(ang) * r_))
    d.polygon(pts, fill=col)

def flower(d, x, y, s, petals, cols):
    for k, c in enumerate(cols):
        rr = s * (1 - k / len(cols))
        for p in range(petals):
            a = p / petals * 2 * math.pi
            d.ellipse((x + math.cos(a) * rr * .55 - rr * .38, y + math.sin(a) * rr * .55 - rr * .38, x + math.cos(a) * rr * .55 + rr * .38, y + math.sin(a) * rr * .55 + rr * .38), fill=c)
    d.ellipse((x - s * .2, y - s * .2, x + s * .2, y + s * .2), fill=cols[-1])

def palmette(d, x, y, s, cols, up=True):
    for k, c in enumerate(cols):
        rr = s * (1 - k * .22)
        for a in range(-60, 61, 20):
            ang = math.radians(a - 90 if up else a + 90)
            leaf(d, x, y, ang, rr, c, .28)

def vines(d, r, w, h, x0, y0, col, leafc, flowers, n=34, step=10):
    for _ in range(n):
        x, y = r.uniform(x0, w - x0), r.uniform(y0, h - y0); a = r.uniform(0, 6.28); pts = [(x, y)]
        for k in range(r.randint(18, 40)):
            a += math.sin(k * .35) * .22 + r.uniform(-.1, .1); x += math.cos(a) * step; y += math.sin(a) * step
            if not (x0 < x < w - x0 and y0 < y < h - y0): break
            pts.append((x, y))
            if k % 6 == 3: leaf(d, x, y, a + r.choice([-1.2, 1.2]), r.uniform(18, 30), leafc)
        if len(pts) > 1: d.line(pts, fill=col, width=4, joint='curve')
        if r.random() < .8:
            fl = r.choice(flowers); flower(d, pts[-1][0], pts[-1][1], r.uniform(14, 26), r.choice([5, 6, 8]), fl)

def border(d, r, w, h, bands, motif_band, motif):
    inset = 0
    for col, t in bands:
        d.rectangle((inset, inset, w - inset, h - inset), fill=col); inset += t
    i0, i1 = motif_band
    mid = (i0 + i1) / 2; amp = (i1 - i0) * .28
    for side in range(4):
        pts = []
        for k in range(0, 400):
            u = k / 399
            if side < 2:
                x = i1 + u * (w - 2 * i1); y = (mid if side == 0 else h - mid) + math.sin(u * 80) * amp
            else:
                y = i1 + u * (h - 2 * i1); x = (mid if side == 2 else w - mid) + math.sin(u * 110) * amp
            pts.append((x, y))
        d.line(pts, fill=bands[0][0], width=5)
    for x in range(int(i1), int(w - i1), 38):
        motif(d, x, mid, 0); motif(d, x, h - mid, 1)
    for y in range(int(i1), int(h - i1), 38):
        motif(d, mid, y, 2); motif(d, w - mid, y, 3)
    return inset

def fringe(im, col=(236, 226, 200)):
    w, h = im.size; out = Image.new('RGBA', (w, h + 60), (0, 0, 0, 0)); out.paste(im, (0, 30)); d = ImageDraw.Draw(out)
    for x in range(4, w, 9):
        d.line((x, 0, x + 2, 30), fill=col, width=3); d.line((x, h + 30, x - 2, h + 60), fill=col, width=3)
    return out

def worn(im):
    w, h = im.size
    noise = Image.effect_noise((w, h), 26).convert('L')
    im = Image.composite(im, Image.new('RGB', (w, h), (40, 28, 22)), noise.point(lambda v: 215 + v // 7))
    return im.filter(ImageFilter.GaussianBlur(.8))

def sage(w=1600, h=2200, seed=1):
    r = random.Random(seed); im = Image.new('RGB', (w, h), (122, 150, 110)); d = ImageDraw.Draw(im)
    CREAM, ROSE, RED, NAVY, GOLD = (230, 214, 168), (196, 120, 110), (150, 46, 44), (40, 46, 70), (204, 160, 80)
    def motif(d, x, y, side):
        leaf(d, x - 14, y, 0.8 * (1 if (x + y) % 76 < 38 else -1), 30, (100, 130, 96), .35); flower(d, x + 8, y, 17, 6, [ROSE, RED, GOLD])
    inset = border(d, r, w, h, [((160, 70, 60), 16), (CREAM, 10), ((160, 70, 60), 14), (CREAM, 150), ((160, 70, 60), 12), (CREAM, 8), ((160, 70, 60), 14)], (40, 190), motif)
    d.rectangle((inset, inset, w - inset, h - inset), fill=(122, 150, 110))
    vines(d, r, w, h, inset + 20, inset + 20, (84, 108, 80), (88, 118, 86), [[ROSE, RED, GOLD], [CREAM, ROSE, RED], [GOLD, RED, NAVY], [(150, 110, 170), CREAM, GOLD]], n=260, step=12)
    for _ in range(110): palmette(d, r.uniform(inset + 60, w - inset - 60), r.uniform(inset + 60, h - inset - 60), r.uniform(26, 44), r.choice([[RED, ROSE, GOLD], [NAVY, (110, 120, 160), CREAM], [GOLD, RED, CREAM]]), r.random() < .5)
    return fringe(worn(im))

def treeoflife(w=1500, h=2300, seed=2):
    r = random.Random(seed); RED, NAVY, CREAM, BLUE, GOLD, GREEN, ORANGE = (176, 30, 30), (26, 32, 60), (236, 222, 190), (90, 130, 200), (226, 180, 80), (120, 150, 70), (214, 110, 50)
    im = Image.new('RGB', (w, h), RED); d = ImageDraw.Draw(im)
    def motif(d, x, y, side):
        flower(d, x, y, 19, 5, [r.choice([CREAM, BLUE, ORANGE]), RED, GOLD]); leaf(d, x + 14, y + 8, .6, 26, GREEN, .3)
    inset = border(d, r, w, h, [(RED, 16), (CREAM, 8), (RED, 12), (NAVY, 170), (RED, 10), (CREAM, 8), (RED, 12)], (36, 206), motif)
    d.rectangle((inset, inset, w - inset, h - inset), fill=RED)
    cx = w / 2
    for k in range(3):                                         # stylised trees with blossoms
        ty = inset + 120 + k * (h - 2 * inset - 240) / 2.6
        d.line((cx, ty + 520, cx, ty), fill=(120, 70, 40), width=16)
        for j in range(9):
            a = -math.pi / 2 + (j - 4) * .3; L = 260 - abs(j - 4) * 30
            x2, y2 = cx + math.cos(a) * L, ty + 300 + math.sin(a) * L
            d.line((cx, ty + 300, x2, y2), fill=(120, 70, 40), width=7)
            for b in range(5):
                u = (b + 1) / 6; flower(d, cx + (x2 - cx) * u + r.uniform(-20, 20), ty + 300 + (y2 - ty - 300) * u + r.uniform(-20, 20), r.uniform(12, 20), 5, [r.choice([BLUE, CREAM, ORANGE]), r.choice([NAVY, RED]), GOLD])
    for _ in range(26):                                        # little birds
        x, y = r.uniform(inset + 60, w - inset - 60), r.uniform(inset + 60, h - inset - 60)
        if abs(x - cx) < 200: continue
        c = r.choice([BLUE, CREAM, GOLD, GREEN]); d.ellipse((x - 26, y - 14, x + 26, y + 14), fill=c); d.ellipse((x + 16, y - 22, x + 36, y - 2), fill=c)
        d.polygon([(x - 26, y), (x - 56, y - 14), (x - 50, y + 8)], fill=c); d.polygon([(x + 34, y - 12), (x + 48, y - 8), (x + 34, y - 4)], fill=GOLD)
    vines(d, r, w, h, inset + 20, inset + 20, (110, 60, 40), GREEN, [[BLUE, NAVY, GOLD], [CREAM, RED, GOLD], [ORANGE, RED, CREAM]], n=240, step=11)
    for _ in range(90):
        x, y = r.uniform(inset + 50, w - inset - 50), r.uniform(inset + 50, h - inset - 50)
        flower(d, x, y, r.uniform(16, 28), 5, [r.choice([BLUE, CREAM, ORANGE, GOLD]), r.choice([NAVY, RED]), GOLD])
    return fringe(worn(im))

def navy_medallion(w=1700, h=2300, seed=3):
    r = random.Random(seed); NAVY, RUST, CREAM, GOLD, TEAL, RED = (34, 40, 70), (170, 80, 50), (226, 210, 176), (200, 156, 80), (60, 100, 104), (140, 40, 40)
    im = Image.new('RGB', (w, h), NAVY); d = ImageDraw.Draw(im)
    def motif(d, x, y, side): flower(d, x, y, 18, 8, [GOLD, RUST, CREAM])
    inset = border(d, r, w, h, [(RUST, 14), (CREAM, 8), (RED, 150), (CREAM, 8), (RUST, 14)], (22, 172), motif)
    d.rectangle((inset, inset, w - inset, h - inset), fill=NAVY)
    vines(d, r, w, h, inset + 20, inset + 20, (70, 80, 110), TEAL, [[RUST, CREAM, GOLD], [RED, GOLD, CREAM], [CREAM, TEAL, GOLD]], n=240, step=12)
    for _ in range(80): palmette(d, r.uniform(inset + 60, w - inset - 60), r.uniform(inset + 60, h - inset - 60), r.uniform(24, 40), r.choice([[RUST, GOLD, CREAM], [RED, CREAM, GOLD]]), r.random() < .5)
    cx, cy = w / 2, h / 2
    for rr, c in ((420, CREAM), (380, RED), (320, NAVY), (270, RUST), (200, CREAM), (140, TEAL), (80, GOLD)):
        pts = [(cx + math.sin(a) * rr * .78 * (1 + .05 * math.cos(20 * a)), cy - math.cos(a) * rr * 1.25 * (1 + .05 * math.cos(20 * a))) for a in [i / 180 * math.pi for i in range(360)]]
        d.polygon(pts, fill=c)
    for a in range(0, 360, 45): flower(d, cx + math.cos(math.radians(a)) * 160, cy + math.sin(math.radians(a)) * 240, 18, 6, [GOLD, RED, CREAM])
    return fringe(worn(im))

def runner(w=700, h=3000, seed=4):
    r = random.Random(seed); RUST, CREAM, NAVY, GOLD, RED = (166, 74, 46), (226, 210, 176), (40, 46, 74), (204, 160, 80), (140, 40, 40)
    im = Image.new('RGB', (w, h), RUST); d = ImageDraw.Draw(im)
    def motif(d, x, y, side): d.polygon([(x, y - 14), (x + 14, y), (x, y + 14), (x - 14, y)], fill=CREAM)
    inset = border(d, r, w, h, [(NAVY, 12), (CREAM, 6), (NAVY, 80), (CREAM, 6), (NAVY, 12)], (18, 98), motif)
    d.rectangle((inset, inset, w - inset, h - inset), fill=RUST)
    for k in range(7):
        y = inset + 160 + k * (h - 2 * inset - 320) / 6
        d.polygon([(w / 2, y - 150), (w / 2 + 170, y), (w / 2, y + 150), (w / 2 - 170, y)], fill=NAVY)
        d.polygon([(w / 2, y - 100), (w / 2 + 110, y), (w / 2, y + 100), (w / 2 - 110, y)], fill=CREAM)
        flower(d, w / 2, y, 34, 8, [RED, GOLD, NAVY])
    return fringe(worn(im))

if __name__ == '__main__':
    sage().save('tex/rug_sage.png'); treeoflife().save('tex/rug_tree.png'); navy_medallion().save('tex/rug_navy.png'); runner().save('tex/rug_runner.png')
    tiles = [Image.open(f'tex/rug_{n}.png').convert('RGB') for n in ('sage', 'tree', 'navy', 'runner')]
    s = Image.new('RGB', (1600, 760), (40, 30, 24)); x = 10
    for t in tiles:
        t.thumbnail((440, 740)); s.paste(t, (x, 10)); x += t.width + 20
    s.save('rugs_sheet.jpg')
