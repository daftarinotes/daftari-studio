"""A cozy reading room: fireplace on the left, the hedgehog on her sofa in the middle turned to the fire with a book
on her lap, a big window behind with a snowy night, a rug with the sleeping cat, lamp and painting."""
import sys, random
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageChops
sys.path.insert(0, '/tmp/sh')
from short import f, NUM, TXT
ST = '/home/claude/daftari-studio/studio/'
PC = ST + 'assets/photocabin/'
W, H = 1920, 1080; FLOOR = 800
INKC = (0x2A, 0x1F, 0x1B)

def hexc(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def blurmask(draw_fn, blur, amt=1.0, scale=4):
    m = Image.new('L', (W // scale, H // scale), 0); draw_fn(ImageDraw.Draw(m), scale)
    return m.filter(ImageFilter.GaussianBlur(blur)).resize((W, H), Image.BILINEAR).point(lambda p: int(p * amt))

def wall(kind):
    if kind.startswith('#'):
        im = Image.new('RGB', (W, FLOOR + 40), hexc(kind))
        n = Image.effect_noise((W // 2, (FLOOR + 40) // 2), 18).resize((W, FLOOR + 40)).point(lambda p: p - 128 + 128)
        return Image.blend(im, Image.merge('RGB', (n, n, n)), .04)       # a little plaster texture
    t = Image.open(ST + f'looks/{kind}/background.jpg').convert('RGB'); s = (FLOOR + 40) / t.height
    t = t.resize((round(t.width * s), FLOOR + 40)); im = Image.new('RGB', (W, FLOOR + 40)); x = 0; k = 0
    while x < W: im.paste(ImageOps.mirror(t) if k % 2 else t, (x, 0)); x += t.width; k += 1
    return Image.blend(im, Image.new('RGB', im.size, (30, 14, 10)), .2)

def floor():
    t = Image.open(PC + 'floor.jpg').convert('RGB').rotate(90, expand=True); t = t.resize((t.width * 2 // 3, t.height * 2 // 3))
    band = Image.new('RGB', (W, H - FLOOR)); x = 0
    while x < W: band.paste(t.crop((0, 0, t.width, H - FLOOR)), (x, 0)); x += t.width
    return Image.blend(band, Image.new('RGB', band.size, (20, 12, 10)), .3)

def night_outside(w, h, seed=3, houses=True, flakes=True):
    """A snowy night through the glass: deep blue sky, snowy hills, a few warm windows far away, falling snow."""
    rnd = random.Random(seed)
    im = Image.new('RGB', (w, h)); d = ImageDraw.Draw(im)
    for y in range(h): t = y / h; d.line((0, y, w, y), fill=(int(18 + 22 * t), int(28 + 30 * t), int(58 + 40 * t)))
    for k, (yy, col) in enumerate(((.62, (0x6F, 0x80, 0xA6)), (.72, (0xC9, 0xD4, 0xE6)), (.84, (0xEE, 0xF2, 0xF8)))):
        pts = [(0, h)] + [(x, h * yy + 18 * __import__('math').sin(x / (90 + 40 * k) + k)) for x in range(0, w + 20, 20)] + [(w, h)]
        d.polygon(pts, fill=col)
        if k == 0 and houses:   # little houses with warm lit windows on the far hill
            for hx in (w * .15, w * .42, w * .6):
                by = h * yy - 6; d.rectangle((hx, by - 46, hx + 60, by + 10), fill=(0x3A, 0x45, 0x63)); d.polygon([(hx - 8, by - 46), (hx + 30, by - 78), (hx + 68, by - 46)], fill=(0xE9, 0xEE, 0xF6))
                d.rectangle((hx + 12, by - 30, hx + 26, by - 14), fill=(0xFF, 0xD2, 0x7A)); d.rectangle((hx + 36, by - 30, hx + 50, by - 14), fill=(0xFF, 0xD2, 0x7A))
        if k == 1:   # snowy pine trees
            for tx in (w * .05, w * .3, w * .82, w * .92):
                ty = h * yy + 10
                for j in range(3): d.polygon([(tx - 34 + j * 7, ty - j * 26), (tx, ty - 60 - j * 26), (tx + 34 - j * 7, ty - j * 26)], fill=(0x2F, 0x4F, 0x4A))
    for _ in range(140 if flakes else 0):
        x, y, r = rnd.random() * w, rnd.random() * h, rnd.choice((2, 2, 3, 4))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(0xF4, 0xF6, 0xFB))
    return im

def book_on_lap(hog):
    """Lay an open book on her lap (a prop; she herself is unchanged)."""
    w, h = hog.size; bk = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(bk)
    cx, cy, bw, bh = w * .5, h * .575, w * .36, h * .085
    d.polygon([(cx - bw / 2 - 8, cy + 6), (cx, cy + bh * .28 + 8), (cx + bw / 2 + 8, cy + 6), (cx + bw / 2, cy + bh), (cx, cy + bh + bh * .2), (cx - bw / 2, cy + bh)], fill=(0x3F, 0x6B, 0x5A), outline=INKC)   # cover
    d.polygon([(cx - bw / 2, cy), (cx, cy + bh * .25), (cx, cy + bh * 1.05), (cx - bw / 2, cy + bh * .85)], fill=(0xFB, 0xF4, 0xE4), outline=INKC)
    d.polygon([(cx + bw / 2, cy), (cx, cy + bh * .25), (cx, cy + bh * 1.05), (cx + bw / 2, cy + bh * .85)], fill=(0xF6, 0xEC, 0xD6), outline=INKC)
    for i in range(4):
        y0 = cy + bh * (.25 + i * .15)
        d.line((cx - bw / 2 + 14, y0 - bh * .2 + i * 1, cx - 12, y0 + bh * .06), fill=(0xB8, 0xA9, 0x92), width=3)
        d.line((cx + 12, y0 + bh * .06, cx + bw / 2 - 14, y0 - bh * .2 + i * 1), fill=(0xB8, 0xA9, 0x92), width=3)
    out = hog.copy(); out.alpha_composite(bk); return out

def room(wall_kind, fire_png, hog_clip, out, cat_png='/tmp/fcv/cat_ginger.png', glow='#F59A2E'):
    im = Image.new('RGB', (W, H)); im.paste(wall(wall_kind), (0, 0)); im.paste(floor(), (0, FLOOR))
    im = Image.composite(Image.new('RGB', (W, H), (15, 8, 6)), im, blurmask(lambda d, s: d.rectangle((0, (FLOOR - 6) / s, W / s, (FLOOR + 14) / s), fill=255), 3, .6))
    im = im.convert('RGBA')
    # the big window behind the sofa, a snowy night outside
    win = Image.open(PC + 'window.png').convert('RGBA'); ww = 820; win = win.resize((ww, round(win.height * ww / win.width)), Image.LANCZOS)
    wx, wy = 860, 70
    glass = night_outside(win.width - 60, win.height - 60)
    im.paste(glass, (wx + 30, wy + 30)); im.alpha_composite(win, (wx, wy))
    ImageDraw.Draw(im).rounded_rectangle((wx - 20, wy + win.height - 8, wx + win.width + 20, wy + win.height + 22), 6, fill=(0x6A, 0x46, 0x30))   # sill
    # painting, lamp
    pic = Image.open(PC + 'frame.png').convert('RGBA').resize((150, 134)); im.alpha_composite(pic, (690, 250))
    lamp = Image.open(PC + 'lamp.png').convert('RGBA'); lamp = lamp.resize((round(lamp.width * 640 / lamp.height), 640)); im.alpha_composite(lamp, (1730, FLOOR + 140 - 640))
    # warm light: around the lamp shade and from the fire
    gc = hexc(glow)
    im = Image.composite(ImageChops.screen(im.convert('RGB'), Image.new('RGB', (W, H), (0xFF, 0xD8, 0x96))).convert('RGBA'), im,
                         blurmask(lambda d, s: d.ellipse(((1790 - 200) / s, (FLOOR + 140 - 600 - 160) / s, (1790 + 200) / s, (FLOOR + 140 - 600 + 220) / s), fill=255), 16, .35))
    im = Image.composite(ImageChops.screen(im.convert('RGB'), Image.new('RGB', (W, H), gc)).convert('RGBA'), im,
                         blurmask(lambda d, s: d.ellipse((-300 / s, 300 / s, 900 / s, 1150 / s), fill=255), 40, .4))
    # the fireplace on the left, big and a little cut by the edge
    fire = Image.open(fire_png); a = fire.getchannel('A'); band = a.crop((0, 380, W, 560)).getbbox()
    fcx = (band[0] + band[2]) / 2; bottom = a.getbbox()[3]; s = 1.0
    im.alpha_composite(fire, (round(290 - fcx * s), round(FLOOR + 40 - bottom * s)))
    # rug, then the cat asleep on it
    rug = Image.open(PC + 'rug.png').convert('RGBA').resize((1100, 230), Image.LANCZOS); im.alpha_composite(rug, (520, 830))
    cat = Image.open(cat_png); cat = cat.crop(cat.getbbox()); cat = cat.resize((300, round(cat.height * 300 / cat.width)), Image.LANCZOS)
    sh = blurmask(lambda d, s: d.ellipse((640 / s, 990 / s, 930 / s, 1035 / s), fill=255), 3, .45)
    im.alpha_composite(Image.merge('RGBA', (*[Image.new('L', (W, H), 12)] * 3, sh))); im.alpha_composite(cat, (630, 1035 - cat.height))
    # the hedgehog on her sofa in the middle, turned toward the fire, a book on her lap
    hog = Image.open(hog_clip); hog = hog.crop(hog.getbbox())       # the 3D hedgehog reading in her armchair, turned to the fire
    hs = 700 / hog.height; hog = hog.resize((round(hog.width * hs), 700), Image.LANCZOS)
    hx, hy = 990, 990 - 700
    sh = blurmask(lambda d, s: d.ellipse(((hx + 20) / s, 945 / s, (hx + hog.width - 20) / s, 995 / s), fill=255), 4, .55)
    im.alpha_composite(Image.merge('RGBA', (*[Image.new('L', (W, H), 12)] * 3, sh))); im.alpha_composite(hog, (hx, hy))
    im = im.convert('RGB')
    v = blurmask(lambda d, s: d.ellipse((-200 / s, -160 / s, (W + 200) / s, (H + 160) / s), fill=255), 16, 1, 8)
    im = Image.composite(im, Image.new('RGB', (W, H), (12, 6, 6)), v.point(lambda p: int(120 + p * 135 / 255)))
    d = ImageDraw.Draw(im); cx, cy, r = 1790, 140, 92            # the timer, top right
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(0x26, 0x1C, 0x22)); d.arc((cx - r, cy - r, cx + r, cy + r), -90, 210, fill=(0xF3, 0xC9, 0x6B), width=9)
    d.text((cx, cy - 8), '49:51', font=f(NUM, 48), fill=(0xFB, 0xF1, 0xEC), anchor='mm'); d.text((cx, cy + 40), 'focus', font=f(TXT, 26), fill=(0xFB, 0xF1, 0xEC), anchor='mm')
    im.save(out, quality=90)

room('#EADBC5', '/tmp/fcv/fire2_cream.png', '/tmp/fcv/hogread_olive.png', '/tmp/fcv/r1_cream.jpg')
room('brick-wall-1', '/tmp/fcv/fire2_cream.png', '/tmp/fcv/hogread_olive.png', '/tmp/fcv/r2_brick.jpg')
room('#6B1B3F', '/tmp/fcv/fire2_velvet.png', '/tmp/fcv/hogread_sage.png', '/tmp/fcv/r3_velvet.jpg', '/tmp/fcv/cat_grey.png')
room('#1F2A44', '/tmp/fcv/fire2_night.png', '/tmp/fcv/hogread_night.png', '/tmp/fcv/r4_night.jpg')
