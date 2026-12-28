"""A vertical Short (1080x1920): "your 2027 study reset". Sabri studies in a cosy room; one by one,
five things fly in by magic, land with a little bounce and a sparkle, and each one is a study habit:
a clock (a fixed study slot), three sticky notes (top 3 a day), a calendar that flips to SUN (Sunday review),
a red notebook (mistake book) and an oil lantern that lights up (no zero days).
Run: python studio/short_magic.py out.mp4"""
import sys, math, random, subprocess, tempfile, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
import render_pieces as rp, photocabin as pc, simple as sp

W, H, FPS = 1080, 1920, 24
HERE = Path(__file__).resolve().parent
R1 = HERE / 'assets/rooms/r1'; SH = HERE / 'assets/shorts'
INK, RED, SOFT, GOLD = (92, 52, 34), (184, 92, 84), (130, 100, 80), (255, 214, 120)
FLOOR = 1520
SHELF = (110, 980, 800)            # x0, x1, y of the empty shelf
T0, STEP = 2.0, 3.6                 # first habit, seconds per habit
LEN = T0 + 5 * STEP + 5.0
HABITS = [('a fixed study slot', 'same time, same place, every day'),
          ('top 3 a day', 'only three tasks. finish them first'),
          ('a Sunday review', 'look back at the week, note what\u2019s still unclear'),
          ('a mistake book', 'write every wrong answer + why'),
          ('no zero days', 'even 15 minutes keeps the light on')]


