"""Short: just playing Space Rings (1080x1920, vertical). The water ring toss toy held upright:
the space screen on top, the two big air buttons below. Each press sends a ring up; ten land (two near
misses on the way), a counter ticks up, and the last ring gets a little ALL RINGS! moment.
Run: python studio/short_rings.py out.mp4 [stills]"""
import sys, math, random, subprocess, tempfile, wave
from pathlib import Path
import numpy as np
import cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont

import rings as R
import rings_sim as S
import spacesound as SS

W, H, FPS = 1080, 1920, 24
HERE = Path(__file__).resolve().parent
R.use_theme('rings-space'); TH = R.TH
SCALE = 1000 / S.SW
SX, SY = 40, 330
SWv, SHv = 1000, round(S.SH * SCALE)
BTN = [(290, 1340), (790, 1340)]
SANS = str(HERE / 'assets/fonts/DejaVuSans-Bold.ttf')
def F(s): return ImageFont.truetype(SANS, s)

PLAN = [True, True, False, True, True, True, False, True, True, True, True, True]


def steer(sim, tg, dt):
    """help the chosen ring: up beside the rocket, then flat and down over its nose (or just off it)"""
    r = tg['ring']; p = S.POLES[tg['pole']]; gx = p['x'] + tg['off']; u = sim.t - tg['t0']
    if r.caught is not None: return
    side = -1 if r.x < p['x'] else 1
    if not tg.get('top'):
        if r.y > p['nose'] - 110 and u < 2.4:
            r.vy += (-560 - r.vy) * min(1, dt * 6)
            r.vx += ((p['x'] + side * 110 - r.x) * 1.8 - r.vx) * min(1, dt * 4)
        else: tg['top'] = True
    if tg.get('top'):
        r.vx += ((gx - r.x) * 4 - r.vx) * min(1, dt * 6)
        r.vy = min(r.vy + 900 * dt, 260) if r.y < p['nose'] - 20 or abs(r.x - gx) < 10 else r.vy * .85
        r.ang += (-r.ang) * min(1, dt * 5); r.w *= .8


def simulate():
    """run the game once; returns per-frame (ring states, bubbles, presses, landed) and the sound events"""
    sim = S.Sim(10, seed=5); rnd = random.Random(2); dt = 1 / (FPS * 2); t = 0; frames = []; ev = []
    k = 0; tp = 1.6; cur = None; done_at = None
    while True:
        for _ in range(2):
            if cur is None and t >= tp and k < len(PLAN) and sim.landed() < 10:
                side = k % 2; ring = R.pick(sim, side); ok = PLAN[k]
                tg = dict(ring=ring, pole=side, off=0 if ok else rnd.choice([-1, 1]) * rnd.uniform(48, 58), t0=sim.t)
                cur = (t, side, sim.landed(), tg); k += 1; ev.append((t, 'bubL' if side == 0 else 'bubR'))
            if cur:
                a = R.press_amt(t - cur[0]); sim.press = [a, 0] if cur[1] == 0 else [0, a]; steer(sim, cur[3], dt)
            else:
                sim.press = [0, 0]
            n0 = sim.landed(); sim.step(dt); t += dt
            if sim.landed() > n0:
                ev.append((t, 'ringland' if sim.landed() < 10 else 'allin'))
                if sim.landed() == 10: done_at = t
            if cur and t - cur[0] > 1.2 and (sim.landed() > cur[2] or t - cur[0] > 3.5):
                cur = None; tp = t + .2
        frames.append(dict(rings=[(r.x, r.y, r.ang, r.spin, r.flat, r.caught, r.slot) for r in sim.rings],
                           bubbles=[b[:] for b in sim.bubbles], press=tuple(sim.press), landed=sim.landed()))
        if done_at and t > done_at + 5.5: break
    return frames, ev, done_at


class Snap:
    """a stand-in Sim made from one stored frame, for rings.screen()"""
    def __init__(self, fr):
        self.rings = []
        for i, (x, y, ang, spin, flat, caught, slot) in enumerate(fr['rings']):
            r = S.Ring.__new__(S.Ring); r.i = i; r.x, r.y, r.ang, r.spin, r.flat, r.caught, r.slot = x, y, ang, spin, flat, caught, slot
            r.col = S.COLS[i % len(S.COLS)]; r.vx = r.vy = r.w = 0; r.ws = 0; self.rings.append(r)
        self.bubbles = fr['bubbles']; self.press = fr['press']; self.t = 0


