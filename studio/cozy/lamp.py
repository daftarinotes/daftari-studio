"""An original stained-glass table lamp, drawn in the Cozy corner's style (flat colours, dark ink outlines), in the
spirit of the Tiffany-style lamps Soaad liked. Two shades: amber (amber and cream glass with red and green
jewels) and petal (cream petals). lamp(kind) returns an RGBA picture about 300 px tall, lit from inside."""
import math
from PIL import Image, ImageDraw, ImageFilter

INK = (0x2A, 0x1F, 0x1B, 255)
S = 2   # drawn at twice the size, then made smaller so the lines stay smooth


def _dome_point(cx, top, H, Wd, t, phi):
    """A point on the dome: t = 0 at the top, 1 at the rim; phi = angle around (front = 0)."""
    w = Wd * (.16 + .84 * math.sqrt(max(0.0, 1 - (1 - t) ** 2)))    # a round dome, narrow at the top
    y = top + H * t + 22 * S * (1 - math.cos(phi)) * t * .3            # the far side curves up a little

    return cx + w * math.sin(phi), y


def lamp(kind='amber'):
    w, h = 300 * S, 330 * S
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, top, H, Wd = w / 2, 22 * S, 108 * S, 132 * S
    # the stand: a bronze stem on a round, layered base (drawn first, the shade sits over its top)
    br, br2, br3 = (0x7A, 0x5A, 0x34, 255), (0x9C, 0x76, 0x44, 255), (0x5A, 0x40, 0x24, 255)
    base_y = h - 14 * S
    d.ellipse((cx - 62 * S, base_y - 22 * S, cx + 62 * S, base_y + 8 * S), fill=br3, outline=INK, width=3 * S)
    d.ellipse((cx - 56 * S, base_y - 30 * S, cx + 56 * S, base_y - 2 * S), fill=br, outline=INK, width=3 * S)
    foot = [(cx + x * S, base_y - 16 * S - (.5 + .5 * math.cos(math.pi * x / 34)) ** 1.8 * 46 * S - 2 * S) for x in range(-34, 35, 2)]
    d.polygon(foot + [(cx + 34 * S, base_y - 16 * S), (cx - 34 * S, base_y - 16 * S)], fill=br2, outline=INK)
    d.rectangle((cx - 9 * S, top + H - 6 * S, cx + 9 * S, base_y - 58 * S), fill=br, outline=INK, width=3 * S)
    for yy in (base_y - 90 * S, base_y - 130 * S):
        d.rounded_rectangle((cx - 15 * S, yy - 6 * S, cx + 15 * S, yy + 6 * S), 4 * S, fill=br2, outline=INK, width=3 * S)
    d.line([(cx - 3 * S, top + H), (cx - 3 * S, base_y - 60 * S)], fill=(0xC0, 0x98, 0x5E, 255), width=2 * S)   # a little shine
    # the shade: rows and columns of glass pieces, with lead lines
    rows = [0, .22, .45, .7, .86, 1.0]; cols = [math.radians(a) for a in range(-84, 85, 12)]
    if kind == 'petal':
        glass = lambda r, c: [(0xFB, 0xE4, 0xAE, 255), (0xF6, 0xD8, 0x98, 255)][c % 2]
        cols = [math.radians(a) for a in range(-84, 85, 28)]; rows = [0, 1.0]
    else:
        def glass(r, c):
            if r == 3 and c % 3 == 1: return (0xB8, 0x3A, 0x34, 255)          # red jewels in the band
            if r == 3: return (0x5E, 0x84, 0x4E, 255) if c % 3 == 0 else (0xE6, 0xB0, 0x52, 255)
            if r == 4: return (0x8E, 0x5E, 0x2C, 255)                         # the darker rim band
            return [(0xF0, 0xC8, 0x7A, 255), (0xE2, 0xAE, 0x5C, 255), (0xF6, 0xDA, 0x9C, 255)][(r + c) % 3]
    for ri in range(len(rows) - 1):
        for ci in range(len(cols) - 1):
            t0, t1 = rows[ri], rows[ri + 1]; p0, p1 = cols[ci], cols[ci + 1]
            m = max(2, int((t1 - t0) * 24))                                  # follow the dome's curve on all four sides
            pts = [_dome_point(cx, top, H, Wd, t0, p0 + (p1 - p0) * k / 6) for k in range(7)]
            pts += [_dome_point(cx, top, H, Wd, t0 + (t1 - t0) * k / m, p1) for k in range(1, m + 1)]
            pts += [_dome_point(cx, top, H, Wd, t1, p1 - (p1 - p0) * k / 6) for k in range(1, 7)]
            pts += [_dome_point(cx, top, H, Wd, t1 - (t1 - t0) * k / m, p0) for k in range(1, m)]
            d.polygon(pts, fill=glass(ri, ci), outline=INK)
    for ci in range(len(cols)):                                               # lead lines down the dome
        d.line([_dome_point(cx, top, H, Wd, k / 20, cols[ci]) for k in range(21)], fill=INK, width=3 * S)
    for t in rows[1:-1]:
        d.line([_dome_point(cx, top, H, Wd, t, cols[0] + (cols[-1] - cols[0]) * k / 40) for k in range(41)], fill=INK, width=3 * S)
    # the scalloped rim
    rim = [_dome_point(cx, top, H, Wd, 1, cols[0] + (cols[-1] - cols[0]) * k / 60) for k in range(61)]
    n = 11 if kind != 'petal' else len(cols) - 1
    for k in range(n):
        a, b = rim[k * 60 // n], rim[(k + 1) * 60 // n]
        if kind == 'petal':                                                 # round petal tips with a little bead between
            mx, my = (a[0] + b[0]) / 2, max(a[1], b[1])
            arc = [(mx + (a[0] - mx) * math.cos(u), my + 16 * S * math.sin(u)) for u in [math.pi * j / 16 for j in range(17)]]
            d.polygon([a] + arc[::-1] + [b], fill=glass(0, k), outline=INK)
            d.ellipse((a[0] - 5 * S, a[1] - 2 * S, a[0] + 5 * S, a[1] + 8 * S), fill=(0xF4, 0xF0, 0xE4, 255), outline=INK, width=2 * S)
        else:
            mx, my = (a[0] + b[0]) / 2, max(a[1], b[1]) + 9 * S
            d.polygon([a, (mx, my), b], fill=(0x8E, 0x5E, 0x2C, 255), outline=INK)
    d.line(rim, fill=INK, width=4 * S)
    # the cap and finial on top
    d.ellipse((cx - 20 * S, top - 6 * S, cx + 20 * S, top + 10 * S), fill=br3, outline=INK, width=3 * S)
    d.polygon([(cx - 6 * S, top - 4 * S), (cx + 6 * S, top - 4 * S), (cx, top - 22 * S)], fill=br3, outline=INK)
    # the light inside: a warm glow through the glass, brightest low down
    glow = Image.new('L', (w, h), 0); gd = ImageDraw.Draw(glow)
    gd.ellipse((cx - Wd * .7, top + H * .45, cx + Wd * .7, top + H * 1.05), fill=150)
    glow = glow.filter(ImageFilter.GaussianBlur(26 * S))
    shade_mask = Image.new('L', (w, h), 0)
    ImageDraw.Draw(shade_mask).polygon([_dome_point(cx, top, H, Wd, k / 20, cols[0]) for k in range(21)] + rim[::-1][:0] + rim[::-1] + [_dome_point(cx, top, H, Wd, k / 20, cols[-1]) for k in range(20, -1, -1)], fill=255)
    from PIL import ImageChops
    g = ImageChops.multiply(glow, shade_mask)
    light = Image.new('RGBA', (w, h), (255, 236, 190, 0)); light.putalpha(g.point(lambda p: int(p * .55)))
    im.alpha_composite(light)
    return im.resize((w // S, h // S), Image.LANCZOS)


if __name__ == '__main__':
    c = Image.new('RGBA', (640, 360), (0x5E, 0x3E, 0x2C, 255))
    c.alpha_composite(lamp('amber'), (10, 15)); c.alpha_composite(lamp('petal'), (330, 15))
    c.convert('RGB').save('/tmp/drawn_lamps.png')
