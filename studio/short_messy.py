"""Short: start messy (game style, 1080x1920). The retro console, told as a little story with pixel Sabri.
STOP! watch this graph: up, down, up, down... no improvement, right? Now zoom out: it's going up.
The graph turns into a hill and Sabri walks to the top and looks back. Most people don't wait long enough
to see it. Works for anything (gym, studying, diet, school, uploading). No big effort first: little
pieces, one by one, not all at once. Start messy.
Run: python studio/short_messy.py out.mp4 [stills t1,t2,...]"""
import sys, math, subprocess, tempfile, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageOps
import short_retro as SR
import gameroom as g
import gameroom_pixels as px

W, H, FPS = 1080, 1920, 24
HERE = Path(__file__).resolve().parent
F = SR.F
G = SR.LCDG                                  # darkest .. lightest
SX, SY, SW, SH = SR.SX, SR.SY, SR.SW, SR.SH
IW_, IH_ = 300, 205                          # the screen's pixel size (shown x3)
RED = (196, 72, 60)

WEEKS = [2, 3, 2, 1, 2, 3, 2, 1, 2, 3,
         2, 3, 2, 3, 3, 2, 3, 2, 3, 3, 4, 3, 2, 3, 4, 3, 4, 4, 3, 4, 3, 4, 4, 5, 3, 4,
         4, 5, 4, 5, 5, 3, 5, 5, 5, 4, 5, 6, 5, 5, 6, 6]
HOPS = 9                                     # weeks Sabri hops through, zoomed in
HOP = .9
NOTE = {0: 'up...', 2: 'down.', 4: 'up again...', 6: 'and down again.', 8: 'up...'}

T_STOP, T_PLAY = 0, 2.2
T_SAD = T_PLAY + HOPS * HOP + .2
T_ZOOM = T_SAD + 1.6
T_ZOOMED = T_ZOOM + 2.6
T_HILL = T_ZOOMED + 2.2
T_ANY = T_HILL + 8.0
ANY = [('GYM', 'dumbbell'), ('STUDYING', 'book'), ('DIET', 'apple'), ('SCHOOL', 'cap'), ('UPLOADING', 'play')]
ANY_STEP = 1.15
T_SMALL = T_ANY + .9 + len(ANY) * ANY_STEP
PIECES = ['2 PAGES', '+ A WALK', '+ WATER', '+ EARLY NIGHT']
T_END = T_SMALL + 8.4
LEN = T_END + 5.2

BW = 44; LH = 22; GROUND = 196


def ease(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)


def sprite(name, flip=False):
    a = np.array(px.pose(name).convert('RGB'))
    m = ~np.all(a == np.array(G[3]), -1); m[44:, :] = False              # drop the pose's floor line
    out = Image.fromarray(np.dstack([a, (m * 255).astype(np.uint8)]), 'RGBA'); out = out.crop(out.getbbox())
    return ImageOps.mirror(out) if flip else out
SPR = {k: sprite(k) for k in ('reach', 'neck', 'breathe', 'fold', 'side')}
SPR['back'] = sprite('neck', True)


def sabri_hop(t):
    """world x, height, pose while hopping the first weeks"""
    u = (t - T_PLAY) / HOP
    if u < 0: return BW * .5, WEEKS[0] * LH, 'breathe'
    k = min(HOPS - 1, int(u)); f = u - k
    x0, y0 = (k + .5) * BW, WEEKS[k] * LH
    if k >= HOPS - 1 or f < .4:
        pose = 'reach' if k > 0 and WEEKS[k] > WEEKS[k - 1] and f < .4 else ('neck' if k > 0 and WEEKS[k] < WEEKS[k - 1] and f < .4 else 'breathe')
        return x0, y0, pose
    j = (f - .4) / .6; x1, y1 = (k + 1.5) * BW, WEEKS[k + 1] * LH
    return x0 + (x1 - x0) * j, y0 + (y1 - y0) * j + math.sin(j * math.pi) * 26, 'side'