def font(b, s): return sp.font(sp.FONT_NUM if b else sp.FONT_TXT, s)
def ease(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
def back(x, k=1.7): x = max(0., min(1., x)) - 1; return 1 + (k + 1) * x ** 3 + k * x ** 2


def shadowed(img, blur=8, a=.4):
    s = Image.new('RGBA', img.size, (25, 15, 8, 0)); s.putalpha(img.getchannel('A').point(lambda v: int(v * a)))
    return s.filter(ImageFilter.GaussianBlur(blur))


# ---------- the things that fly in ----------
def load(p, h):
    im = Image.open(p).convert('RGBA'); return im.resize((round(im.width * h / im.height), h), Image.LANCZOS)


def sticky(n, col):
    im = Image.new('RGBA', (150, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle((6, 10, 144, 146), fill=(0, 0, 0, 40)); d.rectangle((0, 0, 138, 138), fill=col)
    d.rectangle((0, 0, 138, 22), fill=tuple(max(0, c - 25) for c in col))
    d.text((69, 82), str(n), font=font(True, 70), fill=INK, anchor='mm'); return im


def calendar(sun):
    im = Image.new('RGBA', (230, 270), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle((0, 10, 229, 269), fill=(252, 248, 240), outline=(150, 120, 96), width=3); d.rectangle((0, 10, 229, 70), fill=RED)
    d.text((115, 40), 'JANUARY 2027', font=font(True, 26), fill=(255, 246, 236), anchor='mm')
    if sun:
        d.text((115, 135), 'SUN', font=font(True, 66), fill=RED, anchor='mm'); d.text((115, 215), 'review day', font=font(False, 30), fill=SOFT, anchor='mm')
    else:
        for i in range(31):
            d.text((22 + (i % 7) * 31, 98 + (i // 7) * 34), str(i + 1), font=font(False, 20), fill=(110, 90, 76), anchor='mm')
    for x in (60, 170): d.ellipse((x - 8, 2, x + 8, 18), fill=(90, 70, 56))
    return im


def notebook():
    im = Image.new('RGBA', (190, 240), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 189, 239), 12, fill=(176, 70, 62), outline=(110, 40, 34), width=4); d.rectangle((0, 0, 26, 239), fill=(130, 46, 40))
    d.rounded_rectangle((44, 60, 170, 130), 8, fill=(250, 242, 228))
    d.text((107, 82), 'MY', font=font(True, 22), fill=INK, anchor='mm'); d.text((107, 110), 'MISTAKES', font=font(True, 22), fill=INK, anchor='mm')
    d.line((44, 200, 170, 200), fill=(230, 180, 160), width=3); return im


def clock():
    return load(R1 / 'clocks_04.png', 210)


# where each thing comes to rest (top-left), when it arrives, and where it flies in from
def plan():
    items = []
    t = T0
    items.append(dict(img=clock(), at=(560, 470), t=t, frm=(560, 300), kind='clock'))
    t += STEP
    for k, col in enumerate(((255, 226, 120, 255), (255, 186, 170, 255), (190, 226, 170, 255))):
        items.append(dict(img=sticky(k + 1, col), at=(600 + k * 150, 1000 + (k % 2) * 24), t=t + k * .22, frm=(600 + k * 150, 820), kind='note', rot=(-6, 4, -3)[k]))
    t += STEP
    items.append(dict(img=calendar(False), img2=calendar(True), at=(140, SHELF[2] - 270), t=t, frm=(140, 560), kind='cal'))
    t += STEP
    items.append(dict(img=notebook(), at=(470, SHELF[2] - 240), t=t, frm=(470, 580), kind='book'))
    t += STEP
    items.append(dict(img=load(SH / 'lantern.png', 300), at=(760, SHELF[2] - 300), t=t, frm=(760, 520), kind='lamp'))
    return items


FLY = .45


def where(it, t):
    """Position, rotation and visibility while flying in on a curve, then a small bounce."""
    u = (t - it['t']) / FLY
    if u < 0: return None
    x1, y1 = it['at']; x0, y0 = it['frm']
    if u >= 1:
        bounce = math.sin(min(1, (u - 1) * FLY / .45) * math.pi) * 5 * max(0, 1 - (u - 1) * FLY / .45)
        return x1, y1 - bounce, it.get('rot', 0), 1.0
    e = 1 - (1 - u) ** 3
    cx = x0 + (x1 - x0) * e + math.sin(u * math.pi) * 25           # a loop-y, magic path
    cy = y0 + (y1 - y0) * e - math.sin(u * math.pi) * 40
    return cx, cy, it.get('rot', 0) + (1 - u) * 8, .85 + .15 * u


random.seed(3)
SPARK = []


def sparkles(d, t, items):
    """Gold dust following each flying thing, and a burst when it lands."""
    for it in items:
        dt = t - it['t']
        if dt < 0 or dt > FLY + 1.0: continue
        w, h = it['img'].size
        for k in range(10):                                   # the trail
            tt = t - k * .035
            p = where(it, tt)
            if not p or (tt - it['t']) > FLY: continue
            a = (1 - k / 10) * .6; r = 6 * a
            x = p[0] + w / 2 + math.sin(k * 1.7 + t * 9) * 18; y = p[1] + h / 2 + math.cos(k * 2.3) * 18
            d.ellipse((x - r, y - r, x + r, y + r), fill=GOLD + (int(200 * a),))
        land = dt - FLY                                         # the burst
        if 0 <= land <= .9:
            rnd = random.Random(int(it['t'] * 100))
            for k in range(12):
                ang = rnd.uniform(0, 6.28); sp_ = rnd.uniform(50, 130); life = rnd.uniform(.4, .8)
                if land > life: continue
                q = land / life; x = it['at'][0] + w / 2 + math.cos(ang) * sp_ * q; y = it['at'][1] + h / 2 + math.sin(ang) * sp_ * q - 60 * q
                r = (1 - q) * rnd.uniform(3, 6)
                c = rnd.choice((GOLD, (255, 246, 220), (255, 190, 200)))
                if k % 3 == 0:                                  # little four-point stars
                    d.line((x - r * 2, y, x + r * 2, y), fill=c + (int(255 * (1 - q)),), width=3)
                    d.line((x, y - r * 2, x, y + r * 2), fill=c + (int(255 * (1 - q)),), width=3)
                else:
                    d.ellipse((x - r, y - r, x + r, y + r), fill=c + (int(230 * (1 - q)),))


def caption(im, t):
    """The top card: which habit this is and why, sliding in after each landing."""
    d = ImageDraw.Draw(im)
    if t < T0:
        a = ease(t / .5)
        d.text((W / 2, 170), 'your 2027 study reset', font=font(True, 70), fill=INK + (int(255 * a),), anchor='mm')
        d.text((W / 2, 260), '5 habits, one by one \u2728' if False else '5 habits, one by one', font=font(False, 46), fill=RED + (int(255 * a),), anchor='mm')
        return
    k = min(4, int((t - T0) // STEP)); lt = (t - T0) - k * STEP - .2
    if t > T0 + 5 * STEP:                                   # the ending
        a = ease((t - T0 - 5 * STEP) / .6)
        box = (70, 90, W - 70, 380)
        d.rounded_rectangle(box, 34, fill=(250, 242, 228, int(245 * a)), outline=RED + (int(255 * a),), width=5)
        d.text((W / 2, 175), 'your study setup is ready', font=font(True, 58), fill=INK + (int(255 * a),), anchor='mm')
        d.text((W / 2, 255), 'save this for Jan 4  \u00b7  which one first?', font=font(False, 40), fill=RED + (int(255 * a),), anchor='mm')
        d.text((W / 2, 325), '3 hour study with me on my channel', font=font(False, 36), fill=SOFT + (int(255 * a),), anchor='mm')
        return
    if lt < 0: return
    a = ease(lt / .3); off = (1 - a) * -20
    title, why = HABITS[k]
    box = (70, 90 + off, W - 70, 360 + off)
    d.rounded_rectangle(box, 34, fill=(250, 242, 228, int(245 * a)), outline=(196, 150, 90, int(255 * a)), width=5)
    d.ellipse((110, 135 + off, 200, 225 + off), fill=RED + (int(255 * a),))
    d.text((155, 180 + off), str(k + 1), font=font(True, 56), fill=(255, 246, 236, int(255 * a)), anchor='mm')
    d.text((230, 180 + off), title, font=font(True, 60), fill=INK + (int(255 * a),), anchor='lm')
    d.text((W / 2, 290 + off), why, font=font(False, 38), fill=SOFT + (int(255 * a),), anchor='mm')
    n = min(5, k + 1)                                       # progress dots
    for i in range(5):
        x = W / 2 - 80 + i * 40; c = RED if i < n else (220, 205, 190)
        d.ellipse((x - 9, 395 - 9, x + 9, 395 + 9), fill=c + (int(255 * a),))


def overlay(t, items):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    lamp = next(i for i in items if i['kind'] == 'lamp')
    lit = ease((t - lamp['t'] - FLY - .5) / 1.0)
    if lit > 0:                                             # the lantern lights the room
        g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        cx, cy = lamp['at'][0] + 72, lamp['at'][1] + 190
        for r, al in ((420, 30), (260, 45), (130, 70)):
            gd.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 200, 120, int(al * lit * (1 + .06 * math.sin(t * 7)))))
        im.alpha_composite(g.filter(ImageFilter.GaussianBlur(40)))
    for it in items:
        p = where(it, t)
        if not p: continue
        img = it['img']
        if it['kind'] == 'cal' and t > it['t'] + FLY + 1.0:  # the page flips to SUN
            f = (t - it['t'] - FLY - 1.0) / .5
            if f < 1:
                sq = abs(1 - 2 * f); base = it['img'] if f < .5 else it['img2']
                img = base.resize((base.width, max(2, int(base.height * sq))))
                p = (p[0], p[1] + (base.height - img.height) / 2, p[2], p[3])
            else:
                img = it['img2']
        x, y, rot, s = p
        if s != 1: img = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.LANCZOS)
        if rot: img = img.rotate(-rot, expand=True, resample=Image.BICUBIC)
        landed = t >= it['t'] + FLY
        if not landed:                                      # fade in gently while it floats over
            fa = min(1., (t - it['t']) / (FLY * .5))
            img = img.copy(); img.putalpha(img.getchannel('A').point(lambda v: int(v * fa)))
        if landed: im.alpha_composite(shadowed(img), (int(x) + 8, int(y) + 8))
        im.alpha_composite(img, (int(x), int(y)))
    sparkles(d, t, items)
    caption(im, t)
    return im


# ---------- the room ----------
def plate(tmp):
    pc.ROOM.clear()
    wall = pc.wall_img('sprig-paper').convert('RGB')
    bg = Image.new('RGB', (W, H)); bg.paste(wall.crop((0, 0, W, 1080)), (0, 0)); bg.paste(wall.crop((0, 0, W, 1080)), (0, 1080))
    bg = ImageEnhance.Brightness(bg).enhance(1.06).convert('RGBA')
    fl = Image.open(R1 / 'wood-floor.png').convert('RGB'); fl = fl.crop((420, 0, 420 + 1080, 310)).resize((W, H - FLOOR))
    bg.paste(fl, (0, FLOOR)); ImageDraw.Draw(bg).rectangle((0, FLOOR - 8, W, FLOOR + 4), fill=(46, 28, 16))
    rug = Image.open(R1 / 'rug.png').convert('RGBA'); rug = rug.resize((760, int(rug.height * 760 / rug.width))); bg.alpha_composite(rug, (40, 1700))
    sh = Image.open(R1 / 'shelf-long.png').convert('RGBA').resize((SHELF[1] - SHELF[0], 60))
    bg.alpha_composite(shadowed(sh), (SHELF[0] + 8, SHELF[2] + 10)); bg.alpha_composite(sh, (SHELF[0], SHELF[2]))
    pic = Image.open(R1 / 'decor_10.png').convert('RGBA'); pic = pic.resize((170, int(pic.height * 170 / pic.width)))
    bg.alpha_composite(shadowed(pic), (838, 488)); bg.alpha_composite(pic, (830, 480))      # one little painting, so the wall isn't bare
    beam = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(beam)
    for a, b in ((200, 420), (520, 680)):
        d.polygon([(a, 0), (b, 0), (b + 700, H), (a + 700, H)], fill=(255, 236, 190, 30))
    bg.alpha_composite(beam.filter(ImageFilter.GaussianBlur(40)))
    bg.convert('RGB').save(tmp / 'plate.png')


# ---------- sound ----------
def audio(items, out):
    sr = 48000; n = int(LEN * sr); rng = np.random.default_rng(2)
    def load_s(name, g):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(HERE / 'assets/sound' / name), '-t', str(LEN), '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'], capture_output=True).stdout
        a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768; return np.pad(a, (0, max(0, n - len(a))))[:n] * g
    mix = load_s('rain.m4a', 1) * .3 + load_s('fireplace.m4a', 1) * .45 + load_s('brown.m4a', 1) * .25
    mix *= .035 / max(1e-6, np.sqrt((mix ** 2).mean()))           # a steady, audible bed
    fx = np.zeros(n)
    def put(at, sig):
        s = int(at * sr); e = min(n, s + len(sig)); fx[s:e] += sig[:e - s]
    def whoosh(L=1.1):
        m = int(L * sr); nz = rng.normal(0, 1, m); out_ = np.zeros(m); y = 0
        cut = np.linspace(.02, .35, m) ** 1.2                     # a rising, airy sweep
        for i in range(m): y += cut[i] * (nz[i] - y); out_[i] = y
        env = np.sin(np.linspace(0, np.pi, m)) ** 1.5; return out_ * env * .5
    def chime(base=1046.5):
        m = int(1.6 * sr); t_ = np.arange(m) / sr; sig = np.zeros(m)
        for k, f in enumerate((base, base * 1.26, base * 1.5, base * 2)):         # a little magic arpeggio
            s = int(k * .07 * sr); tt = t_[:m - s]
            sig[s:] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 3.2) * .06
        for _ in range(0):                                                          # and glints
            s = rng.integers(0, int(.9 * sr)); f = rng.uniform(2500, 4500); tt = t_[:int(.12 * sr)]
            seg = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 40) * .02; sig[s:s + len(seg)] += seg[:m - s]
        return sig
    def thud(f=110, g=.18):
        m = int(.35 * sr); t_ = np.arange(m) / sr
        return (np.sin(2 * np.pi * f * t_) * np.exp(-t_ * 18) + rng.normal(0, 1, m) * np.exp(-t_ * 60) * .3) * g
    def flip():
        m = int(.28 * sr); nz = rng.normal(0, 1, m); nz = np.convolve(nz, np.ones(14) / 14, 'same')
        return nz * np.sin(np.linspace(0, np.pi, m)) ** 2 * .35
    def pop():
        m = int(.12 * sr); t_ = np.arange(m) / sr; return np.sin(2 * np.pi * (600 + 900 * t_ / .12) * t_) * np.exp(-t_ * 30) * .1
    for i, it in enumerate(items):
        put(it['t'] - .05, whoosh(.6) * .35)
        land = it['t'] + FLY
        put(land, {'clock': thud(140), 'note': pop(), 'cal': thud(180, .2), 'book': thud(95, .4), 'lamp': thud(120, .3)}[it['kind']])
        if it['kind'] != 'note' or i == 3: put(land + .05, chime(880 + 110 * (i % 4)))
        if it['kind'] == 'cal': put(land + 1.0, flip())
        if it['kind'] == 'lamp':
            m = int(1.2 * sr); nz = rng.normal(0, 1, m); nz = np.convolve(nz, np.ones(30) / 30, 'same')
            put(land + .5, nz * np.linspace(1, 0, m) * .08)                        # the wick catching
    put(.3, chime(784) * .6); put(T0 + 5 * STEP, chime(660) * .6)
    mix = mix + fx * .2
    fade = np.ones(n); a, b = int(.5 * sr), int(2.2 * sr); fade[:a] = np.linspace(0, 1, a); fade[-b:] = np.linspace(1, 0, b)
    mix = np.clip(mix * fade, -1, 1)
    with wave.open(str(out), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mix * 32767).astype(np.int16).tobytes())


