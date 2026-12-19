"""Soaad's sketched layout: a room corner seen at an angle. Fireplace on the left wall (in perspective), a big
arched four-pane window on the back wall, the floor running back to the corner, the cat curled up near the fire,
and the hedgehog's armchair in front of the window, turned toward the fire."""
import sys, math, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops
sys.path.insert(0, '/tmp/fcv'); sys.path.insert(0, '/tmp/sh')
import room as R
from short import f, NUM, TXT
W, H = 1920, 1080
CORNER_TOP, CORNER_BOT = (595, 0), (619, 809)
FLOOR_R = (1920, 968)
INKC = (0x2A, 0x1F, 0x1B)

def hexc(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def quad_onto(dst, src, quad):
    """Paste src (RGBA) onto dst, mapped to quad = (TL, TR, BR, BL)."""
    # PIL QUAD wants the source corners for each output corner; we build the output by inverse mapping a bounding box
    xs = [p[0] for p in quad]; ys = [p[1] for p in quad]
    x0, y0, x1, y1 = int(min(xs)), int(min(ys)), int(max(xs)) + 1, int(max(ys)) + 1
    import numpy as np
    # solve the perspective transform from output box to source rectangle
    def coeffs(pa, pb):
        A = []; B = []
        for (x, y), (u, v) in zip(pa, pb):
            A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B += [u, v]
        return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()
    w, h = src.size
    c = coeffs([(x - x0, y - y0) for x, y in quad], [(0, 0), (w, 0), (w, h), (0, h)])
    out = src.transform((x1 - x0, y1 - y0), Image.PERSPECTIVE, c, Image.BICUBIC)
    m = Image.new('L', out.size, 0); ImageDraw.Draw(m).polygon([(x - x0, y - y0) for x, y in quad], fill=255)
    out.putalpha(ImageChops.multiply(out.getchannel('A'), m))
    dst.alpha_composite(out, (x0, y0))

def window_layer(wall_col):
    """The big arched window with four panes and a snowy night behind the glass."""
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    x0, x1, top, bot = 760, 1800, 34, 790
    cx = (x0 + x1) / 2; rx = (x1 - x0) / 2; ry = 360; cy = top + ry
    def arch(d, inset, fill=None, outline=None, width=1):
        pts = [(x0 + inset, bot - inset)]
        for k in range(0, 181, 3):
            a = math.radians(180 - k); pts.append((cx + (rx - inset) * math.cos(a), cy - (ry - inset) * math.sin(a)))
        pts.append((x1 - inset, bot - inset))
        d.polygon(pts, fill=fill, outline=outline, width=width)
        return pts
    d = ImageDraw.Draw(L)
    arch(d, 0, fill=(0x5E, 0x3E, 0x2C, 255))                          # wooden frame
    glass_mask = Image.new('L', (W, H), 0); arch(ImageDraw.Draw(glass_mask), 40, fill=255)
    out = R.night_outside(x1 - x0, bot - top, seed=5).convert('RGBA')
    sky = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sky.paste(out, (x0, top))
    L = Image.composite(sky, L, glass_mask)
    d = ImageDraw.Draw(L)
    # mullions: a cross dividing four panes
    d.rectangle((cx - 16, top + 30, cx + 16, bot - 30), fill=(0x5E, 0x3E, 0x2C, 255))
    d.rectangle((x0 + 30, 402 - 16, x1 - 30, 402 + 16), fill=(0x5E, 0x3E, 0x2C, 255))
    arch(d, 0, outline=INKC + (255,), width=6); arch(d, 40, outline=INKC + (255,), width=4)
    for r in ((cx - 16, top + 40, cx + 16, bot - 40), (x0 + 40, 386, x1 - 40, 418)): d.rectangle(r, outline=INKC + (255,), width=3)
    # the sill
    d.rounded_rectangle((x0 - 40, bot - 6, x1 + 40, bot + 34), 8, fill=(0x6E, 0x4A, 0x34, 255), outline=INKC + (255,), width=4)
    return L

def build(wall='#EADBC5', left='#DCC9AE', fire_png='/tmp/fcv/fire2_cream.png', hog_png='/tmp/fcv/hogread_olive.png',
          cat_png='/tmp/fcv/cat_ginger.png', glow='#F59A2E', out='/tmp/fcv/corner.jpg'):
    im = Image.new('RGBA', (W, H), hexc(wall) + (255,)); d = ImageDraw.Draw(im)
    # floor: planks in perspective, running back toward the corner
    floor_q = [CORNER_BOT, FLOOR_R, (W, H), (0, H)]
    t = Image.open(R.PC + 'floor.jpg').convert('RGBA').rotate(90, expand=True)        # planks running left to right
    fl = Image.new('RGBA', (t.width * 3, t.height * 4))
    for i in range(3):
        for j in range(4): fl.paste(t, (i * t.width, j * t.height))
    quad_onto(im, fl, [(CORNER_BOT[0] - 30, CORNER_BOT[1]), FLOOR_R, (W + 900, H + 40), (-700, H + 40)])
    shade = Image.new('L', (W, H), 0); ImageDraw.Draw(shade).polygon(floor_q, fill=70)
    im = Image.composite(Image.new('RGBA', (W, H), (25, 14, 10, 255)), im, shade)
    # left wall, a little darker, then the corner line
    d = ImageDraw.Draw(im)
    d.polygon([(0, 0), CORNER_TOP, CORNER_BOT, (0, H)], fill=hexc(left) + (255,))
    # mask the floor back over the left wall's bottom so the edge follows the floor line
    fm = Image.new('L', (W, H), 0); ImageDraw.Draw(fm).polygon(floor_q, fill=255)
    base = im.copy()
    # back wall again where it should be (above the back floor edge)
    bw = Image.new('L', (W, H), 0); ImageDraw.Draw(bw).polygon([CORNER_TOP, (W, 0), FLOOR_R, CORNER_BOT], fill=255)
    im = Image.composite(Image.new('RGBA', (W, H), hexc(wall) + (255,)), im, bw)
    flr = Image.new('RGBA', (W, H)); quad_onto(flr, fl, [(CORNER_BOT[0] - 30, CORNER_BOT[1]), FLOOR_R, (W + 900, H + 40), (-700, H + 40)])
    flr = Image.composite(Image.new('RGBA', (W, H), (25, 14, 10, 255)), flr, Image.new('L', (W, H), 70))
    im = Image.composite(flr, im, fm)
    d = ImageDraw.Draw(im)
    d.line([CORNER_TOP, CORNER_BOT], fill=(0, 0, 0, 60), width=4)
    d.line([CORNER_BOT, FLOOR_R], fill=(30, 18, 12, 200), width=5); d.line([CORNER_BOT, (0, H)], fill=(30, 18, 12, 200), width=5)
    # the window on the back wall
    im.alpha_composite(window_layer(wall))
    # firelight on the left wall and floor
    gc = hexc(glow)
    g = R.blurmask(lambda dd, s: dd.ellipse((-200 / s, 420 / s, 900 / s, 1200 / s), fill=255), 40, .45)
    im = Image.composite(ImageChops.screen(im.convert('RGB'), Image.new('RGB', (W, H), gc)).convert('RGBA'), im, g)
    # the fireplace on the left wall, in perspective
    fire = Image.open(fire_png); a = fire.getchannel('A'); bb = a.getbbox()
    band = a.crop((0, 380, W, 560)).getbbox(); fx0, fx1 = band[0] - 40, band[2] + 40
    fire = fire.crop((fx0, bb[1], fx1, bb[3]))
    quad_onto(im, fire, [(10, 470), (565, 255), (600, 812), (10, 1075)])
    # rug and the cat by the fire
    rug = Image.open(R.PC + 'rug.png').convert('RGBA')
    quad_onto(im, rug, [(560, 905), (1500, 930), (1640, 1070), (330, 1060)])
    cat = Image.open(cat_png); cat = cat.crop(cat.getbbox()); cat = cat.resize((330, round(cat.height * 330 / cat.width)), Image.LANCZOS)
    sh = R.blurmask(lambda dd, s: dd.ellipse((600 / s, 1000 / s, 920 / s, 1050 / s), fill=255), 3, .45)
    im.alpha_composite(Image.merge('RGBA', (*[Image.new('L', (W, H), 12)] * 3, sh))); im.alpha_composite(cat, (590, 1040 - cat.height))
    # the hedgehog in her armchair in front of the window, turned to the fire
    hog = Image.open(hog_png); hog = hog.crop(hog.getbbox()); hs = 600 / hog.height; hog = hog.resize((round(hog.width * hs), 600), Image.LANCZOS)
    hx, hy = 1080, 1015 - 600
    sh = R.blurmask(lambda dd, s: dd.ellipse(((hx + 30) / s, 980 / s, (hx + hog.width - 30) / s, 1030 / s), fill=255), 4, .55)
    im.alpha_composite(Image.merge('RGBA', (*[Image.new('L', (W, H), 12)] * 3, sh))); im.alpha_composite(hog, (hx, hy))
    im = im.convert('RGB')
    v = R.blurmask(lambda dd, s: dd.ellipse((-200 / s, -160 / s, (W + 200) / s, (H + 160) / s), fill=255), 16, 1, 8)
    im = Image.composite(im, Image.new('RGB', (W, H), (12, 6, 6)), v.point(lambda p: int(130 + p * 125 / 255)))
    d = ImageDraw.Draw(im); cx, cy, r = 150, 140, 88           # timer on the left wall, top corner
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(0x26, 0x1C, 0x22)); d.arc((cx - r, cy - r, cx + r, cy + r), -90, 210, fill=(0xF3, 0xC9, 0x6B), width=9)
    d.text((cx, cy - 8), '49:51', font=f(NUM, 46), fill=(0xFB, 0xF1, 0xEC), anchor='mm'); d.text((cx, cy + 38), 'focus', font=f(TXT, 25), fill=(0xFB, 0xF1, 0xEC), anchor='mm')
    im.save(out, quality=90)

if __name__ == '__main__':
    build()
