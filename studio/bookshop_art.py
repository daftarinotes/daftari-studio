"""Drawing for the bookshop look (bookshop.py): the cozy book-filled inside and the indigo shop fronts. Designed with Soaad on 29 Dec."""
import math, random, sys
import numpy as np
import cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
S = str(__import__('pathlib').Path(__file__).resolve().parent) + '/'
W, H = 1920, 1080
FONT = S + 'assets/fonts/Caladea-Bold.ttf'

def to_img(surf):
    a = np.frombuffer(bytes(surf.get_data()), np.uint8).reshape(surf.get_height(), surf.get_width(), 4).astype(np.float32)
    al = a[..., 3:4]; rgb = np.where(al > 0, a[..., [2, 1, 0]] * 255 / np.maximum(al, 1), 0)
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), al], -1).astype(np.uint8), 'RGBA')

def hexc(h, a=1.):
    h = h.lstrip('#'); return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)

def shade(c, k): return tuple(max(0, min(1, v * k)) for v in c[:3]) + (c[3] if len(c) > 3 else 1,)

# ---------------- the cozy inside ----------------
CLEAR = [10000, 10000]
FLOOR_Y = [1000]
FAIRY_Y = [372]
LAYERS = {}


def interior(sabri=True, hog_xy=(760, 400), hog_h=470):
    im = Image.new('RGB', (W, H), (58, 36, 24))
    d = ImageDraw.Draw(im)
    for x in range(0, W, 60): d.line((x, 0, x, H), fill=(66, 42, 28), width=3)          # wood panelling
    bk = Image.open(S + 'assets/photocabin/books.png').convert('RGBA')
    bh = 820; bw = int(bk.width * bh / bk.height); bk = bk.resize((bw, bh), Image.LANCZOS)
    bk = ImageEnhance.Brightness(bk).enhance(.8)
    for i, x in enumerate(range(40, W, bw + 6)):
        b = bk if i % 2 == 0 else bk.transpose(Image.FLIP_LEFT_RIGHT)
        im.paste(b, (x, 230), b)
    d = ImageDraw.Draw(im)
    fy = FLOOR_Y[0]                                                                     # wooden floor inside the shop
    d.rectangle((0, fy, W, H), fill=(92, 60, 38))
    for k, y in enumerate(range(fy, H, 22)):
        d.line((0, y, W, y), fill=(74, 46, 28), width=3)
        for x in range((k * 97) % 180, W, 180): d.line((x, y, x, y + 22), fill=(74, 46, 28), width=2)
    d.rectangle((0, fy - 14, W, fy), fill=(60, 38, 24))                                 # skirting board under the shelves
    im = im.convert('RGBA')
    rug = Image.open(S + 'assets/photocabin/rug.png').convert('RGBA').resize((900, 120)); im.alpha_composite(rug, (420, FLOOR_Y[0] + 8))
    halo = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(halo).ellipse((hog_xy[0] - 120, hog_xy[1] - 60, hog_xy[0] + int(hog_h * .76) + 120, hog_xy[1] + hog_h + 40), fill=(255, 214, 150, 120))
    im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(70)))
    LAYERS['back'] = im.copy()
    if sabri:
        hog = Image.open('/tmp/side.png').convert('RGBA').crop((435, 123, 955, 804))
        hog = hog.resize((int(hog.width * hog_h / hog.height), hog_h), Image.LANCZOS)
        sh = Image.new('RGBA', hog.size, (0, 0, 0, 0)); sh.putalpha(hog.getchannel('A').point(lambda v: v // 3))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)), (hog_xy[0] + 18, hog_xy[1] + 14)); im.alpha_composite(hog, hog_xy)
    # front display: a low table of book stacks and face-out books
    fl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf); r = random.Random(3)
    cols = ['#8C3B2E', '#2F4A6B', '#C9A25A', '#5A7A55', '#B86B4B', '#3D3552', '#D9C6A3', '#7A2F3A', '#4E6E7E', '#E0B060']
    cr.rectangle(120, 860, 1340, 30); cr.set_source_rgba(*hexc('#5B3A24')); cr.fill()
    cr.rectangle(120, 885, 1340, 200); cr.set_source_rgba(*hexc('#3E2718')); cr.fill()
    x = 150
    while x < 1420:
        if CLEAR[0] - 40 < x < CLEAR[1]: x = CLEAR[1] + 10; continue
        n = r.randint(3, 7); y = 860
        if r.random() < .3:                                   # a face-out book on a stand
            w_, h_ = r.randint(90, 120), r.randint(130, 160); c = hexc(r.choice(cols))
            cr.rectangle(x, y - h_, w_, h_); cr.set_source_rgba(*c); cr.fill()
            cr.rectangle(x + 10, y - h_ + 18, w_ - 20, 22); cr.set_source_rgba(1, .95, .85, .85); cr.fill()
            cr.arc(x + w_ / 2, y - h_ / 2 + 14, 18, 0, 7); cr.set_source_rgba(*shade(c, 1.35)); cr.fill()
            x += w_ + 18; continue
        w_ = r.randint(110, 150)
        for k in range(n):
            th = r.randint(14, 24); ww = w_ - r.randint(0, 22); c = hexc(r.choice(cols))
            cr.rectangle(x + r.randint(-6, 6), y - th, ww, th); cr.set_source_rgba(*c); cr.fill()
            cr.rectangle(x, y - th + 3, ww, 2); cr.set_source_rgba(1, 1, 1, .18); cr.fill(); y -= th
        x += w_ + 22
    # pendant lights
    for px_ in (330, 1260):
        cr.move_to(px_, 0); cr.line_to(px_, 420); cr.set_source_rgba(.1, .08, .06, 1); cr.set_line_width(3); cr.stroke()
        cr.move_to(px_ - 46, 470); cr.curve_to(px_ - 40, 420, px_ + 40, 420, px_ + 46, 470); cr.close_path(); cr.set_source_rgba(*hexc('#2B3B5E')); cr.fill()
        cr.arc(px_, 474, 14, 0, 7); cr.set_source_rgba(1, .9, .6, 1); cr.fill()
    # fairy lights across the top of the window
    for k in range(60):
        xx = 150 + k * 22; yy = FAIRY_Y[0] + 12 * math.sin(k * .45)
        cr.arc(xx, yy, 4, 0, 7); cr.set_source_rgba(1, .85, .5, 1); cr.fill()
    im.alpha_composite(to_img(surf)); fl.alpha_composite(to_img(surf))
    # warm light: glows from the lamps
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
    for (cx, cy, rr, a) in ((330, 480, 300, 90), (1260, 480, 300, 90), (1600, 500, 260, 60)):
        g.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(255, 190, 110, a))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(90))); fl.alpha_composite(glow.filter(ImageFilter.GaussianBlur(90)))
    LAYERS['front'] = fl
    return im

