"""An original little side table: round wooden top on a turned pedestal with three curved feet, two books,
and a tulip tea glass of amber tea on a saucer, with a wisp of steam. Drawn at 2x, outlined like the room."""
import math
from PIL import Image, ImageDraw, ImageFilter

INK = (0x2A, 0x1F, 0x1B, 255)

def table(S=2, books=True, tea=True, old_books=False, lamp_side=False):
    """old_books: a stack of old leather books (drawn, after a photo Soaad liked) on the left of the top.
    lamp_side: leave the right side free for the lamp, so the tea moves to the middle."""
    W, H = 360 * S, 560 * S
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    cx = W // 2; ty = 250 * S; rx, ry = 150 * S, 38 * S; th = 18 * S
    wood, wood_d, wood_l = (0xA8, 0x6B, 0x3E, 255), (0x7A, 0x4A, 0x28, 255), (0xC2, 0x84, 0x52, 255)
    # pedestal: a turned column, bulge in the middle
    prof = [(0, 14), (.08, 20), (.15, 14), (.35, 26), (.55, 30), (.72, 18), (.8, 24), (.86, 14), (1, 18)]
    top_y, bot_y = ty + th, H - 70 * S
    left, right = [], []
    def pw(t):
        for (t0, w0), (t1, w1) in zip(prof, prof[1:]):
            if t <= t1: u = (t - t0) / (t1 - t0); u = (1 - math.cos(math.pi * u)) / 2; return w0 + (w1 - w0) * u
        return prof[-1][1]
    for i in range(61):
        t = i / 60; y = top_y + (bot_y - top_y) * t; w = pw(t); left.append((cx - w * S, y)); right.append((cx + w * S, y))
    d.polygon(left + right[::-1], fill=wood, outline=INK, width=3 * S)
    d.polygon([(cx + 6 * S, top_y)] + [(x - 4 * S, y) for x, y in right] + [(cx + 6 * S, bot_y)], fill=wood_d)
    d.line(left, fill=INK, width=3 * S); d.line(right, fill=INK, width=3 * S)
    # three curved feet
    fy = bot_y
    for sgn, ln in ((-1, 120), (1, 120), (0, 0)):
        if sgn == 0:
            d.polygon([(cx - 16 * S, fy - 6 * S), (cx + 16 * S, fy - 6 * S), (cx + 12 * S, H - 16 * S), (cx - 12 * S, H - 16 * S)], fill=wood_d, outline=INK, width=3 * S)
            continue
        pts_top = [(cx + sgn * (10 + ln * t) * S, fy - 10 * S + (40 * t * t) * S) for t in [i / 12 for i in range(13)]]
        pts_bot = [(cx + sgn * (10 + ln * t) * S, fy + 16 * S + (24 * t * t) * S) for t in [i / 12 for i in range(13)]]
        foot = pts_top + pts_bot[::-1]
        d.polygon(foot, fill=wood, outline=INK, width=3 * S)
        x_end = cx + sgn * (10 + ln) * S
        d.ellipse((x_end - 12 * S, fy + 22 * S, x_end + 12 * S, fy + 46 * S), fill=wood_d, outline=INK, width=3 * S)
    # round top: edge band then the top ellipse
    d.rectangle((cx - rx, ty, cx + rx, ty + th), fill=wood_d)
    d.ellipse((cx - rx, ty + th - ry, cx + rx, ty + th + ry), fill=wood_d, outline=INK, width=3 * S)
    d.rectangle((cx - rx + 2 * S, ty, cx + rx - 2 * S, ty + th), fill=wood_d)
    d.line([(cx - rx, ty), (cx - rx, ty + th)], fill=INK, width=3 * S); d.line([(cx + rx, ty), (cx + rx, ty + th)], fill=INK, width=3 * S)
    d.ellipse((cx - rx, ty - ry, cx + rx, ty + ry), fill=wood, outline=INK, width=3 * S)
    for k in range(5):                                   # wood grain on the top
        yy = ty - ry * .6 + k * ry * .3
        d.arc((cx - rx * .8, yy - 10 * S, cx + rx * .8, yy + 10 * S), 200, 340, fill=wood_l, width=2 * S)
    # two books, slightly turned
    def book(x0, y0, w, h, cover, depth):
        d.polygon([(x0, y0), (x0 + w, y0 - depth), (x0 + w, y0 - depth + h), (x0, y0 + h)], fill=(0xF2, 0xE8, 0xD3, 255), outline=INK, width=3 * S)
        for k in range(1, 4):
            yy = y0 + h * k / 4; d.line([(x0 + 4 * S, yy), (x0 + w - 4 * S, yy - depth)], fill=(0xC9, 0xBC, 0xA4, 255), width=S)
        d.polygon([(x0 - 6 * S, y0 - 2 * S), (x0 + w + 4 * S, y0 - depth - 2 * S), (x0 + w + 40 * S, y0 - depth - 30 * S), (x0 + 30 * S, y0 - 30 * S)], fill=cover, outline=INK, width=3 * S)
        d.polygon([(x0 - 6 * S, y0 - 2 * S), (x0 - 6 * S, y0 + h + 2 * S), (x0, y0 + h)], fill=cover, outline=INK, width=2 * S)
    if books:
        book(cx - 110 * S, ty - 14 * S, 150 * S, 22 * S, (0x2E, 0x3E, 0x5C, 255), 6 * S)
        book(cx - 96 * S, ty - 44 * S, 128 * S, 20 * S, (0x7A, 0x2E, 0x2E, 255), 4 * S)
    if old_books:
        def leather(x0, y0, w, h, dep, col, band):
            # a closed book seen from the front: spine face, page block on the right, the cover on top
            dark = tuple(int(c * .72) for c in col[:3]) + (255,)
            d.polygon([(x0, y0), (x0 + w, y0), (x0 + w + dep, y0 - dep * .55), (x0 + dep, y0 - dep * .55)], fill=dark, outline=INK, width=2 * S)   # top cover
            d.rectangle((x0, y0, x0 + w, y0 + h), fill=col, outline=INK, width=2 * S)                                                                  # spine
            d.polygon([(x0 + w, y0), (x0 + w + dep, y0 - dep * .55), (x0 + w + dep, y0 + h - dep * .55), (x0 + w, y0 + h)], fill=(0xEE, 0xE0, 0xC0, 255), outline=INK, width=2 * S)
            for k in range(1, 3): d.line([(x0 + w + 2 * S, y0 + h * k / 3), (x0 + w + dep - 2 * S, y0 + h * k / 3 - dep * .55)], fill=(0xC8, 0xB6, 0x92, 255), width=S)
            for fx in (.18, .82):                                                                                                                         # gold bands
                d.line([(x0 + w * fx, y0 + 2 * S), (x0 + w * fx, y0 + h - 2 * S)], fill=band, width=3 * S)
            d.rectangle((x0 + w * .38, y0 + h * .3, x0 + w * .62, y0 + h * .7), outline=band, width=2 * S)
        bx = cx - 128 * S; by = ty + 6 * S
        for (w, h, col, off) in ((118, 26, (0x6E, 0x42, 0x24, 255), 0), (104, 22, (0x8A, 0x3A, 0x2C, 255), 6), (110, 24, (0x9A, 0x62, 0x34, 255), -4), (92, 20, (0x5A, 0x4A, 0x3A, 255), 10)):
            by -= h * S; leather(bx + off * S, by, w * S, h * S, 22 * S, col, (0xD8, 0xB0, 0x5A, 255))
    if not tea:
        return L.resize((W // S, H // S), Image.LANCZOS)
    # saucer (white with coral ovals) and a tulip tea glass
    if old_books:
        gx, gy = (cx + 52 * S, ty + 4 * S) if not lamp_side else (cx + 18 * S, ty + 10 * S)
    else:
        gx, gy = (cx - 26 * S, ty - 82 * S) if books else (cx - 10 * S, ty - 2 * S)
    d.ellipse((gx - 56 * S, gy - 14 * S, gx + 56 * S, gy + 14 * S), fill=(0xF4, 0xEF, 0xE6, 255), outline=INK, width=3 * S)
    for k in range(6):
        a = math.pi * 2 * k / 6 + .3
        ex, ey = gx + 40 * S * math.cos(a), gy + 9 * S * math.sin(a)
        d.ellipse((ex - 8 * S, ey - 3 * S, ex + 8 * S, ey + 3 * S), fill=(0xE0, 0x7A, 0x62, 255))
    gw = lambda t: (22 - 8 * math.sin(math.pi * min(1, t * 1.25)) ** 2 + 6 * t * t)   # tulip: wide rim, narrow waist
    gh = 74 * S; g_top = gy - gh
    lpts = [(gx - gw(1 - i / 20) * S, g_top + gh * i / 20) for i in range(21)]
    rpts = [(gx + gw(1 - i / 20) * S, g_top + gh * i / 20) for i in range(21)]
    keys = [(0, 22), (.12, 19), (.42, 13), (.72, 20), (.9, 19), (1, 15)]
    def wid(t):
        for (t0, w0), (t1, w1) in zip(keys, keys[1:]):
            if t <= t1: u = (t - t0) / (t1 - t0); u = (1 - math.cos(math.pi * u)) / 2; return w0 + (w1 - w0) * u
        return keys[-1][1]
    lpts = [(gx - wid(i / 40) * S, g_top + gh * i / 40) for i in range(41)]
    rpts = [(2 * gx - x, y) for x, y in lpts]
    glass = Image.new('RGBA', L.size, (0, 0, 0, 0)); dg = ImageDraw.Draw(glass)
    tea_top = g_top + 12 * S
    tea = [(x, y) for x, y in lpts if y >= tea_top] + [(x, y) for x, y in rpts if y >= tea_top][::-1]
    dg.polygon(tea, fill=(0xA8, 0x3A, 0x18, 255))
    dg.polygon([(x + 4 * S, y) for x, y in lpts if y >= tea_top][:24] + [(gx - 4 * S, tea_top + 50 * S), (gx - 4 * S, tea_top)], fill=(0xC4, 0x55, 0x22, 255))
    dg.ellipse((gx - 20 * S, tea_top - 5 * S, gx + 20 * S, tea_top + 5 * S), fill=(0xD7, 0x7A, 0x30, 255))
    dg.polygon(lpts + rpts[::-1], outline=INK, width=3 * S)
    dg.ellipse((gx - 22 * S, g_top - 5 * S, gx + 22 * S, g_top + 5 * S), outline=INK, width=3 * S)
    dg.line([(gx + 9 * S, g_top + 10 * S), (gx + 7 * S, g_top + 30 * S), (gx + 11 * S, g_top + 60 * S)], fill=(255, 255, 255, 170), width=3 * S)   # shine
    L.alpha_composite(glass)
    # a wisp of steam
    st = Image.new('RGBA', L.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(st)
    for k, off in enumerate((-6, 8)):
        pts = [(gx + (off + 8 * math.sin(i / 3 + k)) * S, g_top - 10 * S - i * 6 * S) for i in range(10)]
        ds.line(pts, fill=(255, 255, 255, 120), width=4 * S, joint='curve')
    L.alpha_composite(st.filter(ImageFilter.GaussianBlur(2 * S)))
    return L.resize((W // S, H // S), Image.LANCZOS)

if __name__ == '__main__':
    t = table(); bg = Image.new('RGBA', t.size, (120, 80, 50, 255)); bg.alpha_composite(t); bg.save('/tmp/fcv/table_test.png')
