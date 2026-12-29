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
S.SW, S.SH = 490, 750                          # the sim, in half-size units (drawn 2x inside the water window)
S.FLOOR = S.SH - 28
S.POLES[:] = [dict(x=S.SW * .3, base=S.SH - 36, h=225), dict(x=S.SW * .7, base=S.SH - 36, h=190)]
for p in S.POLES:
    p['top'] = p['base'] - p['h']; p['nose'] = p['top'] - 62 * S.RS; p['body_bot'] = p['top'] + 11 * S.RS; p['stack'] = []
S.JX = [S.SW / 2 - 6, S.SW / 2 + 6]            # one jet, in the middle under the button
import rings as R
import spacesound as SS

W, H, FPS = 1080, 1920, 24
K = 2                                           # sim to screen
WX, WY = 50, 60                                 # the water window inside the toy
WW, WH = S.SW * K, S.SH * K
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


def space_card():
    """the printed pixel space card behind the water, like the first Space Rings game"""
    Sc = 10; w, h = WW // Sc + 1, WH // Sc + 1; r = random.Random(3); TH = R.TH
    yy, xx = np.mgrid[0:h, 0:w]
    k = (yy / h)[..., None]; img = (np.array(TH['sky0']) * (1 - k) + np.array(TH['sky1']) * k).astype(np.uint8)
    for (fx, fy, rad, col) in ((.25, .42, 26, (120, 70, 160)), (.78, .62, 22, (170, 70, 130)), (.3, .8, 18, (60, 90, 170))):
        d = ((xx - fx * w) ** 2 + (yy - fy * h) ** 2) / rad ** 2
        m = (d < 1) & (((xx + yy) % 2 == 0) | (d < .45)); img[m] = (img[m] * .45 + np.array(col) * .55).astype(np.uint8)
    for _ in range(110):
        x, y = r.randrange(w), r.randrange(h); img[y, x] = r.choice([(255, 255, 255), (190, 230, 255), (255, 230, 160)])
    for _ in range(9):
        x, y = r.randrange(4, w - 4), r.randrange(4, h - 4); c = r.choice([(255, 255, 255), (127, 231, 255), (255, 154, 209), (255, 214, 107)])
        for dx, dy in [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]:
            img[y + dy, x + dx] = c
    def disc(cx, cy, rad, c0, c1):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2); m = d <= rad; sh = ((xx - cx) + (yy - cy)) / rad
        img[m & (sh <= .3)] = c0; img[m & (sh > .3)] = c1
    disc(w - 18, 24, 9, (232, 170, 90), (162, 119, 63))
    for a in np.linspace(0, 2 * math.pi, 200):
        x = int(w - 18 + math.cos(a) * 15); y = int(24 + math.sin(a) * 4)
        if 0 <= x < w and (math.sin(a) > 0 or ((x - (w - 18)) ** 2 + (y - 24) ** 2) > 81): img[y, x] = (240, 220, 170)
    disc(14, 22, 7, (98, 150, 224), (58, 96, 170))
    t = R.bitmap('SPACE RINGS'); th_, tw = t.shape; ox = (w - tw) // 2; oy = 6
    img[oy + 1:oy + 1 + th_, ox + 1:ox + 1 + tw][t] = TH['title_sh']; img[oy:oy + th_, ox:ox + tw][t] = TH['title']
    im = Image.fromarray(img).resize((w * Sc, h * Sc), Image.NEAREST).crop((0, 0, WW, WH)).convert('RGBA')
    tint = Image.new('RGBA', (WW, WH), tuple(int(v * 255) for v in R.hexc(TH['water'])[:3]) + (36,))
    return Image.alpha_composite(im, tint)