# ---------------- the shop fronts ----------------
def bricks(cr, y0, y1):
    cr.rectangle(0, y0, W, y1 - y0); cr.set_source_rgba(*hexc('#6E3A2C')); cr.fill(); r = random.Random(5)
    for row, y in enumerate(range(int(y0), int(y1), 26)):
        off = 0 if row % 2 else 40
        for x in range(-80 + off, W, 80):
            c = hexc(r.choice(['#7E4433', '#8A4B37', '#6B392B', '#93533C', '#5E3226']))
            cr.rectangle(x + 2, y + 2, 76, 22); cr.set_source_rgba(*c); cr.fill()

def panel(cr, x, y, w, h, base):
    cr.rectangle(x, y, w, h); cr.set_source_rgba(*shade(base, .8)); cr.fill()
    cr.rectangle(x + 10, y + 10, w - 20, h - 20); cr.set_source_rgba(*base); cr.fill()
    cr.move_to(x + 10, y + h - 10); cr.line_to(x + 10, y + 10); cr.line_to(x + w - 10, y + 10); cr.set_source_rgba(*shade(base, 1.35)); cr.set_line_width(3); cr.stroke()
    cr.move_to(x + w - 10, y + 10); cr.line_to(x + w - 10, y + h - 10); cr.line_to(x + 10, y + h - 10); cr.set_source_rgba(*shade(base, .6)); cr.stroke()

