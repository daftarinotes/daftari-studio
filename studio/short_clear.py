"""Short: the clear water ring game, full screen (1080x1920). The whole phone is the see-through toy:
clear water, two rockets, ten rings, one round button at the bottom. It plays itself calmly while a
few lines appear: stop for a second / give your brain a break from scrolling / go do what you need to do.
Run: python studio/short_clear.py out.mp4 [stills]"""
import sys, math, random, subprocess, tempfile, wave
from pathlib import Path
import numpy as np
import cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import rings_sim as S
S.SW, S.SH = 540, 820                          # the sim, in half-size units (drawn 2x)
S.FLOOR = S.SH - 30
S.POLES[:] = [dict(x=S.SW * .3, base=S.SH - 40, h=330), dict(x=S.SW * .7, base=S.SH - 40, h=270)]
for p in S.POLES:
    p['top'] = p['base'] - p['h']; p['nose'] = p['top'] - 62 * S.RS; p['body_bot'] = p['top'] + 11 * S.RS; p['stack'] = []
S.JX = [S.SW / 2 - 6, S.SW / 2 + 6]            # one jet, in the middle under the button
import rings as R
import spacesound as SS

W, H, FPS = 1080, 1920, 24
K = 2                                           # sim to screen
WH = S.SH * K                                   # the water ends here; the clear base with the button is below
HERE = Path(__file__).resolve().parent
SANS = str(HERE / 'assets/fonts/DejaVuSans-Bold.ttf')
R.TH = dict(R.THEMES['rings-space'])
S.COLS[:] = R.TH['rings']
NAVY = (255, 255, 255)
LINES = [(3.0, 'stop for a second.'), (7.5, 'give your brain a break'), (8.6, 'from scrolling.'), (14.0, 'go do what you'), (15.0, 'need to do.')]
PRESS_AT = [.8, 3.6, 6.4, 9.0, 11.6, 14.0, 16.4, 18.6]
PLAN = [True, True, False, True, True, True, True, True]
LEN = 23.0


def steer(sim, tg, dt):
    r = tg['ring']; p = S.POLES[tg['pole']]; gx = p['x'] + tg['off']; u = sim.t - tg['t0']
    if r.caught is not None: return
    side = -1 if r.x < p['x'] else 1
    if not tg.get('top'):
        if r.y > p['nose'] - 70 and u < 2.4:
            r.vy += (-300 - r.vy) * min(1, dt * 5)
            r.vx += ((p['x'] + side * 70 - r.x) * 1.5 - r.vx) * min(1, dt * 4)
        else: tg['top'] = True
    if tg.get('top'):
        r.vx += ((gx - r.x) * 3 - r.vx) * min(1, dt * 5)
        r.vy = min(r.vy + 500 * dt, 150) if r.y < p['nose'] - 12 or abs(r.x - gx) < 6 else r.vy * .85
        r.ang += (-r.ang) * min(1, dt * 4); r.w *= .85


def simulate():
    sim = S.Sim(10, seed=7); rnd = random.Random(3); dt = 1 / (FPS * 2); t = 0; frames = []; ev = []; k = 0; cur = None
    while t < LEN:
        for _ in range(2):
            if k < len(PRESS_AT) and t >= PRESS_AT[k]:
                free = [r for r in sim.rings if r.caught is None]
                pole = k % 2; p = S.POLES[pole]
                ring = min(free, key=lambda r: abs(r.x - p['x']) + (S.FLOOR - r.y))
                ok = PLAN[k]
                tg = dict(ring=ring, pole=pole, off=0 if ok else rnd.choice([-1, 1]) * rnd.uniform(26, 30), t0=sim.t)
                cur = (t, 1 - pole, tg); k += 1; ev.append((t, 'bubL'))
            if cur:
                a = R.press_amt(t - cur[0]) * .32; sim.press = [a, 0] if cur[1] == 0 else [0, a]; steer(sim, cur[2], dt)
                if t - cur[0] > 2.6: cur = None; sim.press = [0, 0]
            n0 = sim.landed(); sim.step(dt); t += dt
            if sim.landed() > n0: ev.append((t, 'ringland'))
        frames.append(dict(rings=[(r.i, r.x, r.y, r.ang, r.spin, r.flat, r.caught, r.col) for r in sim.rings],
                           bubbles=[b[:] for b in sim.bubbles], press=max(sim.press)))
    return frames, ev


class Ring: pass


