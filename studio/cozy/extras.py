"""Small optional things for the Cozy corner, each drawn originally in code and placed in the room's perspective.

    wreath    a pine wreath with a red bow, hung where the window bars cross
    frame     a framed winter picture above the mantle (the painted snowy forest from assets/outside)
    logs      a woven basket of firewood on the floor by the fireplace
    curtains  linen curtains at both sides of the window, tied back
    lamp      a small table lamp with a warm shade on the side table

scene.py calls window_extras() while drawing the flat window, and room_extras() before the rug and furniture.
Corner looks pick them with _x<name> (more than one is fine, e.g. _xwreath_xlogs)."""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ON = set()
HERE = Path(__file__).resolve().parent.parent
INK = (0x2A, 0x1F, 0x1B, 255)


def _wreath(sz=300):
    rnd = random.Random(4); im = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = sz / 2; R = sz * .36
    greens = [(0x1F, 0x4A, 0x2E), (0x2C, 0x5E, 0x38), (0x3B, 0x72, 0x43), (0x17, 0x3B, 0x25)]
    for _ in range(520):                                   # short needles around a ring
        a = rnd.uniform(0, 2 * math.pi); r = R + rnd.uniform(-sz * .08, sz * .08)
        x, y = c + r * math.cos(a), c + r * math.sin(a); na = a + math.pi / 2 + rnd.uniform(-.9, .9); ln = rnd.uniform(10, 20)
        d.line([(x, y), (x + ln * math.cos(na), y + ln * math.sin(na))], fill=rnd.choice(greens) + (255,), width=4)
    for k in range(9):                                     # a few red berries
        a = k * 2 * math.pi / 9 + .3; x, y = c + R * math.cos(a), c + R * math.sin(a)
        d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=(0xB8, 0x2E, 0x2E, 255))
    bx, by = c, c + R + 4                                  # the bow at the bottom
    for s in (-1, 1):
        d.polygon([(bx, by), (bx + s * 46, by - 26), (bx + s * 50, by + 18)], fill=(0xA8, 0x24, 0x2C, 255), outline=INK, width=2)
        d.polygon([(bx, by + 4), (bx + s * 22, by + 62), (bx + s * 6, by + 58)], fill=(0x96, 0x1E, 0x26, 255), outline=INK, width=2)
    d.ellipse((bx - 11, by - 11, bx + 11, by + 11), fill=(0xC0, 0x30, 0x36, 255), outline=INK, width=2)
    return im


def window_extras(L, cx, my, x0, x1, top, bot):
    """Things drawn on the flat window (they bend with it)."""
    d = ImageDraw.Draw(L)
    if 'curtains' in ON:
        rod = top + 200
        for side in (-1, 1):
            ex = x0 - 20 if side < 0 else x1 + 20             # outer edge
            w = 210; ty = top + .66 * (bot - top)             # how wide it hangs, and where it is tied
            inner = []
            for k in range(0, 41):                            # the inner edge: full at the top and bottom, pulled in at the tie
                t = k / 40; y = rod + t * (bot - rod)
                f = 1 - .62 * math.exp(-((y - ty) / ((bot - top) * .22)) ** 2)
                inner.append((ex - side * w * f, y))
            poly = [(ex, rod)] + inner + [(ex, bot)]
            d.polygon(poly, fill=(0xDD, 0xD0, 0xBC, 255), outline=INK)
            for f in (.25, .5, .75):                          # soft folds that follow the gather
                fl = [(ex - side * (ex - side * 0 - x) * 0 + (x - ex) * f + ex, y) for (x, y) in inner[::4]]
                d.line(fl, fill=(0xC2, 0xB4, 0x9E, 255), width=6, joint='curve')
            tx = ex - side * w * .38 * 1.0
            d.rounded_rectangle((min(ex, tx) - 6, ty - 13, max(ex, tx) + 6, ty + 13), 9, fill=(0xA8, 0x3A, 0x34, 255), outline=INK, width=3)
        d.rounded_rectangle((x0 - 40, rod - 14, x1 + 40, rod + 4), 8, fill=(0x4A, 0x30, 0x22, 255), outline=INK, width=3)   # the rod, across the arch
        for ex in (x0 - 40, x1 + 40): d.ellipse((ex - 14, rod - 19, ex + 14, rod + 9), fill=(0x6A, 0x46, 0x2C, 255), outline=INK, width=3)
    if 'wreath' in ON:
        wr = _wreath(300)
        d.line([(cx, top + 30), (cx, my - 270)], fill=(0xA8, 0x24, 0x2C, 255), width=6)
        L.alpha_composite(wr, (int(cx - 150), int(my - 300)))


