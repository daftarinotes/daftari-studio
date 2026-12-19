"""The cozy corner room, moving: the fire flickers and crackles with little sparks, snow falls outside the window,
the firelight breathes on the walls, the cat breathes, and the hedgehog reads and turns a page now and then.
Everything moves slowly and calmly. Writes a short preview mp4 with the fireplace sound."""
import sys, math, random, subprocess, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter
sys.path.insert(0, '/tmp/fcv'); sys.path.insert(0, '/tmp/sh'); sys.path.insert(0, '/home/claude/daftari-studio/studio')
import room3 as RM, room as R
from short import f, NUM, TXT
from sofa_cut import cutout

W, H, FPS = 1920, 1080, 30
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 20
OUT = sys.argv[2] if len(sys.argv) > 2 else '/tmp/anim/cozy-corner-preview.mp4'
A = '/tmp/anim/'

# ---- 1. the fireplace art without its painted flames (the moving fire replaces them)
art = Image.open('/tmp/fcv/fire2_cream.png').convert('RGBA')
DARK = art.getpixel((597 + 220, 370 + 200))[:3]
ImageDraw.Draw(art).rectangle((597 + 195, 370 + 88, 597 + 512, 370 + 412), fill=DARK + (255,))
art.save(A + 'fire_noflame.png')

# ---- 2. the still background (no cat, no hedgehog, no snowflakes), plus a copy with a pink sky to find the glass
def bg(sky_key):
    RM.ANIM.clear(); RM.EXPORT.clear()
    RM.ANIM.update(pre=True, skip_sprites=True, no_flakes=True, sky_key=sky_key)
    return np.array(RM.build(paper='green-plaid', cabin=True, fire_png=A + 'fire_noflame.png', out='/dev/null'))
if not os.path.exists(A + 'bg.png'):
    key = bg(True); base = bg(False)
    glass = (np.abs(key.astype(int) - base.astype(int)).sum(-1) > 30).astype(np.uint8) * 255
    Image.fromarray(base).save(A + 'bg.png'); Image.fromarray(glass).save(A + 'glass.png')
    import pickle; pickle.dump({'fronts': RM.EXPORT['fronts'], 'cat': RM.EXPORT['cat'], 'hog': RM.EXPORT['hog']}, open(A + 'export.pkl', 'wb'))
import pickle
EX = pickle.load(open(A + 'export.pkl', 'rb'))
BASE = np.array(Image.open(A + 'bg.png').convert('RGB'))
GLASS = np.array(Image.open(A + 'glass.png'))
gy, gx = np.where(GLASS > 0); GB = (gx.min(), gy.min(), gx.max() + 1, gy.max() + 1)

# ---- 3. the fire, drawn in the fireplace art's own coordinates, then bent onto the fireplace front
crop, quad = [c for c in EX['fronts'] if c[0] == (597, 370, 1321, 800)][0]
FW, FH = crop[2] - crop[0], crop[3] - crop[1]
qx = [p[0] for p in quad]; qy = [p[1] for p in quad]
QB = (int(min(qx)) - 2, int(min(qy)) - 2, int(max(qx)) + 3, int(max(qy)) + 3)
MF = cv2.getPerspectiveTransform(np.float32([(0, 0), (FW, 0), (FW, FH), (0, FH)]), np.float32([(x - QB[0], y - QB[1]) for x, y in quad]))
SS = 2                                          # fire is drawn at 2x then scaled down, so edges stay smooth
FX0, FBASE = 365, 392
# (colour, half width, height, x offset, phase) for each tongue, back to front, like the painted fire
TONGUES = [((0xE2, 0x55, 0x2D), 52, 200, -62, .3), ((0xE2, 0x55, 0x2D), 70, 250, 0, 1.7), ((0xE2, 0x55, 0x2D), 52, 185, 66, 2.9),
           ((0xF0, 0x96, 0x32), 44, 150, -38, 4.1), ((0xF0, 0x96, 0x32), 56, 190, 14, 5.3), ((0xF0, 0x96, 0x32), 40, 130, 52, .9),
           ((0xFA, 0xC8, 0x64), 40, 125, -6, 2.2), ((0xFA, 0xC8, 0x64), 30, 90, 30, 3.6),
           ((0xFF, 0xF0, 0xD7), 22, 62, 2, 4.8)]
rnd = random.Random(3)
sparks = []                                    # (x, y, vx, vy, born, life, size)
next_pop = 2.0
INK = (0x2A, 0x1F, 0x1B, 255)

