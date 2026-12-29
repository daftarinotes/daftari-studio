"""Short: start messy (game style, 1080x1920). The retro console, told as a little story with pixel Sabri.
Look at this little player: up, down, up, down... no progress? Zoom out: it's going up. Imagine it's you (reading, training, running).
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

WEEKS = [1, 2, 1, 2, 1, 2, 2, 1,                     # zoomed in: messy, no progress
         2, 2, 1, 2, 2, 2,  3, 2, 2, 3, 2, 3,  3, 3, 2, 3, 3, 3,   # the low weeks slowly stop going as low
         4, 3, 3, 4, 3, 4,  4, 4, 3, 4, 4, 4,  5, 4, 4, 5, 4, 5,
         5, 5, 4, 5, 5, 6, 5, 6]
HOP = .85

# the narrator: one file per line (an AI voice, made by .github/workflows/narrate.yml, then warmed up)
VOICE = HERE / 'assets/narration/start-messy-kid'
LINES = [l.strip() for l in (HERE / 'narration/start-messy-kid.txt').read_text().splitlines() if l.strip()]
DUR = [float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(VOICE / f'{i + 1:02d}.wav')],
                            capture_output=True, text=True).stdout) for i in range(len(LINES))]
PAUSE = {0: .5, 1: .3, 2: .3, 3: .7, 4: .2, 5: 1.0, 6: .4, 7: .5, 8: .4, 9: .8, 10: .5, 11: .2, 12: 1.2, 13: .5, 14: .9, 15: .7, 16: .9}
T = []; _t = .5
for i, d in enumerate(DUR):
    if i == 5: _t = max(_t, T[4] + 2.6)        # the zoom has finished before "Look. See the progression?"
    T.append(_t); _t += d + PAUSE.get(i, .5)
END = lambda i: T[i] + DUR[i]

T_PLAY = .2
HOPS = max(4, int((T[3] - T_PLAY) / HOP) + 1)
T_SAD = T[3]
T_ZOOM = T[4] + .3
T_ZOOMED = T_ZOOM + 2.4
T_ACT = T[7]; ACTS = [('read', T[7]), ('lift', T[8]), ('run', T[9])]
T_HILL = T[10]
T_LOOK = T[12] + .6
T_SMALL = T[13]
PIECE_AT = [T[14] + .2, T[15] + .2, T[15] + 1.6, T[16] + .3]
PIECES = ['2 PAGES', '+ A WALK', '+ WATER', '+ EARLY NIGHT']
T_END = T[17]
LEN = END(17) + 3.6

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
    z = ease((t - T_ZOOM) / (T_ZOOMED - T_ZOOM)) if t > T_ZOOM else 0.
    sx = 1 + (250 / (52 * BW) - 1) * z; sy = 1 + (.95 - 1) * z
    hx = sabri_hop(min(t, T_ZOOM))[0]
    return z, sx, sy, (110 - hx) * (1 - z) + 34 * z, GROUND - 6 * z


TREND = np.convolve(np.pad(WEEKS, 6, mode='edge'), np.ones(13) / 13, 'valid')


def graph_screen(t):
    im = Image.new('RGB', (IW_, IH_), G[3]); d = ImageDraw.Draw(im)
    z, sx, sy, ox, gy = view(t)
    hill = ease((t - T_HILL) / .9) if t > T_HILL else 0.
    shown = HOPS + 1 if t < T_ZOOM else HOPS + 1 + int((52 - HOPS - 1) * ease((t - T_ZOOM) / 2.2))
    if hill > 0:
        pts = [(ox + (i + .5) * BW * sx, gy - TREND[i] * LH * sy - 6) for i in range(52)]
        d.polygon([(pts[0][0], gy)] + pts + [(pts[-1][0], gy)], fill=tuple(int(G[3][k] + (G[1][k] - G[3][k]) * hill) for k in range(3)))
    for i in range(min(52, shown)):
        x0 = ox + i * BW * sx; x1 = ox + (i + 1) * BW * sx
        if x1 < -2 or x0 > IW_ + 2: continue
        top = gy - WEEKS[i] * LH * sy
        if hill == 0:
            done = (t - T_PLAY) / HOP >= i - .2 or t > T_ZOOM
            d.rectangle((x0, top, x1 - (1 if sx > .5 else 0), gy), fill=G[2] if done else G[3], outline=G[1] if sx > .5 else None)
        lc = G[0] if hill < .5 else G[2]
        d.line((x0, top, x1, top), fill=lc, width=3 if sx > .5 else 2)
        if i > 0: d.line((x0, gy - WEEKS[i - 1] * LH * sy, x0, top), fill=lc, width=2)
    d.line((0, gy, IW_, gy), fill=G[0], width=2)
    if t > T[5] - .2:
        a = ease((t - T[5] + .2) / 1.6); n = max(2, int(52 * a))
        pts = [(ox + (i + .5) * BW * sx, gy - TREND[i] * LH * sy - 6) for i in range(n)]
        d.line(pts, fill=RED, width=4 if hill < .5 else 3, joint='curve')
    if t > T[5] + .9:                                               # where you started vs where you are now
        a = ease((t - T[5] - .9) / .8)
        y0 = gy - TREND[0] * LH * sy - 6; y1 = gy - TREND[-1] * LH * sy - 6
        x0 = ox + .5 * BW * sx; x1 = ox + 51.5 * BW * sx
        for x in range(int(x0), int(x0 + (x1 + 8 - x0) * a), 8): d.line((x, y0, x + 4, y0), fill=G[1], width=1)
        d.ellipse((x0 - 4, y0 - 4, x0 + 4, y0 + 4), fill=G[0])
        d.rectangle((x0 - 4, y0 + 7, x0 + 36, y0 + 21), fill=G[3], outline=G[0]); d.text((x0, y0 + 8), 'START', font=F(11), fill=G[0])
        if a >= 1:
            b = ease((t - T[5] - 1.7) / .6); ya = y0 + (y1 - y0) * b
            d.line((x1 + 8, y0, x1 + 8, ya), fill=RED, width=3)
            if b > .2: d.polygon([(x1 + 3, ya + 6), (x1 + 13, ya + 6), (x1 + 8, ya - 2)], fill=RED)
            if b > .9:
                d.ellipse((x1 - 4, y1 - 4, x1 + 4, y1 + 4), fill=G[0]); d.rectangle((x1 - 38, y1 - 22, x1 - 10, y1 - 8), fill=G[3], outline=G[0]); d.text((x1 - 35, y1 - 21), 'NOW', font=F(11), fill=G[0])
    if t < T_ZOOM + .5:
        hx, hy, pose = sabri_hop(min(t, T_SAD))
        if t >= T_SAD: pose = 'fold' if t < T_ZOOM else 'breathe'
        spr = SPR[pose]
        im.paste(spr, (int(ox + hx * sx - spr.width / 2), int(gy - hy * sy - spr.height + 1)), spr)
    elif t > T_HILL + .6:                                              # walks up the hill, then looks back
        u = ease((t - T_HILL - .6) / max(1, T_LOOK - T_HILL - 1.0)); i = min(51., u * 51.)
        i0 = int(i); fr = i - i0; ht = TREND[i0] * (1 - fr) + TREND[min(51, i0 + 1)] * fr
        x = ox + (i + .5) * BW * sx; y = gy - ht * LH * sy - 6
        if u < 1: spr = SPR['breathe']; y -= abs(math.sin(t * 9)) * 2
        else: spr = SPR['back'] if t < T_LOOK + 2.2 else SPR['reach']
        im.paste(spr, (int(x - spr.width / 2), int(y - spr.height + 2)), spr)
    return im


# ---------- imagine: reading, training, running ----------
def read_spr(t):
    s = SPR['breathe']; w, h = s.size; im = Image.new('RGBA', (w + 6, h), (0, 0, 0, 0)); im.paste(s, (3, 0), s); d = ImageDraw.Draw(im)
    bx, by = w // 2 + 3, h - 17
    d.rectangle((bx - 9, by - 6, bx + 9, by + 5), fill=G[0]); d.rectangle((bx - 8, by - 5, bx - 1, by + 4), fill=G[3]); d.rectangle((bx + 1, by - 5, bx + 8, by + 4), fill=G[3])
    if int(t * 2) % 2: d.line((bx + 1, by - 5, bx + 6, by - 2), fill=G[1])
    return im


def lift_spr(t):
    up = int(t * 2.4) % 2 == 0
    s = SPR['reach' if up else 'breathe']; w, h = s.size; im = Image.new('RGBA', (w + 20, h + 8), (0, 0, 0, 0)); im.paste(s, (10, 8), s); d = ImageDraw.Draw(im)
    y = 10 if up else 8 + h - 18
    d.line((2, y, w + 18, y), fill=G[0], width=2); d.rectangle((0, y - 5, 4, y + 5), fill=G[0]); d.rectangle((w + 16, y - 5, w + 20, y + 5), fill=G[0])
    return im


def _run(ph):
    im = Image.new('P', (48, 48), 3); im.putpalette(sum(px.G, ()) + (0,) * 756); d = ImageDraw.Draw(im); cx, cy = 24, 29
    px.sabri(d, cx, cy, tilt=14); s = 1 if ph else -1
    px.limb(d, (cx - 8, cy - 3), (cx - 8 - 6 * s, cy + 6)); px.limb(d, (cx + 8, cy - 3), (cx + 8 + 6 * s, cy + 4))
    for x, dy in ((cx - 6 + 5 * s, 0), (cx + 2 - 5 * s, -2)): d.ellipse((x, cy + 10 + dy, x + 6, cy + 13 + dy), fill=px.B, outline=px.D)
    a = np.array(im.convert('RGB')); m = ~np.all(a == np.array(G[3]), -1)
    o = Image.fromarray(np.dstack([a, (m * 255).astype(np.uint8)]), 'RGBA'); return o.crop(o.getbbox())
RUN = [_run(0), _run(1)]


def act_screen(t):
    kind = [k for k, a in ACTS if t >= a][-1] if t >= ACTS[0][1] else 'read'
    lt = t - dict(ACTS)[kind]
    im = Image.new('RGB', (IW_, IH_), G[3]); d = ImageDraw.Draw(im)
    gy = 170; d.line((0, gy, IW_, gy), fill=G[0], width=2)
    if kind == 'run':
        for k in range(8):                                             # the ground slides by
            x = (k * 46 - lt * 160) % (IW_ + 40) - 20; d.line((x, gy + 8, x + 18, gy + 8), fill=G[1], width=2)
        spr = RUN[int(lt * 8) % 2]; bob = int(abs(math.sin(lt * 16)) * 3)
        for k in range(3): d.line((40, gy - 30 + k * 8, 56, gy - 30 + k * 8), fill=G[1])
    else:
        spr = read_spr(lt) if kind == 'read' else lift_spr(lt); bob = 0
    big = spr.resize((spr.width * 2, spr.height * 2), Image.NEAREST)
    im.paste(big, (95 - big.width // 2, gy - big.height + 1 - bob), big)
    # a little graph of that habit, drawn in as it goes (messy, but up)
    rng = np.random.default_rng({'read': 4, 'lift': 7, 'run': 9}[kind]); n = 14
    vals = np.cumsum(rng.normal(.4, 1.2, n)); vals = (vals - vals.min()) / (np.ptp(vals) + 1e-6)
    m = max(2, int(n * ease(lt / 1.2)))
    d.rectangle((168, 70, 292, 160), outline=G[1])
    d.line([(174 + i * 8.5, 152 - vals[i] * 74) for i in range(m)], fill=G[0], width=2)
    tr = np.polyfit(np.arange(n), vals, 1)
    if lt > .9: d.line([(174, 152 - tr[1] * 74), (174 + (n - 1) * 8.5, 152 - (tr[1] + tr[0] * (n - 1)) * 74)], fill=RED, width=2)
    return im


ACT_NAME = {'read': 'TIMES YOU READ', 'lift': 'TIMES YOU TRAIN', 'run': 'TIMES YOU RUN'}


def small_screen(t):
    im = Image.new('RGB', (IW_, IH_), G[3]); d = ImageDraw.Draw(im)
    d.line((0, 190, IW_, 190), fill=G[0], width=2)
    n = sum(1 for a in PIECE_AT if t >= a)
    for i in range(n):
        u = t - PIECE_AT[i]; drop = max(0, 1 - u / .25) * 60
        x0 = 40 + i * 58; top = 190 - (i + 1) * 26 - drop
        d.rectangle((x0, top, x0 + 56, top + 26), fill=G[1], outline=G[0], width=2)
    if n == 0: x, y, spr = 70, 190, SPR['breathe']
    else:
        u = t - PIECE_AT[n - 1]
        x1, y1 = 40 + (n - 1) * 58 + 28, 190 - n * 26
        x0, y0 = (70, 190) if n == 1 else (40 + (n - 2) * 58 + 28, 190 - (n - 1) * 26)
        j = ease((u - .3) / .5)
        x = x0 + (x1 - x0) * j; y = y0 + (y1 - y0) * j - math.sin(j * math.pi) * 22
        spr = SPR['side'] if 0 < j < 1 else (SPR['reach'] if n == 4 and u > 1.2 else SPR['breathe'])
    im.paste(spr, (int(x - spr.width / 2), int(y - spr.height + 1)), spr)
    big = im.resize((SW, SH), Image.NEAREST); bd = ImageDraw.Draw(big)
    for i in range(n):
        x0 = (40 + i * 58) * 3; top = (190 - (i + 1) * 26) * 3
        if t - PIECE_AT[i] > .25: bd.text((x0 + 84, top + 39), PIECES[i].replace('+ ', ''), font=F(22), fill=G[3], anchor='mm')
    return big


def end_screen(t):
    lt = t - T_END
    im = Image.new('RGB', (SW, SH), G[3]); d = ImageDraw.Draw(im); a = ease(lt / .5)
    c0 = tuple(int(G[3][k] + (G[0][k] - G[3][k]) * a) for k in range(3))
    d.text((SW / 2, 130), 'START MESSY.', font=F(82), fill=c0, anchor='mm')
    if lt > 1.4: d.text((SW / 2, 230), 'it smooths out over time.', font=F(40), fill=G[1], anchor='mm')
    if lt > 3.0: d.text((SW / 2, 350), 'save this for 2027', font=F(40), fill=G[0], anchor='mm')
    if lt > 3.4: d.text((SW / 2, 410), 'what\u2019s your ONE goal?', font=F(40), fill=G[0], anchor='mm')
    if lt > 4.0: d.text((SW / 2, 520), '3 hour study with me on my channel', font=F(28), fill=G[1], anchor='mm')
    spr = SPR['reach'].resize((SPR['reach'].width * 3, SPR['reach'].height * 3), Image.NEAREST)
    if lt > .3: im.paste(spr, (40, SH - spr.height - 14 - int(abs(math.sin(t * 6)) * 8)), spr)
    return im


def wrap(s, n=30):
    words, out, cur = s.split(), [], ''
    for w in words:
        if len(cur) + len(w) + 1 > n and cur: out.append(cur); cur = w
        else: cur = (cur + ' ' + w).strip()
    return out + [cur]


def subtitle(im, t):
    """what the narrator says, in the game's text box"""
    d = ImageDraw.Draw(im)
    for i in range(len(LINES)):
        if i == 17: continue                      # the end card says it
        if T[i] - .1 <= t < END(i) + .45:
            a = ease(min(t - T[i] + .1, END(i) + .45 - t) / .15)
            ls = wrap(LINES[i]); size = 36; h = 50 * len(ls) + 24; y0 = 22
            mix = lambda c0, c1: tuple(int(c0[k] * a + c1[k] * (1 - a)) for k in range(3))
            w = max(d.textlength(l, font=F(size)) for l in ls) + 50
            d.rectangle((SW / 2 - w / 2, y0, SW / 2 + w / 2, y0 + h), fill=mix(G[0], G[3]))
            for j, l in enumerate(ls): d.text((SW / 2, y0 + 37 + j * 50), l, font=F(size), fill=mix(G[3], G[0]), anchor='mm')