def _frame():
    pic = Image.open(HERE / 'assets/outside/snowy-forest.png').convert('RGBA').resize((520, 400))
    w, h, m = 520 + 2 * 46, 400 + 2 * 46, 46
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w - 1, h - 1), fill=(0x7A, 0x4E, 0x2C, 255), outline=INK, width=6)
    d.rectangle((14, 14, w - 15, h - 15), outline=(0xB0, 0x7C, 0x48, 255), width=6)
    d.rectangle((m - 14, m - 14, w - m + 13, h - m + 13), fill=(0xF4, 0xEC, 0xDC, 255))       # a cream mat
    im.alpha_composite(pic, (m, m)); d.rectangle((m, m, w - m - 1, h - m - 1), outline=(0x3A, 0x2A, 0x1E, 255), width=3)
    return im


def _basket():
    rnd = random.Random(8); w, h = 420, 360; im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(7):                                     # logs, ends towards us
        x = 70 + k * 44 + rnd.uniform(-6, 6); y = 120 + (k % 2) * 30 + rnd.uniform(-8, 8); r = rnd.uniform(34, 42)
        d.rounded_rectangle((x - r, y - 90, x + r, y + 40), 18, fill=(0x6A, 0x44, 0x2A, 255), outline=INK, width=3)
        d.ellipse((x - r, y - 108, x + r, y - 70), fill=(0xD8, 0xB0, 0x7A, 255), outline=INK, width=3)
        d.ellipse((x - r * .45, y - 98, x + r * .45, y - 80), outline=(0xA8, 0x7A, 0x48, 255), width=3)
    d.rounded_rectangle((30, 160, w - 30, h - 10), 30, fill=(0xB8, 0x8A, 0x50, 255), outline=INK, width=5)
    for y in range(180, h - 20, 26):                       # the weave
        for x in range(46, w - 46, 40):
            d.arc((x + (y // 26 % 2) * 20, y - 8, x + 36 + (y // 26 % 2) * 20, y + 14), 200, 340, fill=(0x8E, 0x62, 0x34, 255), width=5)
    d.rounded_rectangle((20, 150, w - 20, 182), 14, fill=(0xC8, 0x98, 0x5C, 255), outline=INK, width=4)
    return im


def room_extras(im, P, warp, s=None):
    """Things in the room itself, placed with the camera P and bent into place with warp."""
    if 'frame' in ON:                                      # on the left wall, above the candles' far side
        fr = _frame(); v0, v1, h0, h1 = .42, 1.02, 1.98, 2.46     # near the corner, clear of the timer
        warp(im, fr, [P(0.01, v1, h1), P(0.01, v0, h1), P(0.01, v0, h0), P(0.01, v1, h0)])
    if 'logs' in ON:                                       # standing on the floor in the corner, facing us at an angle
        b = _basket(); u, v, wd, ht = .6, .6, .78, .68
        sh = Image.new('L', im.size, 0); x0, y0 = P(u - .05, v + .1, 0); x1, y1 = P(u + wd + .05, v + .1, 0)
        ImageDraw.Draw(sh).ellipse((x0, y0 - 14, x1, y1 + 14), fill=90)
        im.alpha_composite(Image.merge('RGBA', (*[Image.new('L', im.size, 10)] * 3, sh.filter(ImageFilter.GaussianBlur(10)))))
        warp(im, b, [P(u, v + .1, ht), P(u + wd, v + .1, ht), P(u + wd, v + .1, 0), P(u, v + .1, 0)])


def table_lamp(d_im, x, y):
    """A little lamp standing on the side table (x = its centre, y = the table top, in screen pixels), with a soft warm glow."""
    W_, H_ = 760, 640; im = Image.new('RGBA', (W_, H_), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx = W_ / 2; base = H_ - 160
    gl = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(gl).ellipse((cx - 210, base - 380, cx + 210, base + 40), fill=(255, 186, 104, 120))
    im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(70)))
    d.rounded_rectangle((cx - 40, base - 14, cx + 40, base), 6, fill=(0x6E, 0x4A, 0x34, 255), outline=INK, width=3)
    d.rectangle((cx - 6, base - 120, cx + 6, base - 12), fill=(0x8A, 0x60, 0x40, 255), outline=INK, width=2)
    d.polygon([(cx - 46, base - 118), (cx + 46, base - 118), (cx + 30, base - 200), (cx - 30, base - 200)], fill=(0xF6, 0xDC, 0xA8, 255), outline=INK)
    d.polygon([(cx - 40, base - 122), (cx + 40, base - 122), (cx + 26, base - 194), (cx - 26, base - 194)], fill=(0xFF, 0xE8, 0xBC, 255))
    d_im.alpha_composite(im, (int(x - cx), int(y - base)))