def back():
    """the toy: navy plastic body with little printed rings and bubbles, the bezel, and the space card"""
    TH = R.TH
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
    g = cairo.LinearGradient(0, 0, 0, H); c0, c1 = R.hexc(TH['body0']), R.hexc(TH['body1'])
    g.add_color_stop_rgb(0, *c0[:3]); g.add_color_stop_rgb(1, *c1[:3]); cr.set_source(g); cr.paint()
    rnd = random.Random(4)
    for i in range(16):                                              # printed rings on the plastic, below the window
        x, y = rnd.uniform(40, W - 40), rnd.uniform(WY + WH + 50, H - 40)
        if abs(x - W / 2) < 170: continue
        cr.save(); cr.translate(x, y); cr.rotate(rnd.uniform(0, 3)); cr.scale(1, rnd.uniform(.3, 1)); cr.arc(0, 0, 18, 0, 7)
        cr.set_line_width(6); cr.set_source_rgba(*R.hexc(rnd.choice(TH['rings']), .5)); cr.stroke(); cr.restore()
    for i in range(40):
        x, y = rnd.uniform(30, W - 30), rnd.uniform(WY + WH + 40, H - 30)
        cr.arc(x, y, rnd.uniform(2, 5), 0, 7); cr.set_source_rgba(1, 1, 1, .3); cr.set_line_width(1.4); cr.stroke()
    R.rrect(cr, WX - 18, WY - 18, WW + 36, WH + 36, 46); cr.set_source_rgba(*R.hexc(TH['bezel'])); cr.fill()
    R.rrect(cr, WX - 18, WY - 18, WW + 36, WH + 36, 46); cr.set_source_rgba(1, 1, 1, .22); cr.set_line_width(3); cr.stroke()
    cr.select_font_face('DejaVu Sans', 0, 1); cr.set_font_size(28); cr.set_source_rgba(*R.hexc(TH['label']))
    for t, x in (('STUDY WITH', 200), ('SABRI', 200), ('DAFTARI', W - 200), ('NOTES', W - 200)):
        y = WY + WH + 150 + (38 if t in ('SABRI', 'NOTES') else 0)
        e = cr.text_extents(t); cr.move_to(x - e[2] / 2, y); cr.show_text(t)
    img = to_img(surf)
    m = Image.new('L', (WW, WH), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, WW - 1, WH - 1), 30, fill=255)
    img.paste(space_card(), (WX, WY), m)
    return img


BTN = (W // 2, WY + WH + 170)


def front(press):
    """the red button (pressed by 0..1) and the thick clear plastic edge"""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
    bx, by0 = BTN; pv = press; by = by0 + 10 * pv
    cr.arc(bx, by0 + 24, 116, 0, 7); cr.set_source_rgba(0, 0, 0, .22); cr.fill()
    cr.arc(bx, by0 + 12, 114, 0, 7); cr.set_source_rgba(.85, .2, .2, .55); cr.fill()
    c = (.86, .19, .2); dk = 1 - .12 * pv; c = tuple(v * dk for v in c)
    gr = cairo.RadialGradient(bx - 36, by - 42, 10, bx, by, 108)
    gr.add_color_stop_rgba(0, min(1, c[0] + .2), min(1, c[1] + .25), min(1, c[2] + .25), 1); gr.add_color_stop_rgba(1, c[0] * .78, c[1] * .78, c[2] * .78, 1)
    cr.arc(bx, by, 104, 0, 7); cr.set_source(gr); cr.fill()
    cr.arc(bx - 34, by - 40, 27, 0, 7); cr.set_source_rgba(1, 1, 1, .45); cr.fill()
    # the toy's moulded edge: a wide soft light rim, like thick clear plastic
    R.rrect(cr, 0, 0, W, H, 90); cr.set_line_width(44); cr.set_source_rgba(1, 1, 1, .2); cr.stroke()
    R.rrect(cr, 22, 22, W - 44, H - 44, 72); cr.set_line_width(4); cr.set_source_rgba(1, 1, 1, .45); cr.stroke()
    return to_img(surf)


def water_scene(fr, t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, WW, WH); cr = cairo.Context(surf)
    w = 2 * math.pi / R.IDLE
    cr.scale(K, K)
    rings = []
    for (i, x, y, ang, spin, flat, caught, col) in fr['rings']:
        r = Ring(); r.i, r.x, r.y, r.ang, r.spin, r.flat, r.caught, r.col = i, x, y, ang, spin, flat, caught, col
        if caught is None:
            ph = i * 1.7; r.x += 4 * math.sin(w * t + ph); r.y -= 3 * abs(math.sin(w * t * .5 + ph)); r.ang += .08 * math.sin(w * t + ph)
        rings.append(r)
    for r in rings: R.ring_half(cr, r, False)
    for p in S.POLES: R.rocket(cr, p)
    for r in rings: R.ring_half(cr, r, True)
    for b in fr['bubbles']:
        cr.arc(b[0], b[1], b[4] * .8, 0, 7); cr.set_source_rgba(1, 1, 1, max(0, .85 - b[5] * .3)); cr.set_line_width(1.2); cr.stroke()
    return to_img(surf)


_text_cache = {}


def text_layer(t):
    key = tuple(round(min(1, max(0, (t - a) / .9)), 2) for a, _ in LINES)
    if key in _text_cache: return _text_cache[key]
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ys = {0: 430, 1: 560, 2: 632, 3: 760, 4: 832}
    for j, ((a, s), al) in enumerate(zip(LINES, key)):
        if al <= 0: continue
        f = ImageFont.truetype(SANS, 74 if j == 0 else 62)
        d.text((W / 2, ys[j] + (1 - al) * 18), s, font=f, fill=NAVY + (int(255 * al),), anchor='mm')
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); glow.putalpha(im.getchannel('A').filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * .9)))
    white = Image.new('RGBA', (W, H), (14, 18, 46, 0)); white.putalpha(glow.getchannel('A'))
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
        im = bg.copy(); im.alpha_composite(water_scene(fr, t), (WX, WY))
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