def to_img(surf):
    """cairo keeps colours premultiplied by alpha: undo that so see-through layers stay light"""
    a = np.frombuffer(bytes(surf.get_data()), np.uint8).reshape(surf.get_height(), surf.get_width(), 4).astype(np.float32)
    al = a[..., 3:4]; rgb = np.where(al > 0, a[..., [2, 1, 0]] * 255 / np.maximum(al, 1), 0)
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), al], -1).astype(np.uint8), 'RGBA')


def back():
    """the clear toy: pale water, soft caustic light, the plastic rim and base (made once)"""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
    g = cairo.LinearGradient(0, 0, 0, H)
    s0, s1 = [c / 255 for c in R.TH['sky0']], [c / 255 for c in R.TH['sky1']]
    g.add_color_stop_rgb(0, *s0); g.add_color_stop_rgb(1, *s1)
    cr.set_source(g); cr.paint()
    rnd = random.Random(5)
    for (x, y, r, col) in ((250, 520, 330, '#B79AFF'), (820, 980, 300, '#FF9AD1'), (300, 1350, 260, '#7FB8FF'), (860, 300, 200, '#7FE7FF')):
        c = R.hexc(col); rg = cairo.RadialGradient(x, y, 0, x, y, r); rg.add_color_stop_rgba(0, c[0], c[1], c[2], .22); rg.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
        cr.set_source(rg); cr.arc(x, y, r, 0, 7); cr.fill()
    for i in range(120):                                                  # stars
        cr.arc(rnd.uniform(0, W), rnd.uniform(0, WH), rnd.uniform(1, 2.6), 0, 7); cr.set_source_rgba(1, 1, 1, rnd.uniform(.3, .8)); cr.fill()
    # the clear base under the water
    cr.rectangle(0, WH, W, H - WH); cr.set_source_rgba(.5, .6, .9, .18); cr.fill()
    cr.move_to(0, WH); cr.line_to(W, WH); cr.set_source_rgba(1, 1, 1, .8); cr.set_line_width(5); cr.stroke()
    cr.move_to(0, WH + 8); cr.line_to(W, WH + 8); cr.set_source_rgba(.1, .12, .3, .5); cr.set_line_width(3); cr.stroke()
    return to_img(surf)


def front(press):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
    # the one button: a clear pink dome
    bx, by = W / 2, WH + (H - WH) / 2 + 6 * press
    cr.arc(bx, WH + (H - WH) / 2 + 14, 108, 0, 7); cr.set_source_rgba(0, 0, 0, .3); cr.fill()
    rg = cairo.RadialGradient(bx - 34, by - 40, 10, bx, by, 104)
    a = .78 - .1 * press
    rg.add_color_stop_rgba(0, 1, .55, .5, a + .1); rg.add_color_stop_rgba(1, .82, .16, .18, a + .1)
    cr.arc(bx, by, 100, 0, 7); cr.set_source(rg); cr.fill()
    cr.arc(bx, by, 100, 0, 7); cr.set_source_rgba(1, 1, 1, .7); cr.set_line_width(4); cr.stroke()
    cr.save(); cr.translate(bx - 36, by - 44); cr.scale(1.4, .8); cr.arc(0, 0, 22, 0, 7); cr.restore(); cr.set_source_rgba(1, 1, 1, .55); cr.fill()
    # plastic rim and shine over everything
    R.rrect(cr, 10, 10, W - 20, H - 20, 70); cr.set_line_width(20); cr.set_source_rgba(1, 1, 1, .35); cr.stroke()
    R.rrect(cr, 26, 26, W - 52, H - 52, 58); cr.set_line_width(3); cr.set_source_rgba(1, 1, 1, .6); cr.stroke()
    for (x0, w_) in ((260, 110), (420, 34)):
        cr.move_to(x0, 0); cr.line_to(x0 + w_, 0); cr.line_to(x0 + w_ - 700, H); cr.line_to(x0 - 700, H); cr.close_path()
        cr.set_source_rgba(1, 1, 1, .07); cr.fill()
    cr.select_font_face('DejaVu Sans', 0, 1); cr.set_font_size(26); cr.set_source_rgba(.8, .85, 1, .6)
    t = 'DAFTARI NOTES'; e = cr.text_extents(t); cr.move_to(W - 60 - e[2], H - 60); cr.show_text(t)
    return to_img(surf)