def main(out, stills=None):
    tmp = Path(tempfile.mkdtemp()); plate(tmp); items = plan()
    clip, (cw, ch, cx, cy), _ = pc.CLIPS['focus']; sw, shh = round(cw * .92), round(ch * .92); hx, hy = 10, FLOOR + 230 - shh
    if stills:
        hog = tmp / 'h.png'; rp.run(['ffmpeg', '-v', 'error', '-y', '-c:v', 'libvpx-vp9', '-i', str(clip), '-ss', '5', '-frames:v', '1', str(hog)])
        h = Image.open(hog).convert('RGBA').crop((cx, cy, cx + cw, cy + ch)).resize((sw, shh))
        for t in stills:
            im = Image.open(tmp / 'plate.png').convert('RGBA'); im.alpha_composite(h, (hx, hy)); im.alpha_composite(overlay(t, items))
            im.convert('RGB').save(f'{out}_{t:.1f}.jpg', quality=88)
        return
    fr = tmp / 'o'; fr.mkdir()
    for i in range(int(LEN * FPS)):
        overlay(i / FPS, items).save(fr / f'{i:05d}.png', compress_level=1)
    audio(items, tmp / 'a.wav')
    rp.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', str(FPS), '-i', str(tmp / 'plate.png'),
            '-stream_loop', '-1', '-c:v', 'libvpx-vp9', '-i', str(clip),
            '-framerate', str(FPS), '-i', str(fr / '%05d.png'), '-i', str(tmp / 'a.wav'),
            '-filter_complex', f'[1:v]setpts=(PTS-STARTPTS)/{rp.STUDY_SPEED},fps={FPS},crop={cw}:{ch}:{cx}:{cy},scale={sw}:{shh}:flags=lanczos[h];'
                               f'[0:v][h]overlay={hx}:{hy}[a];[a][2:v]overlay,format=yuv420p[v]',
            '-map', '[v]', '-map', '3:a', '-t', str(LEN), '-r', str(FPS), '-c:v', 'libx264', '-preset', 'medium', '-crf', '19',
            '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', out])


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == 'stills':
        main(sys.argv[1], [1.0, 4.0, 5.2, 11.5, 18.0, 19.9, 25.0, 33.0, 36.2, 39.0])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else 'short_magic.mp4')