def lcd(im, t):
    d = ImageDraw.Draw(im); X, Y, IW, IH = SR.IX, SR.IY, SR.IW, SR.IH
    d.rectangle((X, Y, X + IW, Y + IH), fill=G[3])
    d.rectangle((X + 120, Y + IH + 30, X + IW - 120, Y + IH + 75), fill=SR.CREAM)
    lab = 'STUDY WITH SABRI'
    if t < T_ACT:
        k = min(HOPS - 1, int((t - T_PLAY) / HOP + .5)) if t < T_ZOOM else min(51, HOPS - 1 + int((52 - HOPS) * ease((t - T_ZOOM) / 2.2)))
        n = WEEKS[max(0, k)]; lab = 'THIS WEEK'
        d.text((X + 40, Y + 60), f'WEEK {k + 1:02d}', font=F(44), fill=G[0], anchor='lm')
        d.text((X + IW - 40, Y + 60), f'{n}x', font=F(60), fill=G[0], anchor='rm')
        for i in range(6):
            x = X + 40 + i * 72; d.rectangle((x, Y + 110, x + 56, Y + 145), outline=G[0], width=4, fill=G[1] if i < n else G[3])
    elif t < T_HILL:
        kind = [k for k, a in ACTS if t >= a][-1]
        d.text((540, Y + 60), ACT_NAME[kind], font=F(46), fill=G[0], anchor='mm'); d.text((540, Y + 122), 'A WEEK', font=F(40), fill=G[1], anchor='mm'); lab = 'IMAGINE'
    elif t < T_SMALL:
        d.text((540, Y + 60), 'WEEK 52', font=F(44), fill=G[0], anchor='mm'); d.text((540, Y + 120), 'UP THE HILL', font=F(40), fill=G[1], anchor='mm')
    elif t < T_END:
        n = sum(1 for a in PIECE_AT if t >= a)
        d.text((X + 40, Y + 55), 'PIECES', font=F(40), fill=G[0], anchor='lm'); d.text((X + IW - 40, Y + 55), f'{n}/4', font=F(46), fill=G[0], anchor='rm')
        for i in range(4):
            x = X + 40 + i * 180; d.rectangle((x, Y + 100, x + 160, Y + 145), outline=G[0], width=4, fill=G[1] if i < n else G[3])
    else:
        d.text((540, Y + IH / 2), '2027', font=F(90), fill=G[0], anchor='mm')
    d.text((540, Y + IH + 52), lab, font=F(26), fill=SR.MAROON, anchor='mm')