def water_scene(fr, t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, WH); cr = cairo.Context(surf)
    w = 2 * math.pi / R.IDLE
    for k in range(7):                                                   # moving light ripples
        y0 = 120 + k * 230; cr.move_to(0, y0)
        for x in range(0, W + 40, 40):
            cr.line_to(x, y0 + 22 * math.sin(x / 150 + w * t + k) + 10 * math.sin(x / 60 - 2 * w * t))
        cr.set_line_width(46); cr.set_source_rgba(1, 1, 1, .045); cr.stroke()
    cr.scale(K, K)
    rings = []
    for (i, x, y, ang, spin, flat, caught, col) in fr['rings']:
        r = Ring(); r.i, r.x, r.y, r.ang, r.spin, r.flat, r.caught, r.col = i, x, y, ang, spin, flat, caught, col
        if caught is None:                                               # drift a little in the water
            ph = i * 1.7; r.x += 5 * math.sin(w * t + ph); r.y -= 4 * abs(math.sin(w * t * .5 + ph)); r.ang += .1 * math.sin(w * t + ph)
        rings.append(r)
    for r in rings: R.ring_half(cr, r, False)
    for p in S.POLES: R.rocket(cr, p)
    for r in rings: R.ring_half(cr, r, True)
    for b in fr['bubbles']:
        cr.arc(b[0], b[1], b[4] * .8, 0, 7); cr.set_source_rgba(1, 1, 1, max(0, .85 - b[5] * .3)); cr.set_line_width(1.2); cr.stroke()
    rnd = random.Random(8)
    for i in range(40):                                                  # tiny specks drifting up
        x0, y0, sz = rnd.uniform(0, S.SW), rnd.uniform(0, S.SH), rnd.uniform(.8, 2)
        y = (y0 - (t / R.IDLE) * S.SH * .15 * (1 + i % 3)) % S.SH
        cr.arc(x0 + 3 * math.sin(w * t + i), y, sz, 0, 7); cr.set_source_rgba(1, 1, 1, .5); cr.fill()
    return to_img(surf)


_text_cache = {}


def text_layer(t):
    key = tuple(round(min(1, max(0, (t - a) / .9)), 2) for a, _ in LINES)
    if key in _text_cache: return _text_cache[key]
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ys = {0: 330, 1: 470, 2: 545, 3: 690, 4: 765}
    for j, ((a, s), al) in enumerate(zip(LINES, key)):
        if al <= 0: continue
        f = ImageFont.truetype(SANS, 74 if j == 0 else 62)
        d.text((W / 2, ys[j] + (1 - al) * 18), s, font=f, fill=NAVY + (int(255 * al),), anchor='mm')
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); glow.putalpha(im.getchannel('A').filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * .9)))
    white = Image.new('RGBA', (W, H), (20, 24, 60, 0)); white.putalpha(glow.getchannel('A'))
    out = Image.alpha_composite(white, im); _text_cache.clear(); _text_cache[key] = out
    return out


def audio(ev, out):
    sr = SS.SR; n = int(LEN * sr)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(HERE / 'assets/sound/brown.m4a'), '-t', str(LEN), '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'], capture_output=True).stdout
    bed = np.frombuffer(raw, np.int16).astype(np.float32) / 32768; bed = np.pad(bed, (0, max(0, n - len(bed))))[:n]
    bed *= .022 / max(1e-6, np.sqrt((bed ** 2).mean())); fx = np.zeros(n)
    for t, kind in ev:
        s = SS._snd(kind); s = s / max(1e-6, np.abs(s).max()) * (.09 if kind == 'bubL' else .06)
        i = int(t * sr); e = min(n, i + len(s)); fx[i:e] += s[:e - i]
    mix = bed + fx
    fade = np.ones(n); a, b = int(.4 * sr), int(2 * sr); fade[:a] = np.linspace(0, 1, a); fade[-b:] = np.linspace(1, 0, b)
    mix = np.clip(mix * fade, -1, 1)
    with wave.open(str(out), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mix * 32767).astype(np.int16).tobytes())


def main(out, stills=None):
    frames, ev = simulate(); bg = back(); fronts = {}
    def frame(i):
        fr = frames[i]; t = i / FPS
        im = bg.copy(); im.alpha_composite(water_scene(fr, t), (0, 0))
        key = round(fr['press'] * 4)
        if key not in fronts: fronts[key] = front(key / 4)
        im.alpha_composite(fronts[key]); im.alpha_composite(text_layer(t))
        return im.convert('RGB')
    if stills:
        for t in stills: frame(min(len(frames) - 1, int(t * FPS))).save(f'{out}_{t:.1f}.jpg', quality=88)
        print('landed', sum(1 for e in ev if e[1] == 'ringland')); return
    tmp = Path(tempfile.mkdtemp()); audio(ev, tmp / 'a.wav')
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-i', str(tmp / 'a.wav'), '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p',
                            '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(len(frames)): enc.stdin.write(frame(i).tobytes())
    enc.stdin.close(); enc.wait()


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == 'stills':
        main(sys.argv[1], [1.4, 4.5, 10.0, 16.0, 22.0])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else 'short_clear.mp4')