def body():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
    cr.set_source_rgba(*R.hexc(TH['page'])); cr.paint()
    bx, by, bw, bh, br = 12, 250, 1056, 1620, 110
    g = cairo.LinearGradient(0, by, 0, by + bh); c0, c1 = R.hexc(TH['body0']), R.hexc(TH['body1'])
    g.add_color_stop_rgba(0, *c0[:3], 1); g.add_color_stop_rgba(1, *c1[:3], 1)
    R.rrect(cr, bx, by, bw, bh, br); cr.set_source(g); cr.fill()
    rnd = random.Random(4)
    for i in range(90):
        x, y = rnd.uniform(bx + 30, bx + bw - 30), rnd.uniform(by + 30, by + bh - 30)
        if SX - 20 < x < SX + SWv + 20 and SY - 20 < y < SY + SHv + 140: continue
        cr.arc(x, y, rnd.uniform(2, 6), 0, 7); cr.set_source_rgba(1, 1, 1, .3); cr.set_line_width(1.4); cr.stroke()
    R.rrect(cr, SX - 16, SY - 16, SWv + 32, SHv + 32, 36); cr.set_source_rgba(*R.hexc(TH['bezel'])); cr.fill()
    R.rrect(cr, SX - 16, SY - 16, SWv + 32, SHv + 32, 36); cr.set_source_rgba(1, 1, 1, .25); cr.set_line_width(3); cr.stroke()
    R.rrect(cr, 290, SY + SHv + 50, 500, 100, 24); cr.set_source_rgba(*R.hexc(TH['bezel'])); cr.fill()
    cr.select_font_face('DejaVu Sans', 0, 1); cr.set_font_size(28); cr.set_source_rgba(*R.hexc(TH['label']))
    for t, x in (('STUDY WITH SABRI', BTN[0][0]), ('DAFTARI NOTES', BTN[1][0])):
        e = cr.text_extents(t); cr.move_to(x - e[2] / 2, 1550); cr.show_text(t)
    return R.to_img(surf)


def shine():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
    R.rrect(cr, 12, 250, 1056, 1620, 110); cr.set_line_width(22); cr.set_source_rgba(1, 1, 1, .2); cr.stroke()
    cr.save(); R.rrect(cr, 12, 250, 1056, 1620, 110); cr.clip()
    for (x0, w_) in ((300, 120), (480, 40)):
        cr.move_to(x0, 250); cr.line_to(x0 + w_, 250); cr.line_to(x0 + w_ - 600, 1870); cr.line_to(x0 - 600, 1870); cr.close_path()
        cr.set_source_rgba(1, 1, 1, .045); cr.fill()
    cr.restore(); return R.to_img(surf)


def buttons(press):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
    for (bx, by0), col, pv in zip(BTN, TH['btn'], press):
        by = by0 + 12 * pv
        cr.arc(bx, by0 + 26, 158, 0, 7); cr.set_source_rgba(0, 0, 0, .2); cr.fill()
        cr.arc(bx, by0 + 14, 156, 0, 7); cr.set_source_rgba(*R.hexc(col, .5)); cr.fill()
        c = R.hexc(col); dk = 1 - .14 * pv; c = (c[0] * dk, c[1] * dk, c[2] * dk)
        gr = cairo.RadialGradient(bx - 50, by - 56, 14, bx, by, 150)
        gr.add_color_stop_rgba(0, min(1, c[0] + .25), min(1, c[1] + .25), min(1, c[2] + .25), 1); gr.add_color_stop_rgba(1, c[0] * .82, c[1] * .82, c[2] * .82, 1)
        cr.arc(bx, by, 144, 0, 7); cr.set_source(gr); cr.fill()
        cr.arc(bx - 46, by - 54, 36, 0, 7); cr.set_source_rgba(1, 1, 1, .4); cr.fill()
    return R.to_img(surf)


def counter(d, n, t):
    d.text((W / 2, SY + SHv + 100), f'RINGS  {n} / 10', font=F(48), fill=(255, 214, 107), anchor='mm')


def overlay_screen(img, fr, t, done_at, land_times):
    surf = R.surf_of(img); cr = cairo.Context(surf)
    for lt, pole in land_times:                                 # a little sparkle over the rocket that caught it
        u = t - lt
        if 0 <= u < .7:
            p = S.POLES[pole]; cx, cy = p['x'], p['nose'] - 30
            for a in range(8):
                ang = a * math.pi / 4; rr = 30 + u * 90
                cr.rectangle(cx + math.cos(ang) * rr - 5, cy + math.sin(ang) * rr - 5, 10, 10)
            cr.set_source_rgba(1, .84, .42, 1 - u / .7); cr.fill()
    if done_at and t > done_at + .4:
        a = min(1, (t - done_at - .4) / .4)
        cr.set_source_rgba(.05, .07, .16, .55 * a); cr.rectangle(0, S.SH * .3, S.SW, 250); cr.fill()
        R.pixel_text(cr, 'ALL RINGS!', 14, S.SW / 2, S.SH * .3 + 85, (1, .84, .42, a))
        R.pixel_text(cr, '10 / 10', 8, S.SW / 2, S.SH * .3 + 190, (.5, .9, 1, a))
    return R.to_img(surf)


