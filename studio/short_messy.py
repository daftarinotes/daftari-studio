"""Short: start messy (game style, 1080x1920). The retro console again. Too many goals? Pick one, start tiny.
Pixel Sabri hops along a bar graph of times-a-week (1, 2, back to 1, 2, 2, try 3, back to 2 ...). Zoomed in it
feels stuck; then the camera zooms out to the whole of 2027 and the messy line is clearly going up.
Run: python studio/short_messy.py out.mp4 [stills]"""
import sys, math, random, subprocess, tempfile, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import short_retro as SR
import gameroom as g
import gameroom_pixels as px

W, H, FPS = 1080, 1920, 24
HERE = Path(__file__).resolve().parent
F = SR.F
G = SR.LCDG                                  # darkest .. lightest
SX, SY, SW, SH = SR.SX, SR.SY, SR.SW, SR.SH
IW_, IH_ = 300, 205                          # the screen's pixel size (shown x3)

WEEKS = [1, 2, 1, 2, 2, 2, 3, 2, 2, 3, 3, 3,
         3, 2, 3, 3, 3, 2, 3, 3, 4, 3, 3, 4, 3, 4, 4, 3, 4, 4, 2, 4, 4, 5, 4, 4,
         4, 5, 4, 5, 5, 3, 5, 5, 5, 4, 5, 5, 6, 5, 5, 6]
NOTES = {0: 'once this week. it counts.', 1: 'twice!', 2: 'back to 1. that\u2019s ok.', 3: 'keep it at 2.',
         6: 'try 3?', 7: 'back to 2. still fine.', 9: '3 again...', 10: '3 feels right. stay.'}

T_START, T_GOALS, T_TINY, T_PLAY = 0, 1.8, 6.0, 9.2
HOP = 1.0                                    # seconds per week while playing
T_ZOOM = T_PLAY + 12 * HOP + .4              # zoom out starts
T_ZOOMED = T_ZOOM + 3.0
T_END = T_ZOOMED + 4.2
LEN = T_END + 5.0

BW = 44; LH = 24; GROUND = 196               # world units: one week wide, one level tall


def ease(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)


def sprite(name):
    im = px.pose(name).convert('RGB'); a = np.array(im)
    m = ~np.all(a == np.array(G[3]), -1)
    rgba = np.dstack([a, (m * 255).astype(np.uint8)]); out = Image.fromarray(rgba, 'RGBA')
    return out.crop(out.getbbox())
STAND, JUMP = sprite('breathe'), sprite('reach')


def sabri_pos(t):
    """world x of Sabri's feet centre, her height, and whether she's in the air"""
    u = (t - T_PLAY) / HOP
    if u < 0: return BW * .5, WEEKS[0] * LH, False
    k = min(11, int(u)); f = u - k
    x0, y0 = (k + .5) * BW, WEEKS[k] * LH
    if k >= 11 or f < .45: return x0, y0, False
    j = (f - .45) / .55; x1, y1 = (k + 1.5) * BW, WEEKS[k + 1] * LH
    x = x0 + (x1 - x0) * j; y = y0 + (y1 - y0) * j + math.sin(j * math.pi) * 30
    return x, y, True


def graph_screen(t):
    im = Image.new('RGB', (IW_, IH_), G[3]); d = ImageDraw.Draw(im)
    z = ease((t - T_ZOOM) / (T_ZOOMED - T_ZOOM)) if t > T_ZOOM else 0.
    sx = 1 + (262 / (52 * BW) - 1) * z; sy = 1 + (.55 - 1) * z
    hx, hy, air = sabri_pos(min(t, T_ZOOM))
    camx = (hx - 110) * (1 - z) + (-30 / sx) * z * 0      # follow Sabri, then pin week 1 to the left
    ox = -camx * sx * (1 - z) + 26 * z
    gy = GROUND - 8 * z
    shown = 12 if t < T_ZOOM else 12 + int(40 * ease((t - T_ZOOM) / 2.4))
    for i in range(min(52, shown)):
        x0 = ox + i * BW * sx; x1 = ox + (i + 1) * BW * sx
        if x1 < -2 or x0 > IW_ + 2: continue
        top = gy - WEEKS[i] * LH * sy
        done = (t - T_PLAY) / HOP >= i - .2 or t > T_ZOOM
        d.rectangle((x0, top, x1 - (1 if sx > .5 else 0), gy), fill=G[2] if done else G[3], outline=G[1] if sx > .5 else None)
        d.line((x0, top, x1, top), fill=G[0], width=3 if sx > .5 else 2)
        if i > 0:
            pt = gy - WEEKS[i - 1] * LH * sy; d.line((x0, pt, x0, top), fill=G[0], width=2)
    d.line((0, gy, IW_, gy), fill=G[0], width=2)
    if z < .5:                                                          # level marks on the left
        for lv in (1, 2, 3):
            yy = gy - lv * LH * sy; d.text((4, yy - 5), f'{lv}x', font=F(10), fill=G[1])
    if t > T_ZOOMED - .6:                                              # the smooth trend over the year
        a = ease((t - T_ZOOMED + .6) / 1.6); n = int(52 * a)
        ma = np.convolve(np.pad(WEEKS, 5, mode='edge'), np.ones(11) / 11, 'valid')
        pts = [(ox + (i + .5) * BW * sx, gy - ma[i] * LH * sy - 10) for i in range(max(2, n))]
        d.line(pts, fill=(196, 72, 60), width=4, joint='curve')
    if z < .9:                                                          # Sabri
        spr = JUMP if air else STAND
        x = ox + hx * sx - spr.width / 2; y = gy - hy * sy - spr.height + 1
        im.paste(spr, (int(x), int(y)), spr)
    return im