def screen(t):
    if t < T_ACT or T_HILL <= t < T_SMALL: im = graph_screen(t)
    elif t < T_HILL: im = act_screen(t)
    elif t < T_END: im = small_screen(t); subtitle(im, t); return im
    else: return end_screen(t)
    im = im.resize((SW, SH), Image.NEAREST); subtitle(im, t); return im


def hop_times():
    return [(T_PLAY + k * HOP + .4, WEEKS[k + 1] - WEEKS[k]) for k in range(HOPS - 1)]


def audio(out):
    sr = 48000; n = int(LEN * sr)
    def load_s(name):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(name), '-t', str(LEN), '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'], capture_output=True).stdout
        a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768; return np.pad(a, (0, max(0, n - len(a))))[:n]
    snd = HERE / 'assets/sound'
    bed = load_s(snd / 'rain.m4a') * .3 + load_s(snd / 'fireplace.m4a') * .45 + load_s(snd / 'brown.m4a') * .25
    bed *= .02 / max(1e-6, np.sqrt((bed ** 2).mean())); fx = np.zeros(n); vo = np.zeros(n)
    def sq(f, L, gn=1., decay=8):
        t_ = np.arange(int(L * sr)) / sr
        return (np.sign(np.sin(2 * np.pi * f * t_)) * .5 + np.sin(2 * np.pi * f * t_) * .5) * np.exp(-t_ * decay) * gn
    def sweep(f0, f1, L, gn=1., decay=6):
        t_ = np.arange(int(L * sr)) / sr; f = np.linspace(f0, f1, len(t_))
        return np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t_ * decay) * gn
    def put(buf, at, sig):
        s = int(at * sr); e = min(n, s + len(sig)); buf[s:e] += sig[:e - s]
    for i in range(len(LINES)):
        v = load_s(VOICE / f'{i + 1:02d}.wav')[:int(DUR[i] * sr) + 10]
        put(vo, T[i], v)
    vo *= .16 / max(1e-6, np.sqrt((vo[np.abs(vo) > .01] ** 2).mean()))
    for at, dv in hop_times():
        put(fx, at, sweep(380, 620, .18, .7))
        if dv > 0: put(fx, at + .5, sq(988, .06, .8)); put(fx, at + .57, sq(1319, .2, .8))
        if dv < 0: put(fx, at + .5, sweep(500, 330, .25, .6))
    put(fx, T_SAD + .1, sweep(440, 260, .7, .6, 3))
    put(fx, T_ZOOM, sweep(200, 900, 2.2, .5, 1.5))
    for j, f in enumerate((523, 659, 784)): put(fx, T[5] + j * .12, sq(f, .2, .7))
    for kind, a in ACTS: put(fx, a, sq(784, .1, .6))
    for k in range(10): put(fx, T_HILL + .6 + k * (T_LOOK - T_HILL - 1) / 10, sq(700 + 30 * k, .04, .4, 40))
    put(fx, T_LOOK, sq(1047, .3, .8))
    for a in PIECE_AT: put(fx, a, sq(330, .12, .8, 20)); put(fx, a + .3, sweep(380, 620, .18, .6))
    for j, f in enumerate((523, 659, 784, 1047, 784, 1047)): put(fx, END(17) + .3 + j * .13, sq(f, .3 if j < 5 else .6, .9, 6))
    mix = bed + fx * .035 + vo
    fade = np.ones(n); a, b = int(.2 * sr), int(1.8 * sr); fade[:a] = np.linspace(0, 1, a); fade[-b:] = np.linspace(1, 0, b)
    mix = np.clip(mix * fade, -1, 1)
    with wave.open(str(out), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mix * 32767).astype(np.int16).tobytes())


def frame(t, base):
    im = base.copy(); d = ImageDraw.Draw(im)
    im.paste(g.scanlines(screen(t), .95), (SX, SY))
    pa = max([SR.press(t, at - .08) for at, _ in hop_times()] + [SR.press(t, a - .1) for a in PIECE_AT] + [0])
    SR.buttons(d, pa, 0); lcd(im, t)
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