def tongue_pts(cx, base, w, h, sway):
    pts = []
    for i in range(73):
        th = 2 * math.pi * i / 72
        up = (1 + math.cos(th)) / 2                            # 1 at the tip, 0 at the round bottom
        x = cx + w * math.sin(th) * abs(math.sin(th / 2)) ** 1.6 + sway * up * up
        pts.append((x * SS, (base - h * up) * SS))
    return pts

def tongue(L, cx, base, w, h, sway, col):
    """One flame tongue with a soft lit side and a darker side, so it reads round instead of flat."""
    d = ImageDraw.Draw(L)
    d.polygon(tongue_pts(cx, base, w, h, sway), fill=tuple(int(c * .8) for c in col) + (255,))          # shadow side
    d.polygon(tongue_pts(cx - w * .16, base, w * .78, h * .97, sway), fill=col + (255,))                  # main body
    hi = (min(255, col[0] + 12), min(255, col[1] + 38), col[2])
    d.polygon(tongue_pts(cx - w * .32, base - h * .04, w * .34, h * .72, sway * .9), fill=hi + (255,))     # light catching the near side

def firebox():
    """The inside of the fireplace: a back wall, two side walls in perspective and a floor of ash."""
    L = Image.new('RGBA', (FW * SS, FH * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    ox0, ox1, oy0, oy1 = 195, 512, 88, 412                  # the opening
    bx0, bx1, by0, by1 = 250, 458, 118, 372                 # the back wall, smaller and higher (further away)
    S2 = lambda pts: [(x * SS, y * SS) for x, y in pts]
    d.polygon(S2([(ox0, oy0), (bx0, by0), (bx0, by1), (ox0, oy1)]), fill=(0x4E, 0x33, 0x29, 255))     # left side wall (lit)
    d.polygon(S2([(ox1, oy0), (bx1, by0), (bx1, by1), (ox1, oy1)]), fill=(0x3C, 0x28, 0x21, 255))     # right side wall
    d.polygon(S2([(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)]), fill=(0x30, 0x22, 0x1D, 255))     # back wall
    for k in range(1, 9):                                    # bricks on the back wall
        y = by0 + (by1 - by0) * k / 9; d.line(S2([(bx0, y), (bx1, y)]), fill=(0x26, 0x1A, 0x16, 255), width=2 * SS)
        for j in range(5):
            x = bx0 + (bx1 - bx0) * (j + .5 * (k % 2)) / 5; d.line(S2([(x, y), (x, y - (by1 - by0) / 9)]), fill=(0x26, 0x1A, 0x16, 255), width=2 * SS)
    for k in range(1, 8):                                    # brick lines on the side walls follow the perspective
        u = k / 8
        d.line(S2([(ox0, oy0 + (oy1 - oy0) * u), (bx0, by0 + (by1 - by0) * u)]), fill=(0x3A, 0x26, 0x1F, 255), width=2 * SS)
        d.line(S2([(ox1, oy0 + (oy1 - oy0) * u), (bx1, by0 + (by1 - by0) * u)]), fill=(0x2C, 0x1D, 0x18, 255), width=2 * SS)
    d.polygon(S2([(ox0, oy1), (bx0, by1), (bx1, by1), (ox1, oy1)]), fill=(0x6A, 0x3E, 0x2A, 255))     # floor
    return L
FIREBOX = None
GLOWB = None

def logs(d, which):
    for (x0, y0, x1, y1) in [((282, 380, 458, 374),), ((244, 410, 482, 400),)][which]:
        ang = math.atan2(y1 - y0, x1 - x0); nx, ny = -math.sin(ang) * 19, math.cos(ang) * 19
        poly = [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]
        d.polygon([(x * SS, y * SS) for x, y in poly], fill=(0x9A, 0x4E, 0x22, 255))
        sh = [(x0 - nx * .15, y0 - ny * .15), (x1 - nx * .15, y1 - ny * .15), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]
        d.polygon([(x * SS, y * SS) for x, y in sh], fill=(0x6E, 0x34, 0x16, 255))                  # underside in shadow
        hl = [(x0 + nx * .55, y0 + ny * .55), (x1 + nx * .55, y1 + ny * .55), (x1 + nx * .95, y1 + ny * .95), (x0 + nx * .95, y0 + ny * .95)]
        d.polygon([(x * SS, y * SS) for x, y in hl], fill=(0xE0, 0x7A, 0x3A, 255))                  # glowing top lit by the flames
        d.polygon([(x * SS, y * SS) for x, y in poly], outline=INK, width=3 * SS)
        for k in (-.4, .35):                                    # bark lines
            d.line([((x0 + nx * k + (x1 - x0) * .08) * SS, (y0 + ny * k + (y1 - y0) * .08) * SS), ((x1 + nx * k - (x1 - x0) * .12) * SS, (y1 + ny * k - (y1 - y0) * .12) * SS)], fill=(0x74, 0x36, 0x16, 255), width=3 * SS)
        ex, ey = x1, y1                                         # the cut end
        d.ellipse(((ex - 12) * SS, (ey - 19) * SS, (ex + 12) * SS, (ey + 19) * SS), fill=(0xE8, 0xA8, 0x62, 255), outline=INK, width=3 * SS)
        d.ellipse(((ex - 7) * SS, (ey - 10) * SS, (ex + 7) * SS, (ey + 10) * SS), outline=(0xC0, 0x76, 0x38, 255), width=2 * SS)

def fire_layer(t):
    global next_pop
    global GLOWB, FIREBOX
    if FIREBOX is None: FIREBOX = firebox()
    L = FIREBOX.copy()
    if GLOWB is None:                                        # warm light the fire throws on the inside walls
        g = Image.new('L', L.size, 0); ImageDraw.Draw(g).ellipse(((FX0 - 190) * SS, (FBASE - 260) * SS, (FX0 + 190) * SS, (FBASE + 40) * SS), fill=255)
        GLOWB = g.filter(ImageFilter.GaussianBlur(60 * SS))
    fl = .75 + .15 * math.sin(2 * math.pi * .8 * t) + .1 * math.sin(2 * math.pi * 1.9 * t + 1)
    gl = Image.new('RGBA', L.size, (0xFF, 0x8A, 0x2E, 0)); gl.putalpha(ImageChops.multiply(GLOWB.point(lambda q: int(q * .55 * fl)), FIREBOX.getchannel('A')))
    L.alpha_composite(gl); d = ImageDraw.Draw(L)
    logs(d, 0)
    for (col, w, h, ox, ph) in TONGUES:
        n = 1 + .11 * math.sin(2 * math.pi * .8 * t + ph) + .07 * math.sin(2 * math.pi * 1.5 * t + ph * 2.3) + .04 * math.sin(2 * math.pi * 2.6 * t + ph * .7)
        sway = 9 * math.sin(2 * math.pi * .5 * t + ph) + 4 * math.sin(2 * math.pi * 1.2 * t + ph)
        tongue(L, FX0 + ox + 2 * math.sin(2 * math.pi * .7 * t + ph), FBASE, w * (1 + .04 * math.sin(2 * math.pi * 1.1 * t + ph)), h * n, sway, col)
    d = ImageDraw.Draw(L)
    logs(d, 1)
    # rising embers and the odd crackle pop
    if rnd.random() < 2.2 / FPS:
        sparks.append((FX0 + rnd.uniform(-60, 60), FBASE - rnd.uniform(100, 180), rnd.uniform(-8, 8), -rnd.uniform(25, 45), t, rnd.uniform(1.8, 3.2), rnd.uniform(2.5, 4)))
    if t >= next_pop:
        px, py = FX0 + rnd.uniform(-50, 50), FBASE - rnd.uniform(40, 110)
        for _ in range(rnd.randint(4, 7)):
            a = rnd.uniform(-math.pi * .9, -math.pi * .1); sp = rnd.uniform(60, 130)
            sparks.append((px, py, sp * math.cos(a), sp * math.sin(a), t, rnd.uniform(.5, .9), rnd.uniform(2, 3.5)))
        next_pop = t + rnd.uniform(2.5, 5.5)
    SP = Image.new('RGBA', L.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(SP)
    keep = []
    for (x, y, vx, vy, b, life, sz) in sparks:
        age = t - b
        if age > life: continue
        keep.append((x, y, vx, vy, b, life, sz))
        xx = x + vx * age + 6 * math.sin(age * 3 + b); yy = y + vy * age + 18 * age * age * (1 if life < 1 else -.3)
        if yy < 95: continue
        a = int(255 * (1 - age / life) ** .8)
        ds.ellipse(((xx - sz) * SS, (yy - sz) * SS, (xx + sz) * SS, (yy + sz) * SS), fill=(0xFF, 0xC8, 0x5A, a))
    sparks[:] = keep
    L.alpha_composite(SP)
    return np.array(L.resize((FW, FH), Image.BILINEAR))

def blend_rgba(img, rgba, x0, y0):
    h, w = rgba.shape[:2]
    x1, y1 = max(0, x0), max(0, y0); x2, y2 = min(W, x0 + w), min(H, y0 + h)
    if x2 <= x1 or y2 <= y1: return
    s = rgba[y1 - y0:y2 - y0, x1 - x0:x2 - x0]
    a = s[..., 3:4].astype(np.uint16)
    dst = img[y1:y2, x1:x2]
    dst[:] = ((s[..., :3].astype(np.uint16) * a + dst.astype(np.uint16) * (255 - a)) // 255).astype(np.uint8)

# ---- 4. snow
flakes = [(rnd.uniform(GB[0], GB[2]), rnd.uniform(0, 1), rnd.uniform(22, 55), rnd.uniform(1.4, 3.6), rnd.uniform(6, 18), rnd.uniform(.2, .6), rnd.uniform(0, 6)) for _ in range(190)]
def snow(img, t):
    x0, y0, x1, y1 = GB
    L = Image.new('L', (x1 - x0, y1 - y0), 0); d = ImageDraw.Draw(L)
    span = y1 - y0 + 20
    for (fx, fy, sp, sz, amp, fr, ph) in flakes:
        y = (fy * span + sp * t) % span - 10
        x = fx - x0 + amp * math.sin(2 * math.pi * fr * t + ph)
        r = sz * (.8 + .2 * (sp - 22) / 33)
        d.ellipse((x - r, y - r, x + r, y + r), fill=int(170 + 85 * (sz - 1.4) / 2.2))
    m = (np.array(L).astype(np.uint16) * GLASS[y0:y1, x0:x1] // 255)[..., None]
    reg = img[y0:y1, x0:x1]
    reg[:] = ((np.array((0xF4, 0xF6, 0xFB), np.uint16) * m + reg.astype(np.uint16) * (255 - m)) // 255).astype(np.uint8)

# ---- 5. firelight that gently breathes on the walls
fx, fy = RM.P(.3, 1.4, .55)
gm = np.array(R.blurmask(lambda dd, s: dd.ellipse(((fx - 650) / s, (fy - 520) / s, (fx + 650) / s, (fy + 420) / s), fill=255), 40, .42)).astype(np.float32) / 255
def glow(img, a):
    lit = 255 - (255 - img.astype(np.float32)) * (255 - np.array((0xF5, 0x9A, 0x2E), np.float32)) / 255
    return np.clip(img + (lit - img) * (gm[..., None] * a), 0, 255).astype(np.uint8)

# ---- 6. the cat and the hedgehog
cat_img, cat_pos = EX['cat']; cat_np = np.array(cat_img)
chair = Image.open('/tmp/sofa/L_chair_olive.png'); S_ = 2.8
hog_cut = cutout('write2', S_)
HB = (215, 137, 873, 957); hx, hy, hh = EX['hog']; HS = hh / (HB[3] - HB[1])
fronts = [Image.open(A + f'front_{i:02d}.png') for i in range(38)]
FLIPS = [8.0, 18.0, 28.0, 38.0, 48.0]          # a page turns every 10 seconds

def hog_frame(t):
    c = Image.new('RGBA', chair.size, (0, 0, 0, 0)); c.alpha_composite(chair)
    ang = 1.1 * math.sin(2 * math.pi * t / 5.0)            # her head follows the lines slowly
    bob = 2.0 * math.sin(2 * math.pi * t / 4.2)             # breathing
    for fl in FLIPS:                                        # a small nod as she turns the page
        if fl - .3 < t < fl + 1.5: ang += -2.2 * math.sin(math.pi * (t - fl + .3) / 1.8)
    hc = hog_cut.rotate(ang, resample=Image.BICUBIC, center=(hog_cut.width * .55, hog_cut.height * .78))
    c.alpha_composite(hc, (round(380 - 175 * S_ + 130), round(360 - 60 * S_ - 60 + bob)))
    k = 0
    for fl in FLIPS:
        if fl <= t < fl + 1.2: k = 1 + int((t - fl) / 1.2 * 36)
    c.alpha_composite(fronts[min(k, 37)])
    c = c.crop(HB).resize((round((HB[2] - HB[0]) * HS), hh), Image.BILINEAR)
    return np.array(c)

CS = 340 / (1296 - 566); CB = (540, 490, 1310, 870)
CAT_POS = (round(cat_pos[0] + (CB[0] - 566) * CS), round(cat_pos[1] + (CB[1] - 511) * CS))
_cat_cache = {}
def cat_frame(t):
    i = int(round(t * FPS)) % 240                 # the 3D cat loops every 8 s: breathing, tail sway, a dreaming paw kick
    if i not in _cat_cache:
        im = Image.open(A + 'cat/c_%03d.png' % i).crop(CB)
        _cat_cache[i] = np.array(im.resize((round(im.width * CS), round(im.height * CS)), Image.LANCZOS))
    return _cat_cache[i], CAT_POS

# ---- 7. vignette and timer
v = np.array(R.blurmask(lambda dd, s: dd.ellipse((-200 / s, -160 / s, (W + 200) / s, (H + 160) / s), fill=255), 16, 1, 8)).astype(np.float32)
VIG = ((130 + v * 125 / 255) / 255)[..., None]
TC, TR = (345, 225), 150
ts = np.array(R.blurmask(lambda dd, s: dd.ellipse(((TC[0] - TR + 8) / s, (TC[1] - TR + 14) / s, (TC[0] + TR + 8) / s, (TC[1] + TR + 14) / s), fill=255), 6, .5)).astype(np.float32)[..., None] / 255
FNUM, FTXT = f(NUM, 80), f(TXT, 40)
START = 49 * 60 + 51
def timer(img, t):
    rem = START - int(t); x0, y0 = TC[0] - TR - 4, TC[1] - TR - 4
    reg = Image.fromarray(img[y0:y0 + 2 * TR + 8, x0:x0 + 2 * TR + 8]); d = ImageDraw.Draw(reg)
    cx, cy = TR + 4, TR + 4
    d.ellipse((cx - TR, cy - TR, cx + TR, cy + TR), fill=(0x26, 0x1C, 0x22))
    sweep = 360 * (3000 - (START - t)) / 3000
    d.arc((cx - TR + 4, cy - TR + 4, cx + TR - 4, cy + TR - 4), -90, -90 + max(1, 360 - sweep), fill=(0xF3, 0xC9, 0x6B), width=14)
    d.text((cx, cy - 14), '%02d:%02d' % (rem // 60, rem % 60), font=FNUM, fill=(0xFB, 0xF1, 0xEC), anchor='mm')
    d.text((cx, cy + 62), 'focus', font=FTXT, fill=(0xFB, 0xF1, 0xEC), anchor='mm')
    img[y0:y0 + 2 * TR + 8, x0:x0 + 2 * TR + 8] = np.array(reg)

def frame(t):
    img = BASE.copy()
    fl = cv2.warpPerspective(fire_layer(t), MF, (QB[2] - QB[0], QB[3] - QB[1]), flags=cv2.INTER_LINEAR)
    blend_rgba(img, fl, QB[0], QB[1])
    snow(img, t)
    a = .16 * math.sin(2 * math.pi * .45 * t) + .08 * math.sin(2 * math.pi * 1.1 * t + 1) + .05 * math.sin(2 * math.pi * 2.3 * t + 2)
    img = glow(img, a)
    ci, cp = cat_frame(t); blend_rgba(img, ci, *cp)
    blend_rgba(img, hog_frame(t), hx, hy)
    img = (img.astype(np.float32) * VIG).astype(np.uint8)
    img = (img.astype(np.float32) * (1 - ts * .5) + np.array((10, 6, 4), np.float32) * ts * .5).astype(np.uint8)
    timer(img, t)
    return img

if __name__ == '__main__':
    if '--still' in sys.argv:
        for t in (0, 8.5, 9.0):
            Image.fromarray(frame(t)).save(A + 'still_%04.1f.jpg' % t, quality=90)
        sys.exit()
    tmp = OUT + '.part.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-ss', '30', '-t', str(DUR), '-i', '/home/claude/daftari-studio/studio/assets/sound/fireplace.m4a',
                          '-af', f'afade=t=in:d=1.5,afade=t=out:st={DUR - 1.5}:d=1.5', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                          '-c:a', 'aac', '-b:a', '160k', '-shortest', tmp], stdin=subprocess.PIPE)
    n = int(DUR * FPS)
    for i in range(n):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait()
    if p.returncode == 0: os.replace(tmp, OUT)
    print('done', OUT)
