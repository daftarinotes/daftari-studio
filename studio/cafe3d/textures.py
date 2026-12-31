"""Textures for the café library: a persian-style rug, book covers, framed pictures (all invented)."""
import math, random
from PIL import Image, ImageDraw, ImageFilter
r = random.Random(7)
RED, NAVY, CREAM, RUST, GOLD, DKRED, TEAL = (140, 44, 40), (44, 56, 90), (222, 204, 170), (182, 96, 58), (200, 160, 90), (104, 30, 30), (58, 92, 100)

def rug(w=2400, h=1800):
    im = Image.new('RGB', (w, h), RED); d = ImageDraw.Draw(im)
    for k, (col, inset) in enumerate([(NAVY, 0), (CREAM, 40), (RUST, 90), (NAVY, 140), (CREAM, 175), (RED, 190)]):
        d.rectangle((inset, inset, w - inset, h - inset), fill=col)
    # border flowers
    for x in range(110, w - 100, 70):
        for y in (115, h - 115):
            d.ellipse((x - 16, y - 16, x + 16, y + 16), fill=GOLD); d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=DKRED)
    for y in range(110, h - 100, 70):
        for x in (115, w - 115):
            d.ellipse((x - 16, y - 16, x + 16, y + 16), fill=GOLD); d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=DKRED)
    # field: little motifs
    lat = Image.new('RGB', (w, h), RED); ld = ImageDraw.Draw(lat)
    for k in range(-h, w + h, 90):                               # a fine diamond lattice, only in the field
        ld.line((k, 0, k + h, h), fill=DKRED, width=3); ld.line((k + h, 0, k, h), fill=DKRED, width=3)
    im.paste(lat.crop((200, 200, w - 200, h - 200)), (200, 200)); d = ImageDraw.Draw(im)
    for _ in range(3200):
        x, y = r.uniform(220, w - 220), r.uniform(220, h - 220); c = r.choice([NAVY, CREAM, RUST, GOLD, TEAL, DKRED]); s = r.uniform(4, 10)
        if r.random() < .5: d.polygon([(x, y - s), (x + s, y), (x, y + s), (x - s, y)], fill=c)
        else:
            for a in range(0, 360, 60): d.ellipse((x + math.cos(math.radians(a)) * s - 4, y + math.sin(math.radians(a)) * s - 4, x + math.cos(math.radians(a)) * s + 4, y + math.sin(math.radians(a)) * s + 4), fill=c)
    # central medallion
    cx, cy = w / 2, h / 2
    for rr, c in ((520, NAVY), (470, CREAM), (430, TEAL), (360, RUST), (300, NAVY), (220, CREAM), (160, RED), (90, GOLD), (40, NAVY)):
        pts = [(cx + math.cos(a) * rr * (1 + .07 * math.cos(16 * a)) * (1.25 if abs(math.cos(a)) > .98 else 1), cy + math.sin(a) * rr * .7 * (1 + .07 * math.cos(16 * a))) for a in [i / 180 * math.pi for i in range(360)]]
        d.polygon(pts, fill=c)
    for a in range(0, 360, 30):
        x, y = cx + math.cos(math.radians(a)) * 260, cy + math.sin(math.radians(a)) * 190
        d.ellipse((x - 22, y - 22, x + 22, y + 22), fill=GOLD); d.ellipse((x - 10, y - 10, x + 10, y + 10), fill=DKRED)
    # corner pieces
    for (x, y, a0) in ((200, 200, 0), (w - 200, 200, 90), (w - 200, h - 200, 180), (200, h - 200, 270)):
        for rr, c in ((230, NAVY), (190, CREAM), (150, TEAL), (100, RUST)):
            d.pieslice((x - rr, y - rr, x + rr, y + rr), a0, a0 + 90, fill=c)
    im = im.filter(ImageFilter.GaussianBlur(1.2))
    # worn, woven look
    px = im.load()
    noise = Image.effect_noise((w, h), 22).convert('L')
    im = Image.composite(im, Image.new('RGB', (w, h), (60, 30, 25)), noise.point(lambda v: 210 + v // 6))
    return im

def cover(i):
    rr = random.Random(100 + i); w, h = 400, 560
    bg = rr.choice([(214, 60, 52), (32, 44, 70), (232, 220, 196), (40, 120, 110), (230, 180, 60), (20, 20, 22), (120, 40, 60), (240, 240, 236), (70, 110, 160), (200, 110, 60)])
    im = Image.new('RGB', (w, h), bg); d = ImageDraw.Draw(im)
    kind = i % 5; fg = rr.choice([(250, 246, 236), (20, 20, 24), (220, 60, 50), (240, 200, 80), (60, 130, 170)])
    if kind == 0: d.ellipse((90, 160, 310, 380), fill=fg)
    elif kind == 1: d.rectangle((60, 120, 340, 440), fill=fg); d.rectangle((90, 150, 310, 410), fill=bg)
    elif kind == 2:
        for k in range(6): d.rectangle((0, 120 + k * 50, w, 140 + k * 50), fill=fg)
    elif kind == 3: d.polygon([(200, 120), (340, 440), (60, 440)], fill=fg)
    else:
        for k in range(30): x, y = rr.uniform(40, 360), rr.uniform(140, 470); d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=fg)
    d.rectangle((40, 40, 360, 90), fill=fg); d.rectangle((40, 490, 240, 515), fill=fg)       # a title and author block (no words)
    return im

def picture(i):
    rr = random.Random(300 + i); w, h = 400, 520
    im = Image.new('RGB', (w, h), rr.choice([(210, 196, 170), (60, 70, 80), (150, 130, 100)])); d = ImageDraw.Draw(im)
    for k in range(5):
        c = rr.choice([(120, 60, 40), (40, 60, 80), (200, 170, 110), (90, 110, 80), (30, 30, 34)])
        x, y = rr.uniform(0, w), rr.uniform(0, h); s = rr.uniform(60, 200)
        d.ellipse((x - s, y - s * .7, x + s, y + s * .7), fill=c)
    return im.filter(ImageFilter.GaussianBlur(6))

if __name__ == '__main__':
    rug().save('tex/rug.png')
    for i in range(16): cover(i).save(f'tex/cover{i}.png')
    for i in range(6): picture(i).save(f'tex/pic{i}.png')
