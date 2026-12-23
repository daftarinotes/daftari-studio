"""Soaad's sketched corner room, now in real perspective. A simple camera model: the corner of the room is
at the origin, u runs along the back wall (to the right), v along the left wall (toward us), h is height in metres.
Everything on the walls and floor is projected with that one camera, so the window, rug, floor and fireplace
all line up with the floor lines. The fireplace is a set of boxes that stick out of the left wall."""
import json, math, random
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageChops, ImageFilter, ImageEnhance, ImageOps

STUDIO = Path(__file__).resolve().parent.parent
PC = str(STUDIO / 'assets/photocabin') + '/'
FIRE_ART = STUDIO / 'assets/cozy/fireplace.png'


class R:   # small helpers (they were in the first sketch's room.py)
    PC = PC

    @staticmethod
    def blurmask(draw_fn, blur, amt=1.0, scale=4):
        m = Image.new('L', (1920 // scale, 1080 // scale), 0); draw_fn(ImageDraw.Draw(m), scale)
        return m.filter(ImageFilter.GaussianBlur(blur)).resize((1920, 1080), Image.BILINEAR).point(lambda p: int(p * amt))

    @staticmethod
    def night_outside(w, h, seed=3, houses=False, flakes=True):
        """A snowy night through the glass: deep blue sky, snowy hills and pine trees."""
        rnd = random.Random(seed)
        im = Image.new('RGB', (w, h)); d = ImageDraw.Draw(im)
        for y in range(h): t = y / h; d.line((0, y, w, y), fill=(int(18 + 22 * t), int(28 + 30 * t), int(58 + 40 * t)))
        for k, (yy, col) in enumerate(((.62, (0x6F, 0x80, 0xA6)), (.72, (0xC9, 0xD4, 0xE6)), (.84, (0xEE, 0xF2, 0xF8)))):
            pts = [(0, h)] + [(x, h * yy + 18 * math.sin(x / (90 + 40 * k) + k)) for x in range(0, w + 20, 20)] + [(w, h)]
            d.polygon(pts, fill=col)
            if k == 1:   # snowy pine trees
                for tx in (w * .05, w * .3, w * .82, w * .92):
                    ty = h * yy + 10
                    for j in range(3): d.polygon([(tx - 34 + j * 7, ty - j * 26), (tx, ty - 60 - j * 26), (tx + 34 - j * 7, ty - j * 26)], fill=(0x2F, 0x4F, 0x4A))
        for _ in range(140 if flakes else 0):
            x, y, r = rnd.random() * w, rnd.random() * h, rnd.choice((2, 2, 3, 4))
            d.ellipse((x - r, y - r, x + r, y + r), fill=(0xF4, 0xF6, 0xFB))
        return im
W, H = 1920, 1080
F, CX, CY = 1094.0, 960.0, 480.0
CAMH = 1.6
CORNER = np.array([-1.70, -CAMH, 5.32])
U = np.array([0.941, 0, -0.337]); V = np.array([-0.337, 0, -0.941]); UP = np.array([0, 1.0, 0])
INKC = (0x2A, 0x1F, 0x1B)
ANIM = {}      # settings for the moving version (anim.py)
OUTSIDE = {}   # name: a real picture view outside the window (studio/make_outside.py), instead of the drawn night
HERE_OUT = Path(__file__).resolve().parent.parent / 'assets/outside'
EXPORT = {}    # positions the moving version needs

def P(u, v, h):
    p = CORNER + u * U + v * V + h * UP
    return (CX + F * p[0] / p[2], CY - F * p[1] / p[2])

def hexc(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def warp(dst, src, quad):
    """Paste src (RGBA) onto dst so its corners land on quad = (TL, TR, BR, BL), true perspective."""
    s = np.array(src.convert('RGBA')); h, w = s.shape[:2]
    M = cv2.getPerspectiveTransform(np.float32([(0, 0), (w, 0), (w, h), (0, h)]), np.float32(quad))
    o = cv2.warpPerspective(s, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    dst.alpha_composite(Image.fromarray(o, 'RGBA'))
    g = GLOWS.pop(id(src), None)
    if g is not None and g[1] is src:                     # this layer has bulbs: bend their light the same way and keep it
        gl = cv2.warpPerspective(np.array(g[0]), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
        LIGHT.append(gl)


LIGHT = []     # the bulbs' light in screen space, screened onto the finished room in build()

def poly(dst, pts, col):
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.polygon(pts, fill=col + (255,)); d.line(pts + [pts[0]], fill=INKC + (255,), width=3, joint='curve')
    dst.alpha_composite(L)

def window_flat(wall, deco=True):
    """The arched window drawn straight on, with its sill; it gets bent into perspective after."""
    w, h, m = 1300, 1000, 60                       # m = how far the sill sticks out each side
    L = Image.new('RGBA', (w + 2 * m, h + EXTRA), (0, 0, 0, 0))
    x0, x1, top, bot = m, m + w, 0, h
    cx = (x0 + x1) / 2; rx = w / 2; ry = 430; cy = top + ry
    def arch(d, inset, **kw):
        pts = [(x0 + inset, bot - inset)]
        for k in range(0, 181, 2):
            a = math.radians(180 - k); pts.append((cx + (rx - inset) * math.cos(a), cy - (ry - inset) * math.sin(a)))
        pts.append((x1 - inset, bot - inset)); d.polygon(pts, **kw)
    wood = (0x5E, 0x3E, 0x2C, 255)
    d = ImageDraw.Draw(L); arch(d, 0, fill=wood)
    gm = Image.new('L', L.size, 0); arch(ImageDraw.Draw(gm), 46, fill=255)
    sky = Image.new('RGBA', L.size, (0, 0, 0, 0)); sky.paste((Image.new('RGBA', (w, h), (255, 0, 255, 255)) if ANIM.get('sky_key') else (Image.open(HERE_OUT / f"{OUTSIDE['name']}.png").convert('RGBA').resize((w, h)) if OUTSIDE.get('name') else R.night_outside(w, h, seed=5, houses=False, flakes=not ANIM.get('no_flakes')).convert('RGBA'))), (x0, top))
    L = Image.composite(sky, L, gm); d = ImageDraw.Draw(L)
    my = top + 470
    d.rectangle((cx - 18, top + 30, cx + 18, bot - 30), fill=wood, outline=INKC + (255,), width=4)
    d.rectangle((x0 + 30, my - 18, x1 - 30, my + 18), fill=wood, outline=INKC + (255,), width=4)
    arch(d, 0, outline=INKC + (255,), width=8); arch(d, 46, outline=INKC + (255,), width=5)
    from cozy import extras as XT
    XT.window_extras(L, cx, my, x0, x1, top, bot); d = ImageDraw.Draw(L)
    d.rounded_rectangle((0, bot - 10, w + 2 * m, bot + 50), 10, fill=(0x6E, 0x4A, 0x34, 255), outline=INKC + (255,), width=6)
    if deco:
        # (the string lights around the window were taken off on 23 Dec; fairy_lights() is kept in case they come back)
        from cozy import extras as XT
        if 'sillphoto' in XT.ON:                     # the photo version of the sill books
            from cozy.books import sill_photo_books
            sill_photo_books(L, 0, w + 2 * m, bot - 10)
        elif 'sillbooks' in XT.ON:                   # books on the sill instead of the pine garland
            from cozy.books import sill_books
            sill_books(L, 0, w + 2 * m, bot - 10)
        else:
            garland(L, 0, w + 2 * m, bot - 12)
    return L

EXTRA = 300

GLOWS = {}     # id(layer) -> its light glow (RGB on black), added on top of the room with screen, like real light


def glow_dot(L, x, y, r, col=(255, 214, 140)):
    """A real-looking little bulb: a tiny hot core on the layer, and soft light (a halo plus a wide bloom) on a
    glow layer that is added to the room at the end, so it brightens the wood and glass behind it."""
    k = r / 11
    g = GLOWS.get(id(L))
    if g is None: g = GLOWS[id(L)] = (Image.new('RGB', L.size, (0, 0, 0)), L)
    gl = g[0]
    for rad, amt, blur in ((30 * k, .30, 14 * k), (10 * k, .75, 5 * k), (4.5 * k, 1.0, 1.6 * k)):
        pad = int(rad + blur * 3); spot = Image.new('L', (2 * pad, 2 * pad), 0)
        ImageDraw.Draw(spot).ellipse((pad - rad, pad - rad, pad + rad, pad + rad), fill=int(255 * amt))
        spot = spot.filter(ImageFilter.GaussianBlur(blur))
        warm = Image.new('RGB', spot.size, col if rad > 6 * k else (255, 236, 200))
        tint = ImageChops.multiply(warm, Image.merge('RGB', (spot, spot, spot)))
        box = (int(x - pad), int(y - pad))
        gl.paste(ImageChops.add(gl.crop((box[0], box[1], box[0] + 2 * pad, box[1] + 2 * pad)), tint), box)
    d = ImageDraw.Draw(L)                                                     # the glass bulb itself, small and bright
    rr = 3.2 * k
    d.ellipse((x - rr * 1.5, y - rr * 1.5, x + rr * 1.5, y + rr * 1.5), fill=(255, 196, 120, 160))
    d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(255, 250, 232, 255))

def star(d, x, y, r, col):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5; rr = r if k % 2 == 0 else r * .45
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    d.polygon(pts, fill=col)

def fairy_lights(L, arch_pts, left, right):
    """Warm string lights draped in little swoops along the window frame, with star and round bulbs."""
    anchors = left[::-1] + [(arch_pts[0][0], arch_pts[0][1] + 180)] + arch_pts + [(arch_pts[-1][0], arch_pts[-1][1] + 180)] + right
    wire = []; bulbs = []
    for (ax, ay), (bx, by) in zip(anchors, anchors[1:]):
        for i in range(12):
            t = i / 12; sag = math.sin(math.pi * t) * 34
            wire.append((ax + (bx - ax) * t, ay + (by - ay) * t + sag))
        for t, kind in ((.33, 'dot'), (.5, 'star'), (.67, 'dot')):
            bulbs.append((ax + (bx - ax) * t, ay + (by - ay) * t + math.sin(math.pi * t) * 34 + 10, kind))
    wire.append(anchors[-1])
    d = ImageDraw.Draw(L); d.line(wire, fill=(0x3A, 0x30, 0x24, 230), width=3, joint='curve')     # a thin dark wire
    import random as _r
    rnd = _r.Random(5)
    for x, y, kind in bulbs:                                                   # warm bulbs, each a little different
        glow_dot(L, x, y + 4, 11 * rnd.choice((.8, .9, 1, 1, 1.15)), (255, rnd.randint(170, 200), rnd.randint(90, 120)))

def garland(L, xa, xb, y, lit=True):
    """A pine garland lying along the sill, ends hanging down, with pinecones, gold baubles and warm lights."""
    import random
    rnd = random.Random(11); d = ImageDraw.Draw(L)
    path = [(x, y + 6 * math.sin(x / 70)) for x in range(int(xa) + 20, int(xb) - 19, 10)]
    greens = [(0x1F, 0x4A, 0x2E), (0x2C, 0x5E, 0x38), (0x3B, 0x72, 0x43), (0x17, 0x3B, 0x25)]
    for _ in range(3):
        for (px, py) in path:
            for _ in range(5):
                a = rnd.uniform(0, 2 * math.pi); ln = rnd.uniform(30, 64)
                bx, by = px + rnd.uniform(-10, 10), py + rnd.uniform(-18, 10)
                ex, ey = bx + ln * math.cos(a), by + ln * math.sin(a) * .8
                d.line([(bx, by), (ex, ey)], fill=rnd.choice(greens) + (255,), width=5)
                for j in range(1, 7):                   # little needles off each twig
                    tx, ty = bx + (ex - bx) * j / 7, by + (ey - by) * j / 7
                    for sd in (-1, 1):
                        na = a + sd * .9; d.line([(tx, ty), (tx + 15 * math.cos(na), ty + 15 * math.sin(na))], fill=rnd.choice(greens) + (255,), width=3)
    picks = []                                          # no pinecones or baubles
    for i, (px, py) in enumerate(picks):
        k = i % 3
        if k == 0:                                      # pinecone
            cx_, cy_ = px + rnd.uniform(-8, 8), py + rnd.uniform(-4, 8)
            d.ellipse((cx_ - 22, cy_ - 30, cx_ + 22, cy_ + 30), fill=(0x7A, 0x4A, 0x26, 255), outline=(0x3E, 0x24, 0x12, 255), width=3)
            for r in (-16, -4, 8, 20): d.arc((cx_ - 20, cy_ + r - 12, cx_ + 20, cy_ + r + 12), 20, 160, fill=(0x4A, 0x2C, 0x16, 255), width=3)
        elif k == 1:                                    # gold bauble
            bx, by = px + rnd.uniform(-8, 8), py + rnd.uniform(-2, 8)
            d.ellipse((bx - 21, by - 21, bx + 21, by + 21), fill=(0xD9, 0x9A, 0x3A, 255), outline=(0x7A, 0x4E, 0x18, 255), width=3)
            d.ellipse((bx - 11, by - 12, bx - 3, by - 4), fill=(0xFF, 0xE6, 0xAE, 255))
    lights = []; i = rnd.randint(2, 6) if lit else 10 ** 9   # warm lights tucked in, uneven spacing and brightness
    while i < len(path):
        px, py = path[i]; lights.append((px + rnd.uniform(-8, 8), py + rnd.uniform(-14, 6), rnd.choice((.6, .8, 1, 1, 1.3, 1.7))))
        i += rnd.randint(7, 15)
    for (px, py, k) in lights: glow_dot(L, px, py, 10 * k, (255, 180 + int(20 * rnd.random()), 100))

RUSTIC = {}   # on: real wood photo boards on the window wall and a brick fireplace (corner looks with _rustic)


def photo_boards():
    """The window wall from a real wood photo (assets/photocabin/wood_outside.jpg), boards turned to run sideways."""
    ppm = 300; w, h = int(5.6 * ppm), int(4.2 * ppm)
    t = Image.open(STUDIO / 'assets/photocabin/wood_outside.jpg').convert('RGB').rotate(90, expand=True)
    t = t.resize((int(t.width * .62), int(t.height * .62)), Image.LANCZOS)
    L = Image.new('RGB', (w, h))
    for j, y in enumerate(range(0, h, t.height)):
        for x in range(-(j % 2) * t.width // 2, w, t.width):
            L.paste(t if j % 2 == 0 else ImageOps.mirror(t), (x, y))
    return ImageEnhance.Brightness(L).enhance(.9)


def brick_fire_art(out):
    """The fireplace picture with its cream surround and hearth turned into bricks; the shading, outlines,
    arch and fire stay. Saved to out and returned."""
    art = Image.open(FIRE_ART).convert('RGBA')
    # first take the star garland off: redraw the top of the arch and the plain surround behind where it hung
    lay = art.copy(); d = ImageDraw.Draw(lay); y0, y1 = 362, 486; ink = INKC + (255,)
    wood = (162, 88, 41, 255); dk = (46, 37, 34, 255)
    d.rectangle((597, y0, 1321, y1), fill=(255, 235, 176, 255))
    d.ellipse((757, 350, 1141, 590), fill=wood, outline=ink, width=4); d.rectangle((757, 470, 1141, y1), fill=wood)
    d.line([(757, 470), (757, y1)], fill=ink, width=4); d.line([(1141, 470), (1141, y1)], fill=ink, width=4)
    d.ellipse((783, 378, 1113, 578), fill=dk, outline=ink, width=3); d.rectangle((783, 478, 1113, y1), fill=dk)
    d.line([(783, 478), (783, y1)], fill=ink, width=3); d.line([(1113, 478), (1113, y1)], fill=ink, width=3)
    art.paste(lay.crop((0, y0, art.width, y1)), (0, y0))
    a = np.asarray(art).astype(np.float32)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    cream = (al > 200) & (r > 190) & (g > 170) & (b > 110) & (r - b < 110) & (r - b > 20)
    yy, xx = np.mgrid[0:art.height, 0:art.width]
    cream &= (yy > 360) & (xx > 540) & (xx < 1345)                     # the surround and the hearth, not the mantle things
    br = brick_wall(); br = br.resize((int(br.width * 1.3), int(br.height * 1.3)), Image.LANCZOS)
    tile = Image.new('RGB', art.size)
    for x in range(0, art.width, br.width):
        for y in range(0, art.height, br.height): tile.paste(br, (x, y))
    t = np.asarray(tile).astype(np.float32)
    lum = (r * .3 + g * .59 + b * .11); shade = np.clip(lum / np.percentile(lum[cream], 80), .55, 1.1)[..., None]
    m = cv2.GaussianBlur(cream.astype(np.float32), (3, 3), 0)[..., None]
    a[..., :3] = a[..., :3] * (1 - m) + (t * shade) * m
    out_im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA'); out_im.save(out); return out_im


def cabin_wall():
    """Horizontal wooden boards, like a cabin wall, drawn straight on (5.6 m x 4.2 m)."""
    if RUSTIC.get('on'): return photo_boards()
    import random
    rnd = random.Random(7); ppm = 300; w, h = int(5.6 * ppm), int(4.2 * ppm)
    L = Image.new('RGB', (w, h), (0x24, 0x15, 0x0D)); d = ImageDraw.Draw(L)
    bh = int(.33 * ppm); y = 0
    tones = [(0x6E, 0x42, 0x28), (0x63, 0x3B, 0x24), (0x76, 0x48, 0x2C), (0x5A, 0x35, 0x20)]
    while y < h:
        x = -rnd.randint(0, 600)
        while x < w:
            ln = rnd.randint(900, 1700); c = rnd.choice(tones)
            d.rectangle((x + 3, y + 4, x + ln - 3, y + bh - 4), fill=c)
            for _ in range(14):                        # wood grain
                gy = y + rnd.randint(10, bh - 10); cc = tuple(max(0, v - rnd.randint(12, 26)) for v in c)
                pts = [(xx, gy + 3 * math.sin(xx / rnd.randint(40, 90))) for xx in range(x + 8, x + ln - 8, 12)]
                if len(pts) > 1: d.line(pts, fill=cc, width=2)
            if rnd.random() < .35:                     # a knot
                kx, ky = x + rnd.randint(60, ln - 60), y + bh // 2 + rnd.randint(-10, 10)
                d.ellipse((kx - 20, ky - 11, kx + 20, ky + 11), fill=tuple(v - 35 for v in c))
            d.line([(x + 3, y + 6), (x + ln - 3, y + 6)], fill=tuple(min(255, v + 18) for v in c), width=4)   # lit top edge
            x += ln
        y += bh
    return L

def rug_plaid():
    """A warm tartan rug (red, deep green, cream and gold) with a cream fringe, drawn straight on."""
    w, h, fr = 1250, 900, 26
    import numpy as np
    sett = [((0x8E, 0x2B, 0x33), 70), ((0x23, 0x3F, 0x35), 46), ((0x8E, 0x2B, 0x33), 18), ((0xE9, 0xD9, 0xB8), 6),
            ((0x8E, 0x2B, 0x33), 18), ((0x23, 0x3F, 0x35), 46), ((0x8E, 0x2B, 0x33), 40), ((0xD9, 0xA4, 0x41), 5)]
    def stripes(n):
        out = np.zeros((n, 3), float); i = 0
        while i < n:
            for c, wd in sett:
                out[i:i + wd] = c; i += wd
                if i >= n: break
        return out[:n]
    a = stripes(w)[None, :, :]; b = stripes(h - 2 * fr)[:, None, :]
    yy, xx = np.mgrid[0:h - 2 * fr, 0:w]
    twill = ((xx + yy) // 3) % 2                        # woven look: threads alternate
    cols = np.where(twill[..., None] == 1, a, b) * .55 + (a + b) / 2 * .45
    body = Image.fromarray(cols.clip(0, 255).astype('uint8'), 'RGB').convert('RGBA')
    L = Image.new('RGBA', (w, h), (0, 0, 0, 0)); L.paste(body, (0, fr)); d = ImageDraw.Draw(L)
    for x in range(4, w, 10):
        d.line([(x, 0), (x, fr)], fill=(0xEC, 0xDF, 0xC6, 255), width=3); d.line([(x, h - fr), (x, h)], fill=(0xEC, 0xDF, 0xC6, 255), width=3)
    d.rectangle((0, fr, w - 1, h - fr), outline=(0x5A, 0x1A, 0x22, 255), width=6)
    return L

def rug_flat():
    """A top-down rug (plum and rose with a cream border and a diamond in the middle)."""
    w, h = 1250, 900
    L = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    fr = 24
    for x in range(0, w, 9): d.line([(x, 0), (x, fr)], fill=(0xE9, 0xDA, 0xC0, 255), width=3); d.line([(x, h - fr), (x, h)], fill=(0xE9, 0xDA, 0xC0, 255), width=3)
    d.rectangle((0, fr, w, h - fr), fill=(0x6A, 0x22, 0x3A, 255))
    d.rectangle((26, fr + 26, w - 26, h - fr - 26), outline=(0xE9, 0xD3, 0xB0, 255), width=22)
    d.rectangle((70, fr + 70, w - 70, h - fr - 70), outline=(0xB8, 0x4D, 0x5E, 255), width=14)
    for k in range(0, w - 160, 46):                     # little diamonds in the border
        x = 100 + k
        for y in (fr + 37, h - fr - 37): d.polygon([(x, y - 8), (x + 8, y), (x, y + 8), (x - 8, y)], fill=(0xB8, 0x4D, 0x5E, 255))
    cx, cy = w / 2, h / 2
    for r, col in ((300, (0xB8, 0x4D, 0x5E)), (230, (0xE9, 0xD3, 0xB0)), (170, (0x3E, 0x5A, 0x5B)), (90, (0xF0, 0xB9, 0x5E))):
        d.polygon([(cx, cy - r * .8), (cx + r, cy), (cx, cy + r * .8), (cx - r, cy)], fill=col + (255,))
    for sx in (-1, 1):
        for sy in (-1, 1):
            d.polygon([(cx + sx * 470, cy + sy * 250), (cx + sx * 420, cy + sy * 200), (cx + sx * 470, cy + sy * 150), (cx + sx * 520, cy + sy * 200)], fill=(0xE9, 0xD3, 0xB0, 255))
    return L

def _brick_face(w_m, h_m, light):
    """A piece of brick wall w_m x h_m metres, a little darker or lighter (for the sides of the brick fireplace)."""
    b = brick_wall(); ppm = 300
    piece = b.crop((0, 0, max(8, int(w_m * ppm)), max(8, int(h_m * ppm))))
    return ImageEnhance.Brightness(piece).enhance(light).convert('RGBA')


def box_faces(art, crop, v0, v1, h0, h1, dep, side_col, top_col, show_top):
    """A box sticking out of the left wall: front shows the art crop, plus the near side and the top."""
    out = []
    side = [P(0, v1, h0), P(dep, v1, h0), P(dep, v1, h1), P(0, v1, h1)]
    if RUSTIC.get('on'):                                  # brick sides and top for the brick fireplace
        out.append(('warp', _brick_face(dep, h1 - h0, .72), [P(0, v1, h1), P(dep, v1, h1), P(dep, v1, h0), P(0, v1, h0)]))
        if show_top:
            out.append(('warp', _brick_face(dep, v1 - v0, .9), [P(0, v1, h1), P(dep, v1, h1), P(dep, v0, h1), P(0, v0, h1)]))
    else:
        out.append(('poly', side, side_col))
    if show_top and not RUSTIC.get('on'):
        out.append(('poly', [P(0, v1, h1), P(dep, v1, h1), P(dep, v0, h1), P(0, v0, h1)], top_col))
    front = [P(dep, v1, h1), P(dep, v0, h1), P(dep, v0, h0), P(dep, v1, h0)]   # art left = near side (bigger v)
    EXPORT.setdefault('fronts', []).append((crop, front))
    out.append(('warp', art.crop(crop), front))
    return out

def brick_wall():
    """Red-brown bricks with pale mortar, drawn straight on (2.8 m x 4.2 m), each brick a little different."""
    rnd = random.Random(9); ppm = 300; w, h = int(2.8 * ppm), int(4.2 * ppm)
    L = Image.new('RGB', (w, h), (0xC4, 0xB0, 0x98)); d = ImageDraw.Draw(L)
    bw, bh, gap = int(.22 * ppm), int(.075 * ppm), 5
    tones = [(0x9A, 0x4A, 0x38), (0x8A, 0x40, 0x30), (0xA8, 0x56, 0x40), (0x7E, 0x3A, 0x2C), (0x94, 0x50, 0x3A)]
    for r_ in range(h // bh + 1):
        off = -(bw // 2) * (r_ % 2)
        for c_ in range(w // bw + 2):
            x0, y0 = off + c_ * bw + gap // 2, r_ * bh + gap // 2
            col = rnd.choice(tones); col = tuple(max(0, min(255, v + rnd.randint(-8, 8))) for v in col)
            d.rectangle((x0, y0, x0 + bw - gap, y0 + bh - gap), fill=col)
            d.line([(x0, y0 + 1), (x0 + bw - gap, y0 + 1)], fill=tuple(min(255, v + 18) for v in col), width=2)
    return L


def left_wall(name):
    """The wall behind the fireplace: a plaid or photo look (tiled like wallpaper), a colour from
    palettes.json (painted), or brick."""
    ppm = 300; w, h = int(2.8 * ppm), int(4.2 * ppm)
    if name == 'brick':
        return ImageEnhance.Brightness(brick_wall()).enhance(.9)
    pals = json.loads((STUDIO / 'simple/palettes.json').read_text())
    if name in pals:
        c = pals[name]['bg'].lstrip('#'); rgb = tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
        im = Image.new('RGB', (w, h), rgb)
        n = Image.effect_noise((w // 2, h // 2), 18).resize((w, h))
        return Image.blend(Image.blend(im, Image.merge('RGB', (n, n, n)), .04), Image.new('RGB', (w, h), (30, 18, 14)), .1)
    d = STUDIO / 'looks' / name
    bgs = sorted(d.glob('background.*')) if d.is_dir() else []
    if not bgs:
        raise SystemExit(f'unknown wall {name}: brick, a colour from palettes.json or a look folder')
    t0 = Image.open(bgs[0]).convert('RGB')
    t0 = t0.resize((max(1, t0.width * 2 // 3), max(1, t0.height * 2 // 3)), Image.LANCZOS)
    pp = Image.new('RGB', (w, h))
    for i in range(0, w, t0.width):
        for j in range(0, h, t0.height): pp.paste(t0, (i, j))
    lj = json.loads((d / 'look.json').read_text()) if (d / 'look.json').exists() else {}
    dim = (.46 if RUSTIC.get('on') else .3) if lj.get('tile') else (.3 if RUSTIC.get('on') else .14)   # evening shade, more in the rustic room
    return Image.blend(pp, Image.new('RGB', pp.size, (30, 18, 14)), dim)


def build(wall_name, fire_png=FIRE_ART, glow='#F59A2E', stone='#D9C4A0', sky_key=False, no_flakes=True, table=True):
    """The room without the cat, the hedgehog, the timer or the vignette (the moving version adds those).
    Returns an RGB picture; EXPORT gets the positions the moving version needs."""
    ANIM.clear(); EXPORT.clear(); ANIM.update(sky_key=sky_key, no_flakes=no_flakes); LIGHT.clear(); GLOWS.clear()
    wall = '#EADBC5'
    im = Image.new('RGBA', (W, H), hexc(wall) + (255,))
    cx_ = P(0, 0, 0)[0]
    # the wall behind the fireplace, in perspective (the wallpaper angles with the wall)
    warp(im, left_wall(wall_name), [P(0, 2.8, 4.2), P(0, 0, 4.2), P(0, 0, 0), P(0, 2.8, 0)])
    # the window wall: horizontal cabin boards
    warp(im, cabin_wall(), [P(0, 0, 4.2), P(5.6, 0, 4.2), P(5.6, 0, 0), P(0, 0, 0)])
    # floor: planks along the back wall, tiled so they stay crisp
    t = Image.open(R.PC + 'floor.jpg').convert('RGB').rotate(90, expand=True)
    t = t.resize((t.width * 2 // 3, t.height * 2 // 3), Image.LANCZOS)
    U_, V_ = 5.6, 2.8; ppm = 520
    fl = Image.new('RGB', (int(U_ * ppm), int(V_ * ppm)))
    for i in range(0, fl.width, t.width):
        for j in range(0, fl.height, t.height): fl.paste(t, (i, j))
    fl = Image.blend(fl, Image.new('RGB', fl.size, (40, 24, 16)), .25)
    warp(im, fl, [P(0, 0, 0), P(U_, 0, 0), P(U_, V_, 0), P(0, V_, 0)])
    d = ImageDraw.Draw(im)
    d.line([(cx_, 0), P(0, 0, 0)], fill=(0, 0, 0, 70), width=4)
    d.line([P(0, 0, 0), P(5.3, 0, 0)], fill=(30, 18, 12, 220), width=5); d.line([P(0, 0, 0), P(0, 2.6, 0)], fill=(30, 18, 12, 220), width=5)
    # skirting boards so the walls sit on the floor
    for a, b in ((P(0, 0, 0), P(5.3, 0, 0)), (P(0, 0, 0), P(0, 2.6, 0))): pass
    # a wooden skirting board along the bottom of the window wall
    bh_, bd_ = .22, .04
    face = [P(0, bd_, bh_), P(5.6, bd_, bh_), P(5.6, bd_, 0), P(0, bd_, 0)]
    topf = [P(0, 0, bh_), P(5.6, 0, bh_), P(5.6, bd_, bh_), P(0, bd_, bh_)]
    poly(im, face, (0x8A, 0x57, 0x33)); poly(im, topf, (0xB0, 0x78, 0x4C))
    d = ImageDraw.Draw(im); d.line([P(0, bd_, bh_ * .55), P(5.6, bd_, bh_ * .55)], fill=(0x5E, 0x38, 0x20, 255), width=3)
    # the window on the back wall, in perspective (its bottom runs parallel to the floor line)
    wf = window_flat(wall); u0, u1, hb, ht = 1.0, 4.95, .62, 3.3
    m = 60 / 1300 * (u1 - u0); sill = EXTRA / 1000 * (ht - hb)
    warp(im, wf, [P(u0 - m, 0, ht), P(u1 + m, 0, ht), P(u1 + m, 0, hb - sill), P(u0 - m, 0, hb - sill)])
    # firelight on the left wall and floor
    fx, fy = P(.3, 1.4, .55)
    g = R.blurmask(lambda dd, s: dd.ellipse(((fx - 650) / s, (fy - 520) / s, (fx + 650) / s, (fy + 420) / s), fill=255), 40, .42)
    im = Image.composite(ImageChops.screen(im.convert('RGB'), Image.new('RGB', (W, H), hexc(glow))).convert('RGBA'), im, g)
    # the fireplace: boxes that stick out of the wall
    art = Image.open(fire_png).convert('RGBA')
    s = 2.15 / (1363 - 542)                         # metres per art pixel
    vmid = 1.4
    def vv(x): return vmid + (952 - x) * s          # art x -> v on the wall (art left = nearer to us)
    def hh(y): return (877 - y) * s
    if RUSTIC.get('on'): stone = '#8E4634'          # brick sides for the brick fireplace
    sc = hexc(stone); dark = tuple(int(c * .72) for c in sc)
    wood = (0x86, 0x4D, 0x27); wood_s = tuple(int(c * .7) for c in wood); wood_t = tuple(min(255, int(c * 1.2)) for c in wood)
    faces = []
    STEP = .1
    faces += box_faces(art, (552, 800, 1334, 877), vv(1334), vv(552), 0, STEP, .48, tuple(int(c * .55) for c in sc), sc, True)
    faces += box_faces(art, (597, 370, 1321, 800), vv(1321), vv(597), STEP, hh(370), .32, dark, sc, False)
    # the mantle shelf: a clean wooden box (front grain from the art, plain top and end)
    mv0, mv1, mh0, mh1, md = vv(1350), vv(560), hh(366), hh(296), .44
    side = [P(0, mv1, mh0), P(md, mv1, mh0), P(md, mv1, mh1), P(0, mv1, mh1)]
    top = [P(0, mv1, mh1), P(md, mv1, mh1), P(md, mv0, mh1), P(0, mv0, mh1)]
    front = [P(md, mv1, mh1), P(md, mv0, mh1), P(md, mv0, mh0), P(md, mv1, mh0)]
    faces += [('poly', side, wood_s), ('poly', top, wood_t), ('warp', art.crop((700, 300, 1200, 362)).resize((1000, 120)), front),
              ('line', front, None)]
    for kind, a, b in faces:
        if kind == 'poly': poly(im, a, b)
        elif kind == 'line': ImageDraw.Draw(im).line(a + [a[0]], fill=INKC + (255,), width=3)
        else: warp(im, a, b)
    # the decorations stand on the mantle shelf
    # three pillar candles on the shelf (drawn, warm glow)
    cpm = 600; cw_, ch_ = int(.6 * cpm), int(.5 * cpm); cl = Image.new('RGBA', (cw_, ch_), (0, 0, 0, 0))
    for (cx0, hgt, wid, col) in ((75, .26, .13, (0xF4, 0xEA, 0xD6)), (185, .34, .14, (0xC8, 0x3A, 0x2E)), (290, .2, .12, (0xF4, 0xEA, 0xD6))):
        hpx, wpx = int(hgt * cpm), int(wid * cpm); top = ch_ - hpx
        glow_dot(cl, cx0, top - 22, 16, (255, 196, 110))
        dc = ImageDraw.Draw(cl)
        dc.rounded_rectangle((cx0 - wpx // 2, top, cx0 + wpx // 2, ch_ + 10), 8, fill=col + (255,), outline=INKC + (255,), width=4)
        dc.rectangle((cx0 + wpx // 6, top + 6, cx0 + wpx // 2 - 5, ch_), fill=tuple(int(v * .86) for v in col) + (255,))
        dc.ellipse((cx0 - wpx // 2 + 3, top - 7, cx0 + wpx // 2 - 3, top + 9), fill=tuple(min(255, v + 12) for v in col) + (255,), outline=INKC + (255,), width=3)
        dc.line([(cx0, top), (cx0, top - 10)], fill=INKC + (255,), width=3)
        dc.polygon([(cx0, top - 48), (cx0 + 11, top - 20), (cx0, top - 8), (cx0 - 11, top - 20)], fill=(0xFF, 0xB3, 0x40, 255))
        dc.polygon([(cx0, top - 36), (cx0 + 5, top - 20), (cx0, top - 12), (cx0 - 5, top - 20)], fill=(0xFF, 0xF1, 0xB8, 255))
    cv0 = vv(1150)
    warp(im, cl, [P(.22, cv0 + .6, mh1 + .5), P(.22, cv0, mh1 + .5), P(.22, cv0, mh1), P(.22, cv0 + .6, mh1)])
    # a pine garland along the front edge of the mantle shelf
    PPM_G = 620; gl_w = int((mv1 - mv0 + .2) * PPM_G); gs = Image.new('RGBA', (gl_w, 300), (0, 0, 0, 0))
    garland(gs, 40, gl_w - 40, 150, lit=not RUSTIC.get('on'))     # the rustic room keeps the mantle garland plain
    top_h, bot_h = mh1 - .015 + 150 / PPM_G, mh1 - .015 - 150 / PPM_G
    warp(im, gs, [P(md + .01, mv1 + .1, top_h), P(md + .01, mv0 - .1, top_h), P(md + .01, mv0 - .1, bot_h), P(md + .01, mv1 + .1, bot_h)])
    if LIGHT:                                             # the string lights shine on the walls, glass and mantle (screen = light adds up
        acc = np.clip(sum(x.astype(np.float32) for x in LIGHT), 0, 255).astype(np.uint8)          # softly); things in front come after
        im = ImageChops.screen(im.convert('RGB'), Image.fromarray(acc)).convert('RGBA')
    from cozy import extras as XT
    XT.room_extras(im, P, warp)
    # an original hanging plant near the corner, hung from the ceiling
    from cozy import plant as PL
    pl = PL.plant(); sc_ = .74; pl = pl.resize((int(pl.width * sc_), int(pl.height * sc_)), Image.LANCZOS)
    shp = Image.new('RGBA', pl.size, (20, 10, 5, 0)); shp.putalpha(pl.getchannel('A').point(lambda q: q * 60 // 255).filter(ImageFilter.GaussianBlur(10)))
    im.alpha_composite(shp, (int(715 - pl.width / 2 + 22), 14)); im.alpha_composite(pl, (int(715 - pl.width / 2), 0))
    # rug on the floor, its edges follow the floor lines
    rug = rug_plaid()
    if RUSTIC.get('on'):                                  # a softer, slightly faded tartan to sit with the real wood
        a_ = rug.getchannel('A'); rug = ImageEnhance.Color(rug.convert('RGB')).enhance(.62)
        rug = Image.blend(rug, Image.new('RGB', rug.size, (0x8A, 0x70, 0x5A)), .18)
        n = Image.effect_noise(rug.size, 22).convert('RGB'); rug = Image.blend(rug, ImageChops.multiply(rug, n), .12)
        rug = ImageEnhance.Contrast(rug).enhance(.9).convert('RGBA'); rug.putalpha(a_)
    warp(im, rug, [P(.62, .3, 0), P(4.5, .3, 0), P(4.5, 2.65, 0), P(.62, 2.65, 0)])
    # where the cat sleeps on the rug by the fire (the moving version draws her)
    cxp, cyp = P(1.45, 1.5, 0); cw = 340
    EXPORT['cat'] = (cxp, cyp, cw)
    sh = R.blurmask(lambda dd, s_: dd.ellipse(((cxp - cw * .45) / s_, (cyp - 25) / s_, (cxp + cw * .45) / s_, (cyp + 18) / s_), fill=255), 3, .45)
    im.alpha_composite(Image.merge('RGBA', (*[Image.new('L', (W, H), 12)] * 3, sh)))
    # a little side table next to the chair, with books and a glass of tea
    if table:
        from cozy import sidetable as ST, extras as XT
        tb = ST.table(books=False, tea='notea' not in XT.ON, old_books='books' in XT.ON, lamp_side=any(k.startswith('lamp') for k in XT.ON)); ts = 1.0; tb = tb.resize((int(tb.width * ts), int(tb.height * ts)), Image.LANCZOS)
        tx, tyb = 1690, 1030
        sh = R.blurmask(lambda dd, s_: dd.ellipse(((tx - 135) / s_, (tyb - 26) / s_, (tx + 135) / s_, (tyb + 14) / s_), fill=255), 4, .5)
        im.alpha_composite(Image.merge('RGBA', (*[Image.new('L', (W, H), 12)] * 3, sh))); im.alpha_composite(tb, (int(tx - tb.width / 2), int(tyb - tb.height + 8)))
        XT.table_lamp(im, tx + 92, 728)
    # where the hedgehog sits in her armchair (the moving version draws her), and her shadow
    hx, hy, hw = 1100, 1010 - 600, 481
    EXPORT['hog'] = (hx, hy, 600)
    sh = R.blurmask(lambda dd, s_: dd.ellipse(((hx + 30) / s_, 975 / s_, (hx + hw - 30) / s_, 1025 / s_), fill=255), 4, .55)
    im.alpha_composite(Image.merge('RGBA', (*[Image.new('L', (W, H), 12)] * 3, sh)))
    return im.convert('RGB')
