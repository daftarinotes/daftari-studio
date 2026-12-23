"""The cozy corner, moving. Everything repeats every LOOP seconds so the loop video can play on and on:
the fire flickers (calm), embers drift up and a few sparks pop now and then, snow falls outside the window,
the firelight breathes on the walls, the cat sleeps (breathing, tail sway), and the hedgehog reads and turns
a page every 10 seconds. The timer is drawn separately, once a second (timer_layer).

Optional window frame: the whole room sits inside a wooden picture window on a colour, a plaid/photo look,
or the cabin's outside plank wall ('planks').
"""
import base64, colorsys, json, math, random
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageChops, ImageFilter, ImageEnhance, ImageFont

from cozy import scene as SC

STUDIO = SC.STUDIO
W, H = 1920, 1080
LOOP = 40                                   # seconds; the cat (8 s), page turns (10 s) and head (5 s) all fit
INK = (0x2A, 0x1F, 0x1B, 255)
FONT_NUM = str(STUDIO / 'assets/fonts/Inter-Bold.otf')
FONT_TXT = str(STUDIO / 'assets/fonts/ZenKakuGothicNew-Bold.ttf')
TC, TR = (345, 225), 150                    # the timer on the wall above the mantle (full screen)


CHAIRS = {   # armchair colours (corner looks with _chair<name>): seat, shade side, legs
    'leather': ('#7A4A2C', '#5E3820', '#4A3020'), 'oxblood': ('#6E2A2C', '#561E22', '#4A3020'),
    'mustard': ('#B8892E', '#97701F', '#6A4A2A'), 'linen': ('#D6C8AC', '#BCAD90', '#6A4A2A'),
    'navy': ('#2F3E56', '#243046', '#6A4A2A'), 'sage': ('#8A9A78', '#748463', '#6A4A2A')}


def CHQ():
    import os, json, urllib.parse
    name = os.environ.get('DS_CHAIR', ''); vic = name.startswith('victorian')
    c = CHAIRS.get(name[len('victorian'):] if vic else name)
    q = '&chair=victorian' if vic else ''
    fab = os.environ.get('DS_FABRIC', '')
    if vic and fab: q += '&fabric=' + fab
    return q + (('#' + urllib.parse.quote(json.dumps({'chair': c[0], 'chair2': c[1], 'leg': c[2]}))) if c else '')


SHQ = ('&shawl=' + __import__('os').environ['DS_SHAWL']) if __import__('os').environ.get('DS_SHAWL') else ''


def per(k):
    """A frequency that fits the loop exactly (k whole waves per loop)."""
    return 2 * math.pi * k / LOOP


# ---------------------------------------------------------------- 3D pieces (rendered once per build)
def render_3d(tmp, fps):
    """The armchair, the book layer (one picture per step of a page turn) and the sleeping cat (8 s loop)."""
    from playwright.sync_api import sync_playwright
    web = STUDIO / 'web'
    out = {'fronts': [], 'cats': []}
    nflip = round(1.2 * fps) + 1
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--allow-file-access-from-files'])
        p = b.new_page(viewport={'width': 1080, 'height': 1080})
        def grab(name):
            url = p.evaluate("document.getElementById('view').toDataURL('image/png')")
            (tmp / name).write_bytes(base64.b64decode(url.split(',')[1])); return tmp / name
        p.goto((web / 'hog3d.html').as_uri() + '?yaw=-0.7&layer=chair' + SHQ + CHQ()); p.wait_for_function('window.chairReady !== false', timeout=20000); p.wait_for_timeout(600)
        p.evaluate('draw(0)'); out['chair'] = grab('chair.png')
        p.goto((web / 'hog3d.html').as_uri() + '?yaw=-0.7&layer=front' + SHQ + CHQ()); p.wait_for_function('window.chairReady !== false', timeout=20000); p.wait_for_timeout(600)
        for i in range(nflip):
            p.evaluate(f'draw({5 + 1.2 * i / (nflip - 1)})'); out['fronts'].append(grab(f'front_{i:02d}.png'))
        p.set_viewport_size({'width': 1920, 'height': 1080})
        p.goto((web / 'hearth3d.html').as_uri() + '?none&cat=ginger&nokick'); p.wait_for_timeout(600)
        for i in range(8 * fps):
            url = p.evaluate(f'()=>{{draw({i / fps});return document.querySelector("canvas").toDataURL("image/png")}}')
            (tmp / f'cat_{i:03d}.png').write_bytes(base64.b64decode(url.split(',')[1])); out['cats'].append(tmp / f'cat_{i:03d}.png')
        b.close()
    return out