def view(t):
    """camera: zoom z 0..1 and the world->screen mapping"""
    z = ease((t - T_ZOOM) / (T_ZOOMED - T_ZOOM)) if t > T_ZOOM else 0.
    sx = 1 + (262 / (52 * BW) - 1) * z; sy = 1 + (.62 - 1) * z
    hx = sabri_hop(min(t, T_ZOOM))[0]
    ox = (110 - hx) * (1 - z) + 22 * z
    return z, sx, sy, ox, GROUND - 6 * z


TREND = np.convolve(np.pad(WEEKS, 6, mode='edge'), np.ones(13) / 13, 'valid')


def graph_screen(t):
    im = Image.new('RGB', (IW_, IH_), G[3]); d = ImageDraw.Draw(im)
    z, sx, sy, ox, gy = view(min(t, T_HILL))
    hill = ease((t - T_HILL) / .9) if t > T_HILL else 0.
    shown = HOPS + 1 if t < T_ZOOM else HOPS + 1 + int((52 - HOPS - 1) * ease((t - T_ZOOM) / 2.2))
    if hill > 0:                                                       # the trend becomes a hill
        pts = [(ox + (i + .5) * BW * sx, gy - TREND[i] * LH * sy - 6) for i in range(52)]
        poly = [(pts[0][0], gy)] + pts + [(pts[-1][0], gy)]
        d.polygon(poly, fill=tuple(int(G[3][k] + (G[1][k] - G[3][k]) * hill) for k in range(3)))
    for i in range(min(52, shown)):
        x0 = ox + i * BW * sx; x1 = ox + (i + 1) * BW * sx
        if x1 < -2 or x0 > IW_ + 2: continue
        top = gy - WEEKS[i] * LH * sy
        if hill < 1:
            done = (t - T_PLAY) / HOP >= i - .2 or t > T_ZOOM
            if hill == 0: d.rectangle((x0, top, x1 - (1 if sx > .5 else 0), gy), fill=G[2] if done else G[3], outline=G[1] if sx > .5 else None)
        lc = G[0] if hill < .5 else G[2]
        d.line((x0, top, x1, top), fill=lc, width=3 if sx > .5 else 2)
        if i > 0: d.line((x0, gy - WEEKS[i - 1] * LH * sy, x0, top), fill=lc, width=2)
    d.line((0, gy, IW_, gy), fill=G[0], width=2)
    if T_ZOOMED - .4 < t:                                              # the smooth trend line
        a = ease((t - T_ZOOMED + .4) / 1.4); n = max(2, int(52 * a))
        pts = [(ox + (i + .5) * BW * sx, gy - TREND[i] * LH * sy - 6) for i in range(n)]
        d.line(pts, fill=RED, width=4 if hill < .5 else 3, joint='curve')
    # Sabri
    if t < T_ZOOM + .5:
        hx, hy, pose = sabri_hop(min(t, T_SAD))
        if t >= T_SAD: pose = 'fold' if t < T_ZOOM else 'breathe'
        spr = SPR[pose]
        im.paste(spr, (int(ox + hx * sx - spr.width / 2), int(gy - hy * sy - spr.height + 1)), spr)
    elif t > T_HILL + .6:                                              # walks up the hill, then looks back
        u = ease((t - T_HILL - .6) / 3.6); i = min(51., u * 51.)
        i0 = int(i); fr = i - i0; ht = TREND[i0] * (1 - fr) + TREND[min(51, i0 + 1)] * fr
        x = ox + (i + .5) * BW * sx; y = gy - ht * LH * sy - 6
        if u < 1: spr = SPR['breathe']; y -= abs(math.sin(t * 9)) * 2
        else: spr = SPR['back'] if t < T_HILL + 6.6 else SPR['reach']
        im.paste(spr, (int(x - spr.width / 2), int(y - spr.height + 2)), spr)
    return im


