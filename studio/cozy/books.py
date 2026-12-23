"""Books standing on the window sill, drawn in the room's style (flat leather colours, ink outlines, gold tooling),
after the antique book photos Soaad shared: forest green, navy, oxblood, tan, chestnut, black and plum spines with
gold bands and little ornaments. Real sizes: the window is about 330 px a metre on the flat window, so a book is
110 to 150 px tall (big old hardbacks) and 18 to 26 px thick."""
import math, random
from PIL import ImageDraw

INK = (0x2A, 0x1F, 0x1B, 255)
GOLD = (0xD6, 0xB0, 0x5C, 255)
LEATHER = [(0x2F, 0x4A, 0x34), (0x1F, 0x2A, 0x44), (0x7A, 0x1F, 0x25), (0x9A, 0x62, 0x36), (0x6A, 0x3A, 0x22),
           (0x24, 0x20, 0x1E), (0x5E, 0x2A, 0x44), (0xA8, 0x50, 0x2C), (0x4C, 0x5A, 0x32)]


def spine(d, x, base, w, h, col, rnd, lean=0.0):
    """One upright book, spine towards us. lean tilts it (radians) around its bottom corner."""
    def rot(px, py):
        if not lean: return (px, py)
        ox, oy = (x + w, base) if lean > 0 else (x, base)
        c, s = math.cos(lean), math.sin(lean); dx, dy = px - ox, py - oy
        return (ox + dx * c - dy * s, oy + dx * s + dy * c)
    P = lambda pts: [rot(*p) for p in pts]
    c = col + (255,); dark = tuple(int(v * .75) for v in col) + (255,)
    d.polygon(P([(x, base), (x, base - h), (x + w, base - h), (x + w, base)]), fill=c, outline=INK)
    d.polygon(P([(x + w * .72, base - 1), (x + w * .72, base - h + 1), (x + w - 1, base - h + 1), (x + w - 1, base - 1)]), fill=dark)
    for fy in sorted(rnd.sample([.1, .18, .3, .62, .78, .88], rnd.choice((2, 3, 4)))):      # gold bands
        y = base - h * fy; d.line(P([(x + 1, y), (x + w - 1, y)]), fill=GOLD, width=2)
    if rnd.random() < .7:                                                                  # a title label or an ornament
        ly = base - h * rnd.uniform(.42, .55)
        if rnd.random() < .5: d.polygon(P([(x + 2, ly - 8), (x + w - 2, ly - 8), (x + w - 2, ly + 8), (x + 2, ly + 8)]), fill=(0x1E, 0x18, 0x14, 255), outline=GOLD)
        else: d.polygon(P([(x + w / 2, ly - 6), (x + w - 3, ly), (x + w / 2, ly + 6), (x + 3, ly)]), fill=GOLD)
    d.line(P([(x, base), (x, base - h), (x + w, base - h), (x + w, base), (x, base)]), fill=INK, width=2)


def lying(d, x, base, w, h, col, rnd):
    """A book lying flat: we see its spine side on."""
    c = col + (255,)
    d.rectangle((x, base - h, x + w, base), fill=c, outline=INK, width=2)
    d.rectangle((x + w - 8, base - h + 2, x + w - 2, base - 2), fill=(0xEE, 0xE0, 0xC0, 255))      # page edges at the end
    for fx in (.12, .88 - 8 / w): d.line([(x + w * fx, base - h + 2), (x + w * fx, base - 2)], fill=GOLD, width=2)
    d.rectangle((x + w * .35, base - h + 4, x + w * .6, base - 4), outline=GOLD, width=1)


def sill_books(L, x0, x1, sill_y, seed=12):
    """A row of books on the left of the sill (the part you can see past Sabri's chair), a leaning one, and a short
    lying stack after it. Sized like big old hardbacks (about 30 to 40 cm tall)."""
    rnd = random.Random(seed); d = ImageDraw.Draw(L)
    x = x0 + 64; order = [0, 2, 1, 3, 4, 6, 0, 5, 7, 2, 8, 1, 3]
    for k, ci in enumerate(order):
        w = rnd.randint(21, 31); h = rnd.randint(128, 176)
        spine(d, x, sill_y, w, h, LEATHER[ci], rnd); x += w + rnd.choice((0, 0, 1))
    spine(d, x + 16, sill_y, 26, 156, LEATHER[3], rnd, lean=.3)
    sx = x + 108; by = sill_y
    for (w, h, ci) in ((164, 28, 1), (148, 25, 2), (130, 22, 4)):
        lying(d, sx + (164 - w) // 2, by, w, h, LEATHER[ci], rnd); by -= h


def sill_photo_books(L, x0, x1, sill_y):
    """The photo version: two rows of Soaad's book photos (assets/cozy/books), cut out, standing on the left of the
    sill at real size (about 35 cm tall), a little shaded to sit in the room's evening light."""
    from pathlib import Path
    from PIL import Image, ImageEnhance
    here = Path(__file__).resolve().parent.parent / 'assets/cozy/books'
    x = x0 + 64
    for name, h in (('rackham', 212), ('classics', 192)):
        b = Image.open(here / f'{name}.png').convert('RGBA'); w = int(b.width * h / b.height)
        b = b.resize((w, h), Image.LANCZOS); a = b.getchannel('A')
        b = ImageEnhance.Brightness(b).enhance(.82); b.putalpha(a)
        L.alpha_composite(b, (int(x), int(sill_y - h))); x += w + 6