def text_card(lines, t, start):
    """lines on the dark screen, typed"""
    im = Image.new('RGB', (SW, SH), g.INK); d = ImageDraw.Draw(im)
    tot = 0
    for (y, s, size, col) in lines:
        n = int(max(0, t - start) * 34) - tot
        d.text((SW / 2, y), s[:max(0, n)], font=F(size), fill=col, anchor='mm'); tot += len(s)
    return im


GOALS = ['GYM 5X A WEEK', 'READ 50 BOOKS', 'WAKE UP AT 5AM', 'JOURNAL DAILY', 'STUDY 4 HOURS', 'NO SUGAR', 'LEARN FRENCH', 'RUN A MARATHON']


def goals_screen(t):
    im = Image.new('RGB', (SW, SH), g.INK); d = ImageDraw.Draw(im); lt = t - T_GOALS
    d.text((SW / 2, 50), 'TOO MANY GOALS?', font=F(46), fill=g.GOLD, anchor='mm')
    for i, s in enumerate(GOALS):
        a = lt - .15 - i * .16
        if a < 0: continue
        x = 120 + (i % 2) * 360; y = 130 + (i // 2) * 72
        keep = s == 'READ 50 BOOKS'
        gone = lt > 2.4 and not keep
        if gone:
            fall = (lt - 2.4 - (i * .05)) * 900
            if fall > 0: y += fall * (lt - 2.4)
        col = (200, 200, 200) if not keep else g.BLUE
        d.text((x, y), s, font=F(30), fill=col, anchor='lm')
    if lt > 3.0:
        a = ease((lt - 3.0) / .4)
        d.text((SW / 2, 480), 'PICK ONE.', font=F(64), fill=tuple(int(c * a) for c in g.GOLD), anchor='mm')
    return im


def tiny_screen(t):
    lt = t - T_TINY
    return text_card([(110, 'GOAL: READ', 54, g.BLUE), (230, 'START TINY', 62, g.GOLD), (330, '2 pages a day.', 40, (230, 230, 230)),
                      (395, 'or 2 minutes.', 40, (230, 230, 230)), (500, 'and start messy.', 36, (255, 150, 160))], t, T_TINY)


def end_screen(t):
    lt = t - T_END
    im = Image.new('RGB', (SW, SH), G[3]); d = ImageDraw.Draw(im)
    a = ease(lt / .5)
    c0 = tuple(int(G[3][k] + (G[0][k] - G[3][k]) * a) for k in range(3))
    d.text((SW / 2, 150), 'START MESSY.', font=F(80), fill=c0, anchor='mm')
    if lt > .6: d.text((SW / 2, 255), 'it smooths out over time.', font=F(40), fill=G[1], anchor='mm')
    if lt > 1.4: d.text((SW / 2, 380), 'save this for 2027', font=F(40), fill=G[0], anchor='mm')
    if lt > 1.8: d.text((SW / 2, 440), 'what\u2019s your ONE goal?', font=F(40), fill=G[0], anchor='mm')
    if lt > 2.4: d.text((SW / 2, 540), '3 hour study with me on my channel', font=F(28), fill=G[1], anchor='mm')
    return im


def caption(im, t):
    """the line over the game: notes while playing, then the zoom-out message"""
    d = ImageDraw.Draw(im)
    def box(s, a, y=54):
        w = d.textlength(s, font=F(38)) + 50
        d.rectangle((SW / 2 - w / 2, y - 34, SW / 2 + w / 2, y + 34), fill=tuple(int(G[0][k] * a + G[3][k] * (1 - a)) for k in range(3)))
        d.text((SW / 2, y), s, font=F(38), fill=tuple(int(G[3][k] * a + G[0][k] * (1 - a)) for k in range(3)), anchor='mm')
    if T_PLAY <= t < T_ZOOM:
        u = (t - T_PLAY) / HOP; k = int(u)
        keys = [i for i in NOTES if i <= k]
        if keys:
            i = max(keys); a = ease((u - i) / .25) if u - i < 2.2 else ease(1 - (u - i - 2.2) / .25)
            if a > 0: box(NOTES[i], a)
        if 4 <= u < 6.2: box('feels like you\u2019re stuck?', ease(min(u - 4, 6.2 - u) / .25), 140)
    elif T_ZOOM <= t < T_END:
        lt = t - T_ZOOM
        if lt < 2.2: box('now zoom out...', ease(min(lt, 2.2 - lt) / .3))
        elif lt < 4.6: box('messy up close.', ease(min(lt - 2.2, 4.6 - lt) / .3))
        else: box('going up from far away.', ease(min(lt - 4.6, 7.2 - lt) / .3))


def lcd(im, t):
    d = ImageDraw.Draw(im)
    d.rectangle((SR.IX, SR.IY, SR.IX + SR.IW, SR.IY + SR.IH), fill=G[3])
    d.rectangle((SR.IX + 150, SR.IY + SR.IH + 30, SR.IX + SR.IW - 150, SR.IY + SR.IH + 75), fill=SR.CREAM)
    d.text((540, SR.IY + SR.IH + 52), 'THIS WEEK', font=F(26), fill=SR.MAROON, anchor='mm')
    if t < T_TINY: return
    if t < T_PLAY:
        d.text((540, SR.IY + 60), 'GOAL: READ', font=F(44), fill=G[0], anchor='mm')
        d.text((540, SR.IY + 120), '2 PAGES', font=F(36), fill=G[1], anchor='mm'); return
    if t < T_ZOOM:
        k = min(11, int((t - T_PLAY) / HOP + .55))
    else:
        k = 11 + int(40 * ease((t - T_ZOOM) / 2.4))
    n = WEEKS[k]
    d.text((SR.IX + 40, SR.IY + 60), f'WEEK {k + 1:02d}', font=F(44), fill=G[0], anchor='lm')
    d.text((SR.IX + SR.IW - 40, SR.IY + 60), f'{n}x', font=F(60), fill=G[0], anchor='rm')
    for i in range(6):                                   # little bars for the times this week
        x = SR.IX + 40 + i * 72
        d.rectangle((x, SR.IY + 110, x + 56, SR.IY + 145), outline=G[0], width=4, fill=G[1] if i < n else G[3])


def screen(t):
    if t < T_GOALS:
        im = SR.newgame(t); d = ImageDraw.Draw(im); d.rectangle((0, 500, SW, 560), fill=g.INK)
        d.text((SW / 2, 530), '1 goal  ·  start messy', font=F(30), fill=(200, 200, 200), anchor='mm'); return im
    if t < T_TINY: return goals_screen(t)
    if t < T_PLAY: return tiny_screen(t)
    if t < T_END: im = graph_screen(t).resize((SW, SH), Image.NEAREST); caption(im, t); return im
    return end_screen(t)


def hops():
    out = []
    for k in range(11): out.append((T_PLAY + k * HOP + .45, WEEKS[k + 1] - WEEKS[k]))
    return out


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
    def sweep(f0, f1, L, gn=1.):
        t_ = np.arange(int(L * sr)) / sr; f = np.linspace(f0, f1, len(t_))
        return np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t_ * 6) * gn
    def put(at, sig):
        s = int(at * sr); e = min(n, s + len(sig)); fx[s:e] += sig[:e - s]
    put(1.2, sq(523, .12)); put(1.3, sq(784, .25))
    for i in range(len(GOALS)): put(T_GOALS + .15 + i * .16, sq(1200, .03, .3, 50))
    put(T_GOALS + 2.4, sweep(600, 200, .6, .6)); put(T_GOALS + 3.0, sq(988, .08)); put(T_GOALS + 3.08, sq(1319, .3))
    for at, dv in hops():
        put(at, sweep(380, 620, .18, .7))                                     # hop
        if dv > 0: put(at + .55, sq(988, .06, .8)); put(at + .62, sq(1319, .2, .8))   # up a level
        if dv < 0: put(at + .55, sweep(500, 330, .25, .6))                    # gently down
    put(T_ZOOM, sweep(200, 900, 2.2, .5))
    for j, f in enumerate((523, 659, 784, 1047, 784, 1047)):
        put(T_END + .2 + j * .13, sq(f, .3 if j < 5 else .6, .9, 6))
    mix = bed + fx * .05
    fade = np.ones(n); a, b = int(.4 * sr), int(1.8 * sr); fade[:a] = np.linspace(0, 1, a); fade[-b:] = np.linspace(1, 0, b)
    mix = np.clip(mix * fade, -1, 1)
    with wave.open(str(out), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mix * 32767).astype(np.int16).tobytes())


def frame(t, base):
    im = base.copy(); d = ImageDraw.Draw(im)
    im.paste(g.scanlines(screen(t), .95), (SX, SY))
    pa = max([SR.press(t, at - .08) for at, _ in hops()] + [0])
    SR.buttons(d, pa, SR.press(t, 1.15)); lcd(im, t)
    return im


def main(out, stills=None):
    base = SR.body()
    if stills:
        for t in stills: frame(t, base).save(f'{out}_{t:.1f}.jpg', quality=88)
        return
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