def frame_rect(cr, x, y, w, h, base, t=14):
    cr.rectangle(x - t, y - t, w + 2 * t, h + 2 * t); cr.rectangle(x, y, w, h); cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    cr.set_source_rgba(*base); cr.fill(); cr.set_fill_rule(cairo.FILL_RULE_WINDING)
    cr.rectangle(x - 2, y - 2, w + 4, h + 4); cr.set_source_rgba(*shade(base, .55)); cr.set_line_width(4); cr.stroke()

def bars(cr, x, y, w, h, nx, ny, base, t=8):
    for i in range(1, nx): cr.rectangle(x + w * i / nx - t / 2, y, t, h)
    for j in range(1, ny): cr.rectangle(x, y + h * j / ny - t / 2, w, t)
    cr.set_source_rgba(*base); cr.fill()

def lantern(cr, x, y):
    cr.move_to(x, y - 40); cr.line_to(x, y - 10); cr.set_source_rgba(.15, .12, .1, 1); cr.set_line_width(5); cr.stroke()
    cr.move_to(x - 22, y - 10); cr.line_to(x + 22, y - 10); cr.line_to(x + 16, y + 40); cr.line_to(x - 16, y + 40); cr.close_path(); cr.set_source_rgba(1, .85, .5, 1); cr.fill()
    cr.move_to(x - 22, y - 10); cr.line_to(x + 22, y - 10); cr.line_to(x + 16, y + 40); cr.line_to(x - 16, y + 40); cr.close_path(); cr.set_source_rgba(.12, .1, .08, 1); cr.set_line_width(4); cr.stroke()
    cr.move_to(x - 28, y - 10); cr.line_to(x, y - 30); cr.line_to(x + 28, y - 10); cr.close_path(); cr.fill()

def sign_text(im, box, text, sub=None, size=78, col=(226, 186, 108)):
    if FULL[0]: size = 100
    d = ImageDraw.Draw(im); x0, y0, x1, y1 = box; f = ImageFont.truetype(FONT, size)
    cy = (y0 + y1) / 2 - (16 if sub else 0)
    d.text(((x0 + x1) / 2 + 3, cy + 3), text, font=f, fill=(20, 20, 30, 160), anchor='mm')
    d.text(((x0 + x1) / 2, cy), text, font=f, fill=col, anchor='mm')
    if sub: d.text(((x0 + x1) / 2, y1 - 14), sub, font=ImageFont.truetype(FONT, 24), fill=col, anchor='mm')

WIDE_BARS = []
FULL = [False]