def hog_cutout(s):
    """Soaad's hedgehog from her app's writing picture, lifted off the desk (same cut as sofa_cut.py)."""
    KEEP = [(100, 0), (275, 0), (275, 228), (245, 228), (213, 212), (205, 188), (175, 178), (140, 171), (100, 166)]
    CUP = [(144, 148), (174, 148), (174, 176), (144, 176)]
    im = Image.open(STUDIO / 'assets/cozy/write2.png').convert('RGBA')
    m = Image.new('L', im.size, 0); d = ImageDraw.Draw(m); d.polygon(KEEP, fill=255); d.polygon(CUP, fill=0)
    m = m.filter(ImageFilter.GaussianBlur(.6))
    im.putalpha(Image.composite(im.getchannel('A'), Image.new('L', im.size, 0), m))
    return im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)


def blend_rgba(img, rgba, x0, y0):
    h, w = rgba.shape[:2]
    x1, y1 = max(0, x0), max(0, y0); x2, y2 = min(img.shape[1], x0 + w), min(img.shape[0], y0 + h)
    if x2 <= x1 or y2 <= y1: return
    s = rgba[y1 - y0:y2 - y0, x1 - x0:x2 - x0]
    a = s[..., 3:4].astype(np.uint16)
    dst = img[y1:y2, x1:x2]
    dst[:] = ((s[..., :3].astype(np.uint16) * a + dst.astype(np.uint16) * (255 - a)) // 255).astype(np.uint8)


# ---------------------------------------------------------------- the frame around the room (optional)
class Frame:
    """left=True: a smaller window on the left and the timer outside it on the right (like the Photo cabin's
    window only). Otherwise the window is centred and the timer stays on the wall inside the room."""
    def __init__(self, bg_name, left=False):
        self.on = bool(bg_name); self.left = left; self.panel = left in ('panel', 'panel_right'); self.pright = left == 'panel_right'
        if not self.on:
            return
        if self.panel:                       # the room fills the right 3/4, the timer has the left 1/4 to itself
            self.PW = W // 4
            self.cx0 = 170                   # which part of the room shows (keeps the fireplace and the chair)
            self.bg = self.background(bg_name)
            sh = np.zeros((H, 40), np.float32)
            for i in range(40): sh[:, i] = .45 * (1 - i / 40) ** 2
            self.shade = sh[..., None]
            return
        self.S = .72 if left else .8
        sw, sh = round(W * self.S), round(H * self.S)
        self.x, self.y, self.w, self.h = (90 if left else (W - sw) // 2), (H - sh) // 2 - 22, sw, sh
        self.bg = self.background(bg_name)
        self.over = self.frame_layer()
        a = np.array(self.over); self.ys, self.xs = np.where(a[..., 3] > 0)
        self.ov = a

    def background(self, name):
        pals = json.loads((STUDIO / 'simple/palettes.json').read_text())
        if name == 'planks':                 # the cabin's outside plank wall, like the Photo cabin
            src = Image.open(STUDIO / 'assets/photocabin/wood_outside.jpg').convert('RGB')
            s = W / src.height; src = src.resize((max(1, int(src.width * s)), W), Image.LANCZOS)
            band = Image.new('RGB', (H, W)); x, flip = 0, False
            while x < H:
                band.paste(src.transpose(Image.FLIP_LEFT_RIGHT) if flip else src, (x, 0)); x += src.width; flip = not flip
            bg = band.rotate(90, expand=True).resize((W, H))
            a = np.asarray(ImageEnhance.Brightness(bg).enhance(.55)).astype(float)
            a = a * .65 + a * np.array((140, 160, 210)) / 255 * .35
            bg = Image.fromarray(a.clip(0, 255).astype('uint8'))
        elif name in pals:
            c = pals[name]['bg'].lstrip('#'); base = tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
            bg = Image.new('RGB', (W, H), base)
            h, l, sat = colorsys.rgb_to_hls(*[v / 255 for v in base])
            glow = tuple(int(v * 255) for v in colorsys.hls_to_rgb(h, min(1, l + .1 if l < .5 else l - .08), sat))
            m = Image.new('L', (W // 4, H // 4), 0)
            if self.panel:
                px = W - self.PW if self.pright else 0
                ImageDraw.Draw(m).ellipse(((px - 160) // 4, (H // 2 - 300) // 4, (px + self.PW + 160) // 4, (H // 2 + 300) // 4), fill=150)
            else: ImageDraw.Draw(m).ellipse(((self.x - 160) // 4, (self.y - 80) // 4, (self.x + self.w + 160) // 4, (self.y + self.h + 80) // 4), fill=190)
            m = m.filter(ImageFilter.GaussianBlur(40)).resize((W, H), Image.BILINEAR)
            bg = Image.composite(Image.new('RGB', (W, H), glow), bg, m)
        else:
            import render_pieces as rp
            if not (STUDIO / 'looks' / name / 'look.json').exists():
                raise SystemExit(f'unknown background {name}: planks, a colour from palettes.json or a look folder')
            t = Path(__import__('tempfile').mkdtemp()) / 'p.png'; rp.make_background(rp.load_look(name), str(t))
            bg = ImageEnhance.Brightness(Image.open(t).convert('RGB')).enhance(.8)
        bg = bg.convert('RGBA')
        if self.panel:
            return np.array(bg.convert('RGB'))
        sh = Image.new('L', (W // 2, H // 2), 0)
        ImageDraw.Draw(sh).rectangle(((self.x + 10) // 2, (self.y + 30) // 2, (self.x + self.w + 30) // 2, (self.y + self.h + 70) // 2), fill=160)
        bg.alpha_composite(Image.merge('RGBA', (*[Image.new('L', (W, H), 8)] * 3, sh.filter(ImageFilter.GaussianBlur(16)).resize((W, H), Image.BILINEAR))))
        return np.array(bg.convert('RGB'))

    def frame_layer(self):
        """A warm wooden picture window: thick frame, a thin inner lip and a sill."""
        L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        x0, y0, x1, y1 = self.x, self.y, self.x + self.w, self.y + self.h
        b = 34; wood, wood_d, wood_l = (0x6E, 0x48, 0x2E, 255), (0x4E, 0x32, 0x1F, 255), (0x8E, 0x62, 0x40, 255)
        d.rectangle((x0 - b, y0 - b, x1 + b, y0), fill=wood); d.rectangle((x0 - b, y1, x1 + b, y1 + b), fill=wood_d)
        d.rectangle((x0 - b, y0, x0, y1), fill=wood); d.rectangle((x1, y0, x1 + b, y1), fill=wood_d)
        d.rectangle((x0 - b, y0 - b, x1 + b, y1 + b), outline=INK, width=4)
        d.rectangle((x0 - 6, y0 - 6, x1 + 6, y1 + 6), outline=wood_l, width=6)
        d.rectangle((x0, y0, x1, y1), outline=INK, width=4)
        sy = y1 + b
        d.rounded_rectangle((x0 - b - 40, sy - 6, x1 + b + 40, sy + 30), 8, fill=(0x7A, 0x50, 0x33, 255), outline=INK, width=4)
        d.line([(x0 - b - 34, sy + 2), (x1 + b + 34, sy + 2)], fill=wood_l, width=4)
        return L

    def apply(self, room):
        if not self.on:
            return room
        if self.panel:
            out = self.bg.copy(); rw = W - self.PW
            if self.pright:                  # room on the left, timer panel on the right
                out[:, :rw] = room[:, self.cx0:self.cx0 + rw]
                reg = out[:, rw - 40:rw].astype(np.float32)
                out[:, rw - 40:rw] = (reg * (1 - self.shade[:, ::-1])).astype(np.uint8)
            else:
                out[:, self.PW:] = room[:, self.cx0:self.cx0 + rw]
                reg = out[:, self.PW:self.PW + 40].astype(np.float32)
                out[:, self.PW:self.PW + 40] = (reg * (1 - self.shade)).astype(np.uint8)     # a soft edge where the room starts
            return out
        out = self.bg.copy()
        out[self.y:self.y + self.h, self.x:self.x + self.w] = cv2.resize(room, (self.w, self.h), interpolation=cv2.INTER_AREA)
        ys, xs = self.ys, self.xs
        a = self.ov[ys, xs, 3:4].astype(np.uint16)
        out[ys, xs] = ((self.ov[ys, xs, :3].astype(np.uint16) * a + out[ys, xs].astype(np.uint16) * (255 - a)) // 255).astype(np.uint8)
        return out

    def timer_geom(self):
        if not self.on:
            return TC, TR
        if self.panel:
            return ((W - self.PW // 2) if self.pright else self.PW // 2, H // 2), 175
        if self.left:                        # outside the window, in the middle of the space on the right
            right = self.x + self.w + 34 + 40
            return ((right + W) // 2, self.y + self.h // 2 + 40), TR
        return (round(self.x + TC[0] * self.S), round(self.y + TC[1] * self.S)), round(TR * self.S)


# ---------------------------------------------------------------- the moving room
class Corner:
    def __init__(self, wall, tmp, fps, frame_bg='', left=False):
        self.fps, self.tmp = fps, Path(tmp)
        # the fireplace picture without its painted flames (the moving fire replaces them)
        art = Image.open(SC.FIRE_ART).convert('RGBA')
        dark = art.getpixel((597 + 220, 370 + 200))[:3]
        ImageDraw.Draw(art).rectangle((597 + 195, 370 + 88, 597 + 512, 370 + 412), fill=dark + (255,))
        art.save(self.tmp / 'fire_noflame.png')
        key = np.array(SC.build(wall, fire_png=self.tmp / 'fire_noflame.png', sky_key=True, table=left not in ('panel', 'panel_right')))
        self.base = np.array(SC.build(wall, fire_png=self.tmp / 'fire_noflame.png', table=left not in ('panel', 'panel_right')))
        self.ex = dict(SC.EXPORT)
        glass = (np.abs(key.astype(int) - self.base.astype(int)).sum(-1) > 30)
        self.glass = glass.astype(np.uint8) * 255
        gy, gx = np.where(glass); self.gb = (gx.min(), gy.min(), gx.max() + 1, gy.max() + 1)
        self.fr = Frame(frame_bg, left)
        self._fire_setup(); self._snow_setup(); self._light_setup()
        self.r3 = render_3d(self.tmp, fps)
        self._hog_setup(); self._cat_setup()

    # ---- fire
    def _fire_setup(self):
        crop, quad = [c for c in self.ex['fronts'] if c[0] == (597, 370, 1321, 800)][0]
        self.FW, self.FH = crop[2] - crop[0], crop[3] - crop[1]
        qx = [p[0] for p in quad]; qy = [p[1] for p in quad]
        self.QB = (int(min(qx)) - 2, int(min(qy)) - 2, int(max(qx)) + 3, int(max(qy)) + 3)
        self.MF = cv2.getPerspectiveTransform(np.float32([(0, 0), (self.FW, 0), (self.FW, self.FH), (0, self.FH)]),
                                              np.float32([(x - self.QB[0], y - self.QB[1]) for x, y in quad]))
        self.SS, self.FX0, self.FBASE = 2, 365, 392
        self.tongues = [((0xE2, 0x55, 0x2D), 52, 200, -62, .3), ((0xE2, 0x55, 0x2D), 70, 250, 0, 1.7), ((0xE2, 0x55, 0x2D), 52, 185, 66, 2.9),
                        ((0xF0, 0x96, 0x32), 44, 150, -38, 4.1), ((0xF0, 0x96, 0x32), 56, 190, 14, 5.3),
                        ((0xFA, 0xC8, 0x64), 40, 125, -6, 2.2), ((0xFF, 0xF0, 0xD7), 22, 62, 2, 4.8)]
        rnd = random.Random(3); self.sparks = []
        for k in range(LOOP):                                       # about one ember a second, drifting up
            self.sparks.append((self.FX0 + rnd.uniform(-60, 60), self.FBASE - rnd.uniform(100, 180), rnd.uniform(-8, 8), -rnd.uniform(25, 45),
                                k + rnd.uniform(0, 1), rnd.uniform(1.8, 3.2), rnd.uniform(2.5, 4)))
        t = 2.0
        while t < LOOP - 1:                                          # a small crackle pop every 5 to 9 seconds
            px, py = self.FX0 + rnd.uniform(-50, 50), self.FBASE - rnd.uniform(40, 110)
            for _ in range(rnd.randint(2, 4)):
                a = rnd.uniform(-math.pi * .9, -math.pi * .1); sp = rnd.uniform(60, 130)
                self.sparks.append((px, py, sp * math.cos(a), sp * math.sin(a), t, rnd.uniform(.5, .9), rnd.uniform(2, 3.5)))
            t += rnd.uniform(5, 9)
        self.firebox = self._firebox()
        g = Image.new('L', self.firebox.size, 0); S = self.SS
        ImageDraw.Draw(g).ellipse(((self.FX0 - 190) * S, (self.FBASE - 260) * S, (self.FX0 + 190) * S, (self.FBASE + 40) * S), fill=255)
        self.glowb = ImageChops.multiply(g.filter(ImageFilter.GaussianBlur(60 * S)), self.firebox.getchannel('A'))

    def _firebox(self):
        S = self.SS
        L = Image.new('RGBA', (self.FW * S, self.FH * S), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        ox0, ox1, oy0, oy1 = 195, 512, 88, 412
        bx0, bx1, by0, by1 = 250, 458, 118, 372
        S2 = lambda pts: [(x * S, y * S) for x, y in pts]
        d.polygon(S2([(ox0, oy0), (bx0, by0), (bx0, by1), (ox0, oy1)]), fill=(0x4E, 0x33, 0x29, 255))
        d.polygon(S2([(ox1, oy0), (bx1, by0), (bx1, by1), (ox1, oy1)]), fill=(0x3C, 0x28, 0x21, 255))
        d.polygon(S2([(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)]), fill=(0x30, 0x22, 0x1D, 255))
        for k in range(1, 9):
            y = by0 + (by1 - by0) * k / 9; d.line(S2([(bx0, y), (bx1, y)]), fill=(0x26, 0x1A, 0x16, 255), width=2 * S)
            for j in range(5):
                x = bx0 + (bx1 - bx0) * (j + .5 * (k % 2)) / 5; d.line(S2([(x, y), (x, y - (by1 - by0) / 9)]), fill=(0x26, 0x1A, 0x16, 255), width=2 * S)
        for k in range(1, 8):
            u = k / 8
            d.line(S2([(ox0, oy0 + (oy1 - oy0) * u), (bx0, by0 + (by1 - by0) * u)]), fill=(0x3A, 0x26, 0x1F, 255), width=2 * S)
            d.line(S2([(ox1, oy0 + (oy1 - oy0) * u), (bx1, by0 + (by1 - by0) * u)]), fill=(0x2C, 0x1D, 0x18, 255), width=2 * S)
        d.polygon(S2([(ox0, oy1), (bx0, by1), (bx1, by1), (ox1, oy1)]), fill=(0x6A, 0x3E, 0x2A, 255))
        return L

    def _tongue_pts(self, cx, base, w, h, sway):
        S = self.SS; pts = []
        for i in range(73):
            th = 2 * math.pi * i / 72; up = (1 + math.cos(th)) / 2
            pts.append(((cx + w * math.sin(th) * abs(math.sin(th / 2)) ** 1.6 + sway * up * up) * S, (base - h * up) * S))
        return pts

    def _tongue(self, L, cx, base, w, h, sway, col):
        d = ImageDraw.Draw(L)
        d.polygon(self._tongue_pts(cx, base, w, h, sway), fill=tuple(int(c * .8) for c in col) + (255,))
        d.polygon(self._tongue_pts(cx - w * .16, base, w * .78, h * .97, sway), fill=col + (255,))
        hi = (min(255, col[0] + 12), min(255, col[1] + 38), col[2])
        d.polygon(self._tongue_pts(cx - w * .32, base - h * .04, w * .34, h * .72, sway * .9), fill=hi + (255,))

    def _logs(self, d, which):
        S = self.SS
        for (x0, y0, x1, y1) in [((282, 380, 458, 374),), ((244, 410, 482, 400),)][which]:
            ang = math.atan2(y1 - y0, x1 - x0); nx, ny = -math.sin(ang) * 19, math.cos(ang) * 19
            Q = lambda pts: [(x * S, y * S) for x, y in pts]
            d.polygon(Q([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]), fill=(0x9A, 0x4E, 0x22, 255))
            d.polygon(Q([(x0 - nx * .15, y0 - ny * .15), (x1 - nx * .15, y1 - ny * .15), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]), fill=(0x6E, 0x34, 0x16, 255))
            d.polygon(Q([(x0 + nx * .55, y0 + ny * .55), (x1 + nx * .55, y1 + ny * .55), (x1 + nx * .95, y1 + ny * .95), (x0 + nx * .95, y0 + ny * .95)]), fill=(0xE0, 0x7A, 0x3A, 255))
            d.polygon(Q([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]), outline=INK, width=3 * S)
            for k in (-.4, .35):
                d.line(Q([(x0 + nx * k + (x1 - x0) * .08, y0 + ny * k + (y1 - y0) * .08), (x1 + nx * k - (x1 - x0) * .12, y1 + ny * k - (y1 - y0) * .12)]), fill=(0x74, 0x36, 0x16, 255), width=3 * S)
            d.ellipse(((x1 - 12) * S, (y1 - 19) * S, (x1 + 12) * S, (y1 + 19) * S), fill=(0xE8, 0xA8, 0x62, 255), outline=INK, width=3 * S)
            d.ellipse(((x1 - 7) * S, (y1 - 10) * S, (x1 + 7) * S, (y1 + 10) * S), outline=(0xC0, 0x76, 0x38, 255), width=2 * S)

    def fire_layer(self, t):
        S = self.SS
        L = self.firebox.copy()
        fl = .8 + .1 * math.sin(per(20) * t) + .05 * math.sin(per(44) * t + 1)
        gl = Image.new('RGBA', L.size, (0xFF, 0x8A, 0x2E, 0)); gl.putalpha(self.glowb.point(lambda q: int(q * .55 * fl)))
        L.alpha_composite(gl); d = ImageDraw.Draw(L)
        self._logs(d, 0)
        for (col, w, h, ox, ph) in self.tongues:
            n = 1 + .07 * math.sin(per(20) * t + ph) + .04 * math.sin(per(38) * t + ph * 2.3) + .02 * math.sin(per(64) * t + ph * .7)
            sway = 6 * math.sin(per(13) * t + ph) + 2 * math.sin(per(32) * t + ph)
            self._tongue(L, self.FX0 + ox + 1.2 * math.sin(per(18) * t + ph), self.FBASE, w * (1 + .025 * math.sin(per(28) * t + ph)), h * n, sway, col)
        d = ImageDraw.Draw(L); self._logs(d, 1)
        SP = Image.new('RGBA', L.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(SP)
        for (x, y, vx, vy, b, life, sz) in self.sparks:
            age = (t - b) % LOOP
            if age > life: continue
            xx = x + vx * age + 6 * math.sin(age * 3 + b); yy = y + vy * age + 18 * age * age * (1 if life < 1 else -.3)
            if yy < 95: continue
            a = int(255 * (1 - age / life) ** .8)
            ds.ellipse(((xx - sz) * S, (yy - sz) * S, (xx + sz) * S, (yy + sz) * S), fill=(0xFF, 0xC8, 0x5A, a))
        L.alpha_composite(SP)
        return np.array(L.resize((self.FW, self.FH), Image.BILINEAR))

    # ---- snow outside
    def _snow_setup(self):
        rnd = random.Random(4); x0, y0, x1, y1 = self.gb; span = y1 - y0 + 20
        self.flakes = [(rnd.uniform(x0, x1), rnd.uniform(0, 1), rnd.choice((1, 1, 2, 2, 3)) * span / LOOP, rnd.uniform(1.4, 3.6),
                        rnd.uniform(6, 18), rnd.randint(8, 24), rnd.uniform(0, 6)) for _ in range(190)]

    def snow(self, img, t):
        x0, y0, x1, y1 = self.gb
        L = Image.new('L', (x1 - x0, y1 - y0), 0); d = ImageDraw.Draw(L); span = y1 - y0 + 20
        for (fx, fy, sp, sz, amp, k, ph) in self.flakes:
            y = (fy * span + sp * t) % span - 10
            x = fx - x0 + amp * math.sin(per(k) * t + ph)
            d.ellipse((x - sz, y - sz, x + sz, y + sz), fill=int(170 + 85 * (sz - 1.4) / 2.2))
        m = (np.array(L).astype(np.uint16) * self.glass[y0:y1, x0:x1] // 255)[..., None]
        reg = img[y0:y1, x0:x1]
        reg[:] = ((np.array((0xF4, 0xF6, 0xFB), np.uint16) * m + reg.astype(np.uint16) * (255 - m)) // 255).astype(np.uint8)

    # ---- firelight on the walls, and the vignette
    def _light_setup(self):
        fx, fy = SC.P(.3, 1.4, .55)
        self.gm = np.array(SC.R.blurmask(lambda dd, s: dd.ellipse(((fx - 650) / s, (fy - 520) / s, (fx + 650) / s, (fy + 420) / s), fill=255), 40, .42)).astype(np.float32)[..., None] / 255
        v = np.array(SC.R.blurmask(lambda dd, s: dd.ellipse((-200 / s, -160 / s, (W + 200) / s, (H + 160) / s), fill=255), 16, 1, 8)).astype(np.float32)
        self.vig = ((130 + v * 125 / 255) / 255)[..., None]

    # ---- the hedgehog
    def _hog_setup(self):
        self.chair = Image.open(self.r3['chair']); self.cut_s = 2.8; self.cut = hog_cutout(self.cut_s)
        self.fronts = [Image.open(f) for f in self.r3['fronts']]
        self.HB = (215, 137, 873, 957); hx, hy, hh = self.ex['hog']; self.hpos = (hx, hy); self.hh = hh
        self.HS = hh / (self.HB[3] - self.HB[1])

    def hog_frame(self, t):
        c = Image.new('RGBA', self.chair.size, (0, 0, 0, 0)); c.alpha_composite(self.chair)
        ang = 1.1 * math.sin(per(8) * t)                      # her head follows the lines slowly (5 s)
        bob = 2.0 * math.sin(per(10) * t)                     # breathing (4 s)
        tp = t % 10                                           # a page turns every 10 seconds, with a small nod
        if 7.7 < tp < 9.5: ang += -2.2 * math.sin(math.pi * (tp - 7.7) / 1.8)
        s = self.cut_s
        hc = self.cut.rotate(ang, resample=Image.BICUBIC, center=(self.cut.width * .55, self.cut.height * .78))
        c.alpha_composite(hc, (round(380 - 175 * s + 130), round(360 - 60 * s - 60 + bob)))
        k = 0; n = len(self.fronts)
        if 8 <= tp < 9.2: k = 1 + int((tp - 8) / 1.2 * (n - 2))
        c.alpha_composite(self.fronts[min(k, n - 1)])
        c = c.crop(self.HB).resize((round((self.HB[2] - self.HB[0]) * self.HS), self.hh), Image.BILINEAR)
        return np.array(c)

    # ---- the cat
    def _cat_setup(self):
        cxp, cyp, cw = self.ex['cat']
        b0 = Image.open(self.r3['cats'][0]).getbbox()               # her size from the first picture
        self.CS = cw / (b0[2] - b0[0]); self.CB = (b0[0] - 30, b0[1] - 25, b0[2] + 20, b0[3] + 20)
        ch0 = (b0[3] - b0[1]) * self.CS
        self.cpos = (round(cxp - cw / 2 - 30 * self.CS), round(cyp + 8 - ch0 - 25 * self.CS))
        self.cats = {}

    def cat_frame(self, t):
        i = int(round(t * self.fps)) % len(self.r3['cats'])
        if i not in self.cats:
            im = Image.open(self.r3['cats'][i]).crop(self.CB)
            self.cats[i] = np.array(im.resize((round(im.width * self.CS), round(im.height * self.CS)), Image.LANCZOS))
        return self.cats[i]

    # ---- one picture of the loop (no timer)
    def frame(self, t):
        t = t % LOOP
        img = self.base.copy()
        fl = cv2.warpPerspective(self.fire_layer(t), self.MF, (self.QB[2] - self.QB[0], self.QB[3] - self.QB[1]), flags=cv2.INTER_LINEAR)
        blend_rgba(img, fl, self.QB[0], self.QB[1])
        self.snow(img, t)
        a = .1 * math.sin(per(12) * t) + .05 * math.sin(per(28) * t + 1)
        lit = 255 - (255 - img.astype(np.float32)) * (255 - np.array((0xF5, 0x9A, 0x2E), np.float32)) / 255
        img = np.clip(img + (lit - img) * (self.gm * a), 0, 255).astype(np.uint8)
        blend_rgba(img, self.cat_frame(t), *self.cpos)
        blend_rgba(img, self.hog_frame(t), *self.hpos)
        img = (img.astype(np.float32) * self.vig).astype(np.uint8)
        return self.fr.apply(img)


# ---------------------------------------------------------------- the timer (one picture a second)
class Timer:
    def __init__(self, frame):
        (self.cx, self.cy), self.r = frame.timer_geom()
        k = self.r / TR
        self.fnum = ImageFont.truetype(FONT_NUM, round(80 * k)); self.fbig = ImageFont.truetype(FONT_NUM, round(64 * k))
        self.ftxt = ImageFont.truetype(FONT_TXT, round(40 * k)); self.k = k
        base = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        m = Image.new('L', (W // 4, H // 4), 0); cx, cy, r = self.cx, self.cy, self.r
        ImageDraw.Draw(m).ellipse(((cx - r + 8 * k) / 4, (cy - r + 14 * k) / 4, (cx + r + 8 * k) / 4, (cy + r + 14 * k) / 4), fill=128)
        base.alpha_composite(Image.merge('RGBA', (*[Image.new('L', (W, H), 10)] * 3, m.filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR))))
        ImageDraw.Draw(base).ellipse((cx - r, cy - r, cx + r, cy + r), fill=(0x26, 0x1C, 0x22, 255))
        self.base = base

    def layer(self, frac, text, label):
        im = self.base.copy(); d = ImageDraw.Draw(im); cx, cy, r, k = self.cx, self.cy, self.r, self.k
        w = max(4, round(14 * k)); box = (cx - r + 4 * k, cy - r + 4 * k, cx + r - 4 * k, cy + r - 4 * k)
        if frac > 0.003:
            d.arc(box, -90, -90 + 360 * frac, fill=(0xF3, 0xC9, 0x6B, 255), width=w)
        d.text((cx, cy - 14 * k), text, font=self.fnum if len(text) <= 5 else self.fbig, fill=(0xFB, 0xF1, 0xEC, 255), anchor='mm')
        d.text((cx, cy + 62 * k), label, font=self.ftxt, fill=(0xFB, 0xF1, 0xEC, 255), anchor='mm')
        return im

    def frames(self, minutes, label):
        total = minutes * 60
        for s in range(total):
            left = total - s
            yield self.layer(left / total, '%d:%02d' % (left // 60, left % 60) if left >= 600 else '%02d:%02d' % (left // 60, left % 60), label)