def stop_screen(t):
    im = Image.new('RGB', (SW, SH), g.INK); d = ImageDraw.Draw(im)
    on = int(t * 6) % 2 == 0 or t > .8
    if on: d.text((SW / 2, 230), 'STOP!', font=F(170), fill=(255, 90, 80), anchor='mm')
    if t > .9: d.text((SW / 2, 420), 'watch this graph.', font=F(52), fill=g.GOLD, anchor='mm')
    spr = SPR['reach'].resize((SPR['reach'].width * 4, SPR['reach'].height * 4), Image.NEAREST)
    if t > .3:
        bob = int(abs(math.sin(t * 7)) * 10)
        im.paste(spr, (SW - spr.width - 40, SH - spr.height - 20 - bob), spr)
    return im


def icon(name, s=4):
    im = Image.new('RGBA', (32, 32), (0, 0, 0, 0)); d = ImageDraw.Draw(im); D, M = G[0], G[1]
    if name == 'dumbbell':
        d.rectangle((3, 10, 8, 22), fill=D); d.rectangle((24, 10, 29, 22), fill=D); d.rectangle((8, 14, 24, 18), fill=M)
    elif name == 'book':
        d.rectangle((5, 6, 27, 26), fill=D); d.rectangle((8, 9, 15, 23), fill=G[3]); d.rectangle((17, 9, 24, 23), fill=G[3]); d.line((16, 6, 16, 26), fill=M, width=2)
    elif name == 'apple':
        d.ellipse((6, 9, 26, 28), fill=D); d.rectangle((15, 4, 17, 10), fill=M); d.ellipse((18, 3, 25, 8), fill=M)
    elif name == 'cap':
        d.polygon([(2, 12), (16, 5), (30, 12), (16, 19)], fill=D); d.rectangle((9, 15, 23, 23), fill=M); d.line((28, 12, 28, 22), fill=D, width=2)
    elif name == 'play':
        d.rounded_rectangle((3, 7, 29, 25), 4, fill=D); d.polygon([(13, 11), (13, 21), (21, 16)], fill=G[3])
    return im.resize((32 * s, 32 * s), Image.NEAREST)