def hook(d, t, done_at):
    if done_at and t > done_at + 1.6:
        a = int(255 * min(1, (t - done_at - 1.6) / .5))
        d.text((W / 2, 100), 'study with me for 3 hours', font=F(50), fill=(255, 255, 255, a), anchor='mm')
        d.text((W / 2, 175), 'with this toy · on my channel', font=F(38), fill=(127, 231, 255, a), anchor='mm')
    else:
        d.text((W / 2, 100), 'can I land all 10 rings?', font=F(60), fill=(255, 255, 255), anchor='mm')
        d.text((W / 2, 178), 'just playing  ·  sound on', font=F(38), fill=(127, 231, 255), anchor='mm')


def audio(ev, n_s, out):
    sr = SS.SR; n = int(n_s * sr)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(HERE / 'assets/sound/space.m4a'), '-t', str(n_s), '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'], capture_output=True).stdout
    bed = np.frombuffer(raw, np.int16).astype(np.float32) / 32768; bed = np.pad(bed, (0, max(0, n - len(bed))))[:n]
    g = .03 / max(1e-6, np.sqrt((bed ** 2).mean())); mix = bed * g
    for t, kind in ev:
        s = SS._snd(kind) * SS.BED * g * 1.4; i = int(t * sr); e = min(n, i + len(s)); mix[i:e] += s[:e - i]
    fade = np.ones(n); a, b = int(.4 * sr), int(1.5 * sr); fade[:a] = np.linspace(0, 1, a); fade[-b:] = np.linspace(1, 0, b)
    mix = np.clip(mix * fade, -1, 1)
    with wave.open(str(out), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mix * 32767).astype(np.int16).tobytes())
    return ev


def main(out, stills=None):
    frames, ev, done_at = simulate()
    land_times = []; prev = 0
    for i, fr in enumerate(frames):
        if fr['landed'] > prev:
            caught = [c for (*_, c, s) in [(r[0], r[1], r[2], r[3], r[4], r[5], r[6]) for r in fr['rings']] if c is not None]
            # which pole got the new ring: the one whose stack grew
            land_times.append((i / FPS, None))
        prev = fr['landed']
    # find the pole for each landing from the ring states
    stacks_prev = [0, 0]; li = 0
    for i, fr in enumerate(frames):
        st = [sum(1 for r in fr['rings'] if r[5] == p) for p in (0, 1)]
        for p in (0, 1):
            if st[p] > stacks_prev[p] and li < len(land_times):
                land_times[li] = (land_times[li][0], p); li += 1
        stacks_prev = st
    base = body(); top = shine(); btn_cache = {}
    def frame(i):
        fr = frames[i]; t = i / FPS
        scr = R.screen(Snap(fr), True, None, t % R.IDLE)
        scr = overlay_screen(scr.convert('RGBA'), fr, t, done_at, land_times).convert('RGB').resize((SWv, SHv), Image.LANCZOS)
        im = base.copy(); m = Image.new('L', (SWv, SHv), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, SWv - 1, SHv - 1), 22, fill=255)
        im.paste(scr, (SX, SY), m)
        key = tuple(round(p * 4) for p in fr['press'])
        if key not in btn_cache: btn_cache[key] = buttons([k / 4 for k in key])
        im.alpha_composite(btn_cache[key]); im.alpha_composite(top)
        d = ImageDraw.Draw(im); counter(d, fr['landed'], t); hook(d, t, done_at)
        return im.convert('RGB')
    if stills:
        for t in stills:
            i = min(len(frames) - 1, int(t * FPS)); frame(i).save(f'{out}_{t:.1f}.jpg', quality=88)
        print('length', len(frames) / FPS, 'done at', done_at); return
    tmp = Path(tempfile.mkdtemp()); audio(ev, len(frames) / FPS, tmp / 'a.wav')
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-i', str(tmp / 'a.wav'), '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p',
                            '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(len(frames)): enc.stdin.write(frame(i).tobytes())
    enc.stdin.close(); enc.wait()


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == 'stills':
        main(sys.argv[1], [0.5, 2.6, 3.4, 12.0, 25.0, 33.5, 35.5, 37.5])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else 'short_rings.mp4')