def front(variant, paint='#2C3566'):
    base = hexc(paint)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
    glass = []
    bricks(cr, 0, 130)
    cr.rectangle(0, 990, W, 90); cr.set_source_rgba(*hexc('#8E8A84')); cr.fill()           # pavement
    for x in range(0, W, 160): cr.move_to(x, 990); cr.line_to(x - 40, H); cr.set_source_rgba(.45, .44, .42, 1); cr.set_line_width(3); cr.stroke()
    FULL[0] = variant == 4
    # the whole front, painted
    cr.rectangle(40, 120, W - 80, 870); cr.set_source_rgba(*base); cr.fill()
    # cornice and fascia
    cr.rectangle(20, 110, W - 40, 34); cr.set_source_rgba(*shade(base, 1.25)); cr.fill()
    cr.rectangle(20, 144, W - 40, 10); cr.set_source_rgba(*shade(base, .55)); cr.fill()
    fx = (110, 170, W - 110, 280)
    panel(cr, fx[0], fx[1], fx[2] - fx[0], fx[3] - fx[1], shade(base, .92))
    cr.rectangle(30, 285, W - 60, 22); cr.set_source_rgba(*shade(base, 1.2)); cr.fill()
    cr.rectangle(30, 307, W - 60, 8); cr.set_source_rgba(*shade(base, .55)); cr.fill()
    # pilasters with capitals
    def pil(x, w=70):
        cr.rectangle(x, 315, w, 675); cr.set_source_rgba(*shade(base, 1.08)); cr.fill()
        cr.rectangle(x + 10, 360, w - 20, 560); cr.set_source_rgba(*shade(base, .85)); cr.set_line_width(3); cr.stroke()
        cr.rectangle(x - 8, 315, w + 16, 40); cr.set_source_rgba(*shade(base, 1.3)); cr.fill()
        cr.arc(x + w / 2, 335, 11, 0, 7); cr.set_source_rgba(*hexc('#D8B26A')); cr.fill()
        cr.rectangle(x - 8, 950, w + 16, 40); cr.set_source_rgba(*shade(base, 1.2)); cr.fill()
    arches = []
    if variant == 4:        # option 1, full screen: no bricks, no pavement
        cr.set_operator(cairo.OPERATOR_SOURCE); cr.rectangle(0, 0, W, H); cr.set_source_rgba(*base); cr.fill(); cr.set_operator(cairo.OPERATOR_OVER)
        cr.rectangle(0, 0, W, 26); cr.set_source_rgba(*shade(base, 1.25)); cr.fill()
        cr.rectangle(0, 26, W, 9); cr.set_source_rgba(*shade(base, .55)); cr.fill()
        fx = (70, 46, W - 70, 172); panel(cr, fx[0], fx[1], fx[2] - fx[0], fx[3] - fx[1], shade(base, .92))
        cr.rectangle(0, 178, W, 22); cr.set_source_rgba(*shade(base, 1.2)); cr.fill()
        cr.rectangle(0, 200, W, 8); cr.set_source_rgba(*shade(base, .55)); cr.fill()
        def pil4(x, w=86):
            cr.rectangle(x, 208, w, H - 208); cr.set_source_rgba(*shade(base, 1.08)); cr.fill()
            cr.rectangle(x + 12, 270, w - 24, 740); cr.set_source_rgba(*shade(base, .85)); cr.set_line_width(3); cr.stroke()
            cr.rectangle(x - 8, 208, w + 16, 44); cr.set_source_rgba(*shade(base, 1.3)); cr.fill()
            cr.arc(x + w / 2, 230, 12, 0, 7); cr.set_source_rgba(*hexc('#D8B26A')); cr.fill()
            cr.rectangle(x - 8, H - 40, w + 16, 40); cr.set_source_rgba(*shade(base, 1.2)); cr.fill()
        pil4(18); pil4(1412); pil4(W - 104)
        win = (150, 262, 1222, 640); door = (1540, 262, 240, 500)
        frame_rect(cr, *win, shade(base, 1.05), 16); glass += [win]
        WIDE_BARS.extend([(452, 262, 12, 640), (1070, 262, 12, 640)])
        panel(cr, 140, 926, 1242, 140, base); panel(cr, 150, 936, 600, 120, shade(base, .95)); panel(cr, 772, 936, 600, 120, shade(base, .95))
        frame_rect(cr, *door, shade(base, 1.05), 14); glass += [door]
        panel(cr, 1528, 790, 264, 270, base)
        cr.rectangle(1745, 520, 12, 66); cr.set_source_rgba(*hexc('#D8B26A')); cr.fill()
        cr.rectangle(1605, 880, 114, 24); cr.fill()
        signbox = fx; name, sub = 'Daftari Books', 'study  \u00b7  read  \u00b7  rest'
        lantern(cr, 150, 92); lantern(cr, W - 150, 92)
    elif variant == 1:        # one wide window, door on the right
        win = (180, 345, 1230, 505); door = (1500, 340, 270, 410)
        pil(70); pil(1420); pil(W - 140)
        frame_rect(cr, *win, shade(base, 1.05), 16)
        glass += [win]
        WIDE_BARS.extend([(470, 345, 12, 505), (1110, 345, 12, 505)])
        panel(cr, 170, 860, 1250, 120, base); panel(cr, 180, 870, 600, 100, shade(base, .95)); panel(cr, 820, 870, 590, 100, shade(base, .95))
        frame_rect(cr, *door, shade(base, 1.05), 14); glass += [door]
        panel(cr, 1500, 760, 270, 220, base)
        cr.rectangle(1730, 600, 12, 60); cr.set_source_rgba(*hexc('#D8B26A')); cr.fill()
        cr.rectangle(1580, 830, 110, 22); cr.fill()
        signbox = fx; name, sub = 'Daftari Books', 'study  \u00b7  read  \u00b7  rest'
        lantern(cr, 150, 190); lantern(cr, W - 150, 190)
    elif variant == 2:      # two windows, a double door in the middle
        pil(70); pil(W - 140); pil(820); pil(1030)
        left = (170, 380, 600, 470); right = (1150, 380, 600, 470); door = (900, 360, 120, 600)
        for w_ in (left, right):
            glass.append((w_[0], w_[1] - 70, w_[2], 60, (4, 1, base, 8)))
            frame_rect(cr, *w_, shade(base, 1.05), 16); glass.append(w_ + (2, 1, shade(base, 1.05), 10))
            panel(cr, w_[0] - 10, 860, w_[2] + 20, 120, base)
        for dx in (0, 1):
            dd = (900 + dx * 0, 360, 120, 600)
        cr.rectangle(895, 340, 130, 650); cr.set_source_rgba(*shade(base, .9)); cr.fill()
        dl = (905, 360, 52, 380); dr = (963, 360, 52, 380)
        for g_ in (dl, dr): frame_rect(cr, *g_, shade(base, 1.05), 8); glass.append(g_)
        panel(cr, 900, 760, 120, 220, base)
        signbox = fx; name, sub = 'Sabri\u2019s Bookshop', 'books  \u00b7  tea  \u00b7  quiet corners'
        lantern(cr, 150, 190); lantern(cr, W - 150, 190)
    else:                   # arched panes, planters and a hanging sign
        pil(70); pil(1420); pil(W - 140)
        win = (180, 400, 1230, 450); door = (1500, 360, 270, 400)
        frame_rect(cr, *win, shade(base, 1.05), 16); glass.append(win + (4, 1, shade(base, 1.05), 12))
        arches = []
        for i in range(4):
            x0 = win[0] + i * win[2] / 4; w4 = win[2] / 4
            cr.move_to(x0, win[1]); cr.line_to(x0, win[1] + 60); cr.curve_to(x0, win[1] + 10, x0 + w4, win[1] + 10, x0 + w4, win[1] + 60); cr.line_to(x0 + w4, win[1]); cr.close_path()
            arches.append(cr.copy_path()); cr.new_path()
        panel(cr, 170, 870, 1250, 110, base)
        frame_rect(cr, *door, shade(base, 1.05), 14); glass.append(door)
        cr.move_to(1500, 360); cr.line_to(1500, 420); cr.curve_to(1500, 360, 1770, 360, 1770, 420); cr.line_to(1770, 360); cr.close_path(); arches.append(cr.copy_path()); cr.new_path()
        panel(cr, 1500, 760, 270, 220, base)
        cr.rectangle(1730, 590, 12, 60); cr.set_source_rgba(*hexc('#D8B26A')); cr.fill()
        signbox = fx; name, sub = 'The Little Book Room', 'est. 2026'
        lantern(cr, 150, 190); lantern(cr, W - 150, 190)
    cr.set_operator(cairo.OPERATOR_CLEAR)
    for (x, y, w_, h_, *_) in glass: cr.rectangle(x, y, w_, h_); cr.fill()
    cr.set_operator(cairo.OPERATOR_OVER)
    for g_ in glass:
        if len(g_) > 4: bars(cr, *g_[:4], *(g_[4] if isinstance(g_[4], tuple) else g_[4:]))
    for (x, y, w_, h_) in WIDE_BARS:
        cr.rectangle(x, y, w_, h_); cr.set_source_rgba(*shade(base, 1.05)); cr.fill()
    WIDE_BARS.clear()
    for p in (arches if variant == 3 else []):
        cr.append_path(p); cr.set_source_rgba(*shade(base, 1.05)); cr.fill()
    img = to_img(surf)
    sign_text(img, signbox, name, sub)
    if variant == 2:                                     # gold lettering on the windows
        d = ImageDraw.Draw(img); f = ImageFont.truetype(FONT, 40)
        d.text((470, 408), 'new & used books', font=f, fill=(226, 186, 108, 230), anchor='mm'); d.text((1450, 408), 'reading room', font=f, fill=(226, 186, 108, 230), anchor='mm')
    if variant == 3:                                     # a hanging blade sign
        d = ImageDraw.Draw(img)
        d.line((1800, 345, 1900, 345), fill=(30, 26, 22), width=8)
        d.rounded_rectangle((1815, 360, 1895, 470), 10, fill=tuple(int(v * 255) for v in base[:3]), outline=(216, 178, 106), width=4)
        d.rectangle((1835, 385, 1875, 445), outline=(216, 178, 106), width=4); d.line((1855, 385, 1855, 445), fill=(216, 178, 106), width=3)
        for x, y in ((150, 905), (1450, 905)):           # planters with little round trees
            d.rectangle((x - 50, y, x + 50, y + 80), fill=(24, 24, 30)); d.line((x, y, x, y - 70), fill=(60, 40, 25), width=8)
            d.ellipse((x - 60, y - 170, x + 60, y - 50), fill=(60, 92, 52))
    return img