def any_screen(t):
    im = Image.new('RGB', (SW, SH), G[3]); d = ImageDraw.Draw(im); lt = t - T_ANY
    d.text((SW / 2, 60), 'works for anything:', font=F(46), fill=G[0], anchor='mm')
    if lt < .9: return im
    k = min(len(ANY) - 1, int((lt - .9) / ANY_STEP)); u = (lt - .9) - k * ANY_STEP
    name, ic = ANY[k]
    pop = 1 + .25 * max(0, 1 - u / .15)
    ico = icon(ic, 5); ico = ico.resize((int(ico.width * pop), int(ico.height * pop)), Image.NEAREST)
    im.paste(ico, (150 - ico.width // 2, 300 - ico.height // 2), ico)
    d.text((560, 200), name, font=F(64), fill=G[0], anchor='mm')
    rng = np.random.default_rng(k + 3); n = 18                               # a mini messy line going up
    vals = np.cumsum(rng.normal(.35, 1.1, n)); vals = (vals - vals.min()) / (np.ptp(vals) + 1e-6)
    m = max(2, int(n * ease(u / .8)))
    pts = [(330 + i * 26, 470 - vals[i] * 170) for i in range(m)]
    d.line(pts, fill=G[0], width=6, joint='curve')
    tr = np.polyfit(np.arange(n), vals, 1)
    if u > .6: d.line([(330, 470 - tr[1] * 170), (330 + (n - 1) * 26, 470 - (tr[1] + tr[0] * (n - 1)) * 170)], fill=RED, width=6)
    for i in range(len(ANY)):
        d.rectangle((SW / 2 - 110 + i * 46, 560, SW / 2 - 80 + i * 46, 580), fill=G[0] if i <= k else G[2])
    return im


def small_screen(t):
    """little pieces, one by one: Sabri hops up a stair she builds"""
    im = Image.new('RGB', (IW_, IH_), G[3]); d = ImageDraw.Draw(im); lt = t - T_SMALL
    d.line((0, 190, IW_, 190), fill=G[0], width=2)
    n = 0 if lt < 2.0 else min(4, 1 + int((lt - 2.0) / 1.2))
    for i in range(n):
        u = (lt - 2.0 - i * 1.2)
        drop = max(0, 1 - u / .25) * 60
        x0 = 40 + i * 58; top = 190 - (i + 1) * 26 - drop
        d.rectangle((x0, top, x0 + 56, top + 26), fill=G[1], outline=G[0], width=2)
    # Sabri: stands, then hops onto the newest piece
    if n == 0: x, y, spr = 70, 190, SPR['breathe']
    else:
        u = lt - 2.0 - (n - 1) * 1.2
        x1, y1 = 40 + (n - 1) * 58 + 28, 190 - n * 26
        x0, y0 = (70, 190) if n == 1 else (40 + (n - 2) * 58 + 28, 190 - (n - 1) * 26)
        j = ease((u - .3) / .5)
        x = x0 + (x1 - x0) * j; y = y0 + (y1 - y0) * j - math.sin(j * math.pi) * 22
        spr = SPR['side'] if 0 < j < 1 else (SPR['reach'] if n == 4 and lt > 6.8 else SPR['breathe'])
    im.paste(spr, (int(x - spr.width / 2), int(y - spr.height + 1)), spr)
    big = im.resize((SW, SH), Image.NEAREST); bd = ImageDraw.Draw(big)
    for i in range(n):
        x0 = (40 + i * 58) * 3; top = (190 - (i + 1) * 26) * 3
        bd.text((x0 + 84, top + 39), PIECES[i].replace('+ ', ''), font=F(22), fill=G[3], anchor='mm')
    return big


def end_screen(t):
    lt = t - T_END
    im = Image.new('RGB', (SW, SH), G[3]); d = ImageDraw.Draw(im); a = ease(lt / .5)
    c0 = tuple(int(G[3][k] + (G[0][k] - G[3][k]) * a) for k in range(3))
    d.text((SW / 2, 130), 'START MESSY.', font=F(82), fill=c0, anchor='mm')
    if lt > .6: d.text((SW / 2, 230), 'one small piece at a time.', font=F(40), fill=G[1], anchor='mm')
    if lt > 1.4: d.text((SW / 2, 350), 'save this for 2027', font=F(40), fill=G[0], anchor='mm')
    if lt > 1.8: d.text((SW / 2, 410), 'what\u2019s your ONE goal?', font=F(40), fill=G[0], anchor='mm')
    if lt > 2.4: d.text((SW / 2, 520), '3 hour study with me on my channel', font=F(28), fill=G[1], anchor='mm')
    spr = SPR['reach'].resize((SPR['reach'].width * 3, SPR['reach'].height * 3), Image.NEAREST)
    if lt > .3: im.paste(spr, (40, SH - spr.height - 14 - int(abs(math.sin(t * 6)) * 8)), spr)
    return im


def box(im, s, a, y=54, size=38):
    if a <= 0: return
    d = ImageDraw.Draw(im); w = d.textlength(s, font=F(size)) + 50
    mix = lambda c0, c1: tuple(int(c0[k] * a + c1[k] * (1 - a)) for k in range(3))
    d.rectangle((SW / 2 - w / 2, y - 34, SW / 2 + w / 2, y + 34), fill=mix(G[0], G[3]))
    d.text((SW / 2, y), s, font=F(size), fill=mix(G[3], G[0]), anchor='mm')


def win(t, a, b, fade=.25):
    return ease(min(t - a, b - t) / fade) if a <= t < b else 0.


def captions(im, t):
    if T_PLAY <= t < T_SAD:
        u = (t - T_PLAY) / HOP; ks = [i for i in NOTE if i <= u]
        if ks: i = max(ks); box(im, NOTE[i], win(u, i - .05, i + 2, .12))
    box(im, 'no improvement, right?', win(t, T_SAD, T_ZOOM + .1))
    box(im, 'now zoom out.', win(t, T_ZOOM + .1, T_ZOOMED - .3))
    box(im, 'see? it\u2019s going up.', win(t, T_ZOOMED - .3, T_HILL + .4))
    box(im, 'most people stop too early.', win(t, T_HILL + .4, T_HILL + 2.9), size=34)
    box(im, 'try, fail, try again...', win(t, T_HILL + 2.9, T_HILL + 5.2), size=34)
    box(im, 'then look back: you\u2019re up the hill.', win(t, T_HILL + 5.2, T_ANY), size=30)
    box(im, 'no big effort first.', win(t, T_SMALL, T_SMALL + 2.0), size=36)
    box(im, 'start with one little piece.', win(t, T_SMALL + 2.0, T_SMALL + 3.4), size=34)
    box(im, 'your mind will want the next one.', win(t, T_SMALL + 3.4, T_SMALL + 5.8), size=30)
    box(im, 'one by one. not all at once.', win(t, T_SMALL + 5.8, T_END), size=32)


def lcd(im, t):
    d = ImageDraw.Draw(im); X, Y, IW, IH = SR.IX, SR.IY, SR.IW, SR.IH
    d.rectangle((X, Y, X + IW, Y + IH), fill=G[3])
    d.rectangle((X + 150, Y + IH + 30, X + IW - 150, Y + IH + 75), fill=SR.CREAM)
    if t < T_PLAY:
        if int(t * 6) % 2 == 0 or t > .8: d.text((540, Y + IH / 2), '!! STOP !!', font=F(70), fill=G[0], anchor='mm')
        return
    if t < T_HILL:
        k = min(HOPS - 1, int((t - T_PLAY) / HOP + .5)) if t < T_ZOOM else min(51, HOPS - 1 + int((52 - HOPS) * ease((t - T_ZOOM) / 2.2)))
        n = WEEKS[k]
        d.text((X + 40, Y + 60), f'WEEK {k + 1:02d}', font=F(44), fill=G[0], anchor='lm')
        d.text((X + IW - 40, Y + 60), f'{n}x', font=F(60), fill=G[0], anchor='rm')
        for i in range(6):
            x = X + 40 + i * 72; d.rectangle((x, Y + 110, x + 56, Y + 145), outline=G[0], width=4, fill=G[1] if i < n else G[3])
        return
    if t < T_ANY:
        d.text((540, Y + 60), 'WEEK 52', font=F(44), fill=G[0], anchor='mm'); d.text((540, Y + 120), 'UP THE HILL', font=F(40), fill=G[1], anchor='mm'); return
    if t < T_SMALL:
        lt = t - T_ANY - .9; k = max(0, min(len(ANY) - 1, int(lt / ANY_STEP)))
        d.text((540, Y + IH / 2), ANY[k][0] if lt > 0 else 'ANYTHING', font=F(64), fill=G[0], anchor='mm'); return
    if t < T_END:
        lt = t - T_SMALL; n = 0 if lt < 2.0 else min(4, 1 + int((lt - 2.0) / 1.2))
        d.text((X + 40, Y + 55), 'PIECES', font=F(40), fill=G[0], anchor='lm'); d.text((X + IW - 40, Y + 55), f'{n}/4', font=F(46), fill=G[0], anchor='rm')
        for i in range(4):
            x = X + 40 + i * 180; d.rectangle((x, Y + 100, x + 160, Y + 145), outline=G[0], width=4, fill=G[1] if i < n else G[3])
        return
    d.text((540, Y + IH / 2), '2027', font=F(90), fill=G[0], anchor='mm')


def screen(t):
    if t < T_PLAY: return stop_screen(t)
    if t < T_ANY: im = graph_screen(t).resize((SW, SH), Image.NEAREST); captions(im, t); return im
    if t < T_SMALL: return any_screen(t)
    if t < T_END: im = small_screen(t); captions(im, t); return im
    return end_screen(t)


def hop_times():
    return [(T_PLAY + k * HOP + .4, WEEKS[k + 1] - WEEKS[k]) for k in range(HOPS - 1)]


def audio(out):
    sr = 48000; n = int(LEN * sr)
    def load_s(name):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(HERE / 'assets/sound' / name), '-t', str(LEN), '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'], capture_output=True).stdout
        a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768; return np.pad(a, (0, max(0, n - len(a))))[:n]
    bed = load_s('rain.m4a') * .3 + load_s('fireplace.m4a') * .45 + load_s('brown.m4a') * .25
    bed *= .03 / max(1e-6, np.sqrt((bed ** 2).mean())); fx = np.zeros(n)
    def sq(f, L, gn=1., decay=8):
        t_ = np.arange(int(L * sr)) / sr
        return (np.sign(np.sin(2 * np.pi * f * t_)) * .5 + np.sin(2 * np.pi * f * t_) * .5) * np.exp(-t_ * decay) * gn
    def sweep(f0, f1, L, gn=1., decay=6):
        t_ = np.arange(int(L * sr)) / sr; f = np.linspace(f0, f1, len(t_))
        return np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t_ * decay) * gn
    def put(at, sig):
        s = int(at * sr); e = min(n, s + len(sig)); fx[s:e] += sig[:e - s]
    for k in range(3): put(.05 + k * .17, sq(880, .12, .8, 14))                 # STOP!
    for at, dv in hop_times():
        put(at, sweep(380, 620, .18, .7))
        if dv > 0: put(at + .5, sq(988, .06, .8)); put(at + .57, sq(1319, .2, .8))
        if dv < 0: put(at + .5, sweep(500, 330, .25, .6))
    put(T_SAD + .1, sweep(440, 260, .7, .6, 3))                                  # aw
    put(T_ZOOM, sweep(200, 900, 2.2, .5, 1.5))
    for j, f in enumerate((523, 659, 784)): put(T_ZOOMED + j * .12, sq(f, .2, .7))
    for k in range(10): put(T_HILL + .6 + k * .36, sq(700 + 30 * k, .04, .4, 40))  # little steps up the hill
    put(T_HILL + 6.6, sq(1047, .3, .8))
    for k in range(len(ANY)): put(T_ANY + .9 + k * ANY_STEP, sq(784 + 80 * k, .1, .7))
    for i in range(4):
        put(T_SMALL + 2.0 + i * 1.2, sq(330, .12, .8, 20))                       # a piece lands
        put(T_SMALL + 2.3 + i * 1.2, sweep(380, 620, .18, .6))                   # Sabri hops on
    for j, f in enumerate((523, 659, 784, 1047, 784, 1047)):
        put(T_END + .2 + j * .13, sq(f, .3 if j < 5 else .6, .9, 6))
    mix = bed + fx * .05
    fade = np.ones(n); a, b = int(.2 * sr), int(1.8 * sr); fade[:a] = np.linspace(0, 1, a); fade[-b:] = np.linspace(1, 0, b)
    mix = np.clip(mix * fade, -1, 1)
    with wave.open(str(out), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mix * 32767).astype(np.int16).tobytes())


def frame(t, base):
    im = base.copy(); d = ImageDraw.Draw(im)
    im.paste(g.scanlines(screen(t), .95), (SX, SY))
    pa = max([SR.press(t, at - .08) for at, _ in hop_times()] + [SR.press(t, T_SMALL + 2.0 + i * 1.2 - .1) for i in range(4)] + [0])
    SR.buttons(d, pa, 0); lcd(im, t)
    d.text((540, SR.IY + SR.IH + 52), 'THIS WEEK' if T_PLAY <= t < T_HILL else 'STUDY WITH SABRI', font=F(26), fill=SR.MAROON, anchor='mm')
    return im


def main(out, stills=None):
    base = SR.body()
    if stills:
        for t in stills: frame(t, base).save(f'{out}_{t:.1f}.jpg', quality=88)
        print('length', LEN); return
    tmp = Path(tempfile.mkdtemp()); audio(tmp / 'a.wav')
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-i', str(tmp / 'a.wav'), '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p',
                            '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(int(LEN * FPS)): enc.stdin.write(frame(i / FPS, base).tobytes())
    enc.stdin.close(); enc.wait()


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == 'stills':
        main(sys.argv[1], [float(x) for x in sys.argv[3].split(',')])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else 'short_messy.mp4')