def bar_mask(img, glass, base):
    """pixels inside glass rects that are painted (mullions): keep them"""
    a = np.array(img).astype(int)
    col = np.array([int(v * 255) for v in shade(base, 1.05)[:3]])
    near = np.abs(a[..., :3] - col).sum(-1) < 30
    return near & (a[..., 3] > 200)

def finish(inside, fr, snow=True, seed=1):
    im = inside.copy()
    # warm light spilling onto the pavement
    spill = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if not FULL[0]: ImageDraw.Draw(spill).polygon([(200, 990), (1400, 990), (1500, H), (100, H)], fill=(255, 190, 110, 70))
    im.alpha_composite(fr)
    im.alpha_composite(spill.filter(ImageFilter.GaussianBlur(30)))
    # reflections on the glass
    ref = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ref)
    for x0, w_ in ((560, 110), (700, 30), (1480, 90), (1700, 40)):
        d.polygon([(x0, 250), (x0 + w_, 250), (x0 + w_ - 260, 990), (x0 - 260, 990)], fill=(255, 255, 255, 18))
    alpha_glass = Image.fromarray(((np.array(fr.getchannel('A')) == 0) * 255).astype(np.uint8))
    ref.putalpha(Image.fromarray(np.minimum(np.array(ref.getchannel('A')), np.array(alpha_glass))))
    im.alpha_composite(ref)
    # glow around lanterns
    gl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(gl)
    for x in (150, W - 150): g.ellipse((x - 130, (0 if FULL[0] else 90), x + 130, (230 if FULL[0] else 330)), fill=(255, 200, 120, 55))
    im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(50)))
    if snow:
        r = random.Random(seed); d = ImageDraw.Draw(im)
        for _ in range(260):
            x, y, s = r.uniform(0, W), r.uniform(0, H), r.uniform(2, 5.5)
            d.ellipse((x - s, y - s, x + s, y + s), fill=(255, 255, 255, int(r.uniform(150, 240))))
    return im.convert('RGB')



def finish_layers(fr):
    """the glass reflections and the lantern glow as one see-through layer"""
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ref = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ref)
    for x0, w_ in ((560, 110), (700, 30), (1480, 90), (1700, 40)):
        d.polygon([(x0, 250), (x0 + w_, 250), (x0 + w_ - 260, 990), (x0 - 260, 990)], fill=(255, 255, 255, 18))
    glass = Image.fromarray(((np.array(fr.getchannel('A')) == 0) * 255).astype(np.uint8))
    ref.putalpha(Image.fromarray(np.minimum(np.array(ref.getchannel('A')), np.array(glass))))
    lay.alpha_composite(ref)
    gl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(gl)
    for x in (150, W - 150): g.ellipse((x - 130, 0, x + 130, 230), fill=(255, 200, 120, 55))
    lay.alpha_composite(gl.filter(ImageFilter.GaussianBlur(50)))
    return lay
