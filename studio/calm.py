"""The calm style, built on what research says about focus:
  focus: a plain screen with nothing extra, one quiet line, and only a small
         ring with the hedgehog in the corner, moving slowly and smoothly
         (sudden, jerky movement pulls attention; smooth movement doesn't).
  break: first a 20-second eye rest (a far-away view: look into the distance
         and blink), then a slow breathing guide (in 4 s, out 6 s, about six
         breaths a minute) next to the hedgehog on her sofa with tea.
Colours: every colour in simple/palettes.json. Look name:
calm-<colour>[_<c|d>_<both|eyes|breathe>[_<aura>]] (add -night for the lamp-lit
hedgehog). Aura: green (default), match, a colour name, or a plaid look's name.
"""
import math, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import render_pieces as rp
import simple as sp

W, H, FPS = rp.W, rp.H, rp.FPS
LF = dict(ring=(1700, 880, 220), time=(1460, 842, 64, 'lt'), label=(1462, 918, 26, 'lt'))      # focus
LB = dict(ring=(1460, 430, 360), time=(1460, 672, 96, 'mt'), label=(1460, 805, 30, 'mt'))       # break
EYE_S = 22          # seconds of eye rest at the start of each break (20 s countdown + fades)
BREATH = (4.0, 6.0)  # in, out
CX, CY = 640, 540   # breathing circle / window position


def mix(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def far_view(P):
    """A window onto hills far away, softly tinted toward the palette."""
    box = (160, 150, 1120, 930); x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0
    bg = sp.rgba(P['bg'])[:3]; dark = sum(bg) / 3 < 110
    sky_top, sky_bot = ((52, 62, 104), (214, 150, 120)) if dark else ((150, 192, 230), (238, 226, 210))
    sc = Image.new('RGBA', (w, h)); g = ImageDraw.Draw(sc)
    for yy in range(h):
        g.line([(0, yy), (w, yy)], fill=mix(sky_top, sky_bot, yy / h) + (255,))
    hills = [((150, 168, 196), 60, .55), ((116, 142, 172), 46, .63), ((92, 122, 150), 36, .72)]
    if dark:
        hills = [((70, 74, 110), 60, .55), ((56, 60, 92), 46, .63), ((42, 46, 74), 36, .72)]
    for k, (col, amp, b) in enumerate(hills):
        pts = [(xx, h * b - amp * (.5 + .5 * math.sin(xx / w * 6.28 * (1.3 + k * .7) + k))) for xx in range(0, w + 20, 20)]
        g.polygon([(0, h)] + pts + [(w, h)], fill=col + (255,))
    g.rectangle((0, int(h * .8), w, h), fill=((60, 84, 70) if dark else (120, 160, 110)) + (255,))
    g.ellipse((w * .72, h * .12, w * .72 + 70, h * .12 + 70), fill=((250, 236, 200) if dark else (255, 236, 190)) + (255,))
    tint = Image.new('RGBA', (w, h), bg + (60,)); sc = Image.alpha_composite(sc, tint)
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w, h), radius=40, fill=255)
    return sc, m, box


AURA_LOOP = 30
LD = dict(ring=(960, 480, 430), time=(960, 735, 110, 'mt'), label=(960, 870, 30, 'mt'))       # focus with progress


import colorsys, json


def _hex(c):
    c = c[0] if isinstance(c, list) else c
    c = c.lstrip('#'); return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _hls(c):
    return colorsys.rgb_to_hls(*(v / 255 for v in c))


def aura_colours(P, key='green'):
    """Five soft shades for the aura. green: the calm green (the default).
    match: shades of the chosen background colour's own accent colours.
    A colour name from palettes.json, or a plaid look's folder name: shades
    taken from that colour set or from the plaid's paper colours."""
    dark = sum(_hex(P['bg'])) / 3 < 110
    if key in ('', 'green'):
        if dark:
            return [(70, 130, 100), (52, 110, 88), (110, 160, 120), (40, 92, 76), (90, 140, 104)]
        return [(156, 201, 160), (111, 175, 138), (207, 232, 200), (79, 143, 114), (184, 214, 170)]
    pals = json.loads((sp.HERE / 'simple/palettes.json').read_text())
    if key == 'match' and P.get('plaid'):
        key = P['plaid']
    if key == 'match':
        cands = [P['bg']]                     # soft shades of your own background
    elif key in pals:
        cands = [pals[key]['bg']]             # that colour set's background colour
    elif (sp.HERE / 'looks' / key / 'look.json').exists():
        L = json.loads((sp.HERE / 'looks' / key / 'look.json').read_text())
        cands = (L.get('papers') or []) + (L.get('dot_colors') or [])   # a plaid: its two main colours
    elif list((sp.HERE / 'looks' / key).glob('background.*')):
        # a picture with no colours picked yet: take them straight from the picture
        im = Image.open(next((sp.HERE / 'looks' / key).glob('background.*'))).convert('RGB').resize((48, 27))
        cands = ['#%02x%02x%02x' % px for px in im.getdata()]
    else:
        raise SystemExit(f'unknown aura colour {key}')
    plaid = key not in pals and key != 'match'
    cols = [_hex(c) for c in cands if isinstance(c, (str, list))]
    # the two most colourful, not near white or black, and not the same hue
    def score(c):
        h, l, s_ = _hls(c); return s_ * (1 - abs(l - .55) * 1.4)
    cols.sort(key=score, reverse=True)
    main = cols[0]; second = main if not plaid else next((c for c in cols[1:] if min(abs(_hls(c)[0] - _hls(main)[0]), 1 - abs(_hls(c)[0] - _hls(main)[0])) > .06), main)
    out = []
    lights = [.36, .28, .46, .23, .40] if dark else [.70, .60, .82, .50, .76]
    for i, L_ in enumerate(lights):
        h, _, s_ = _hls(second if i in (1, 4) else main)
        s_ = min(.55, max(.32, s_)) * (.85 if dark else 1)
        out.append(tuple(int(v * 255) for v in colorsys.hls_to_rgb(h, L_, s_)))
    return out


def aura_disc(P, key):
    """The ring's inside on the aura. On a plaid (whose disc is see-through glass)
    it takes a deep shade of the aura instead, so it isn't a black hole."""
    if P.get('plaid'):
        return aura_colours(P, key)[3] + (215,)
    return sp.rgba(P['disc'])[:3] + (200,)


def aura_frame(t, P, cols, size=(480, 270)):
    """One small picture of the aura at time t (loops every AURA_LOOP seconds).
    The background leans a little toward the aura's middle shade, so any colour
    fills the screen as softly as the green does."""
    bg = np.array(sp.rgba(P['bg'])[:3], float); dark = bg.mean() < 110
    bg = bg * (.2 if dark else .35) + np.array(cols[2], float) * (.8 if dark else .65)
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]; x = xx / w; y = yy / h
    img = np.empty((h, w, 3)); img[:] = bg
    for i, c in enumerate(cols):
        k = 1 + i % 3; ph = i * 1.7
        cx = .5 + .32 * math.sin(2 * math.pi * k * t / AURA_LOOP + ph)
        cy = .5 + .28 * math.cos(2 * math.pi * (k if i % 2 else k + 1) * t / AURA_LOOP + ph * 1.3)
        r = .32 + .06 * math.sin(2 * math.pi * t / AURA_LOOP * 2 + i)
        a = np.exp(-(((x - cx) * 1.6) ** 2 + (y - cy) ** 2) / (2 * r * r)) * (.7 if dark else .75)
        img = img * (1 - a[..., None]) + np.array(c, float) * a[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def aura_video(P, out, key='green'):
    """A soft haze that drifts slowly: big blurred light blobs moving on
    slow loops (30 s, seamless). Drawn small and scaled up, so it stays smooth."""
    cols = aura_colours(P, key)
    proc = __import__('subprocess').Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                                           '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '14',
                                           '-pix_fmt', 'yuv420p', out], stdin=__import__('subprocess').PIPE)
    for f in range(AURA_LOOP * FPS):
        proc.stdin.write(aura_frame(f / FPS, P, cols).resize((W, H), Image.BICUBIC).tobytes())
    proc.stdin.close(); proc.wait()


def bg_png(L, P, path, panels):
    """A plain colour, or a plaid/photo with frosted glass where the words go,
    and the disc for the ring."""
    if P.get('plaid'):
        look = rp.load_look(P['plaid']); tb = Path(tempfile.mkdtemp()) / 'p.png'
        rp.make_background(look, str(tb)); im = Image.open(tb).convert('RGBA')
        for b in panels:
            sp.panel(im, b)
    else:
        im = Image.new('RGBA', (W, H), sp.rgba(P['bg']))
    cx, cy, d = L['ring']; sw = max(10, d * .035); r = d / 2 - sw * 1.6
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse((cx - r, cy - r, cx + r, cy + r), fill=sp.rgba(P['disc'])); im.alpha_composite(lay)
    im.convert('RGB').save(path)


def aura_base(look, P, out, tmp, key='green'):
    """The aura with the sofa hedgehog in her ring: 150 s (5 aura loops, 3 hedgehog loops)."""
    av = str(tmp / 'aura.mp4'); aura_video(P, av, key)
    disc = Image.new('RGBA', (W, H), (0, 0, 0, 0)); cx, cy, d = LB['ring']; sw = max(10, d * .035); r = d / 2 - sw * 1.6
    ImageDraw.Draw(disc).ellipse((cx - r, cy - r, cx + r, cy + r), fill=aura_disc(P, key)); disc.save(tmp / 'disc.png')
    crop, (w, h), (hx, hy) = sp.hog_geom(LB, 'break')
    clip = rp.hog_clip('break', look.get('night'))
    rp.run(['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-i', av, '-loop', '1', '-i', str(tmp / 'disc.png'),
            '-stream_loop', '-1', '-c:v', 'libvpx-vp9', '-i', str(clip), '-filter_complex',
            f'[0:v][1:v]overlay[a];[2:v]setpts=(PTS-STARTPTS)/0.8,fps={FPS},crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]},'
            f'scale={w}:{h}:flags=lanczos[h];[a][h]overlay={hx}:{hy}:format=auto,format=yuv420p',
            '-t', '150', '-r', str(FPS), '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-g', '2400', out])
    return out


def options(look):
    """calm-<colour>[_<c|d>_<both|eyes|breathe>[_<aura colour>]]"""
    colour, *rest = look.split('-', 1)[1].split('_')
    focus = rest[0] if len(rest) > 0 and rest[0] in ('c', 'd') else 'c'
    brk = rest[1] if len(rest) > 1 and rest[1] in ('both', 'eyes', 'breathe') else 'both'
    aura = rest[2] if len(rest) > 2 else 'green'
    return colour, focus, brk, aura


def strip(im, P, done, part, rounds):
    """Progress along the top: finished rounds full, the current one filling."""
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(lay)
    acc, tr = sp.rgba(P['acc']), sp.rgba(P['track'])
    seg = min(210, int(1100 / rounds) - 30); x0 = 960 - (rounds * (seg + 30) - 30) // 2
    for i in range(rounds):
        x = x0 + i * (seg + 30)
        g.rounded_rectangle((x, 110, x + seg, 134), radius=12, fill=tr)
        fill = 1 if i < done else part if i == done else 0
        if fill > 0:
            g.rounded_rectangle((x, 110, x + max(24, int(seg * fill)), 134), radius=12, fill=acc)
    g.text((960, 170), f'{done} of {rounds} rounds done' if done else 'first round', font=sp.font(sp.FONT_TXT, 28), fill=sp.rgba(P['soft']), anchor='mt')
    im.alpha_composite(lay)
    return im


def breath_frame(t, P):
    """One picture of the breathing guide at time t (loops every 10 s)."""
    inn, out = BREATH; c = t % (inn + out)
    if c < inn:
        k = .5 - .5 * math.cos(math.pi * c / inn)
    else:
        k = .5 + .5 * math.cos(math.pi * (c - inn) / out)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(im)
    acc = sp.rgba(P['acc'])[:3]; disc = sp.rgba(P['disc'])
    g.ellipse((CX - 340, CY - 340, CX + 340, CY + 340), outline=acc + (60,), width=4)
    r = 170 + 150 * k
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((CX - r - 20, CY - r - 20, CX + r + 20, CY + r + 20), fill=acc + (int(40 + 40 * k),))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(18)))
    g = ImageDraw.Draw(im)
    g.ellipse((CX - r, CY - r, CX + r, CY + r), fill=disc, outline=acc + (230,), width=6)
    # words: "breathe in" while growing, "breathe out" while shrinking, softly crossfaded
    a_in = 1 if c < inn - .4 else max(0, (inn - c) / .4) if c < inn else 0
    if c >= inn + out - .4:
        a_in = (c - (inn + out - .4)) / .4
    a_out = 1 - a_in
    ink = sp.rgba(P['ink'])[:3]; soft = sp.rgba(P['soft'])
    for word, sub, a in (('breathe in', 'slowly, through your nose', a_in), ('breathe out', 'let your shoulders drop', a_out)):
        if a > .01:
            g.text((CX, CY - 20), word, font=sp.font(sp.FONT_TXT, 64), fill=ink + (int(255 * a),), anchor='mm')
            g.text((CX, CY + 48), sub, font=sp.font(sp.FONT_TXT, 28), fill=soft[:3] + (int(soft[3] * a),), anchor='mm')
    return im


def render(a, out):
    colour, FOC, BRK, AURA = options(a.look)
    import json
    pals = json.loads((sp.HERE / 'simple/palettes.json').read_text())
    if colour in pals:
        P = pals[colour]
    elif (sp.HERE / 'looks' / colour / 'look.json').exists():
        P = sp.plaid_palette(colour)          # a plaid or photo: frosted glass panels on it
    else:
        raise SystemExit(f'unknown colour {colour}: a colour set or a look folder with look.json')
    aura_colours(P, AURA)   # check the aura colour name early
    N = a.night
    look = {'hog_speed': 0.8, 'night': N}
    tmp = Path(tempfile.mkdtemp())
    want = set(a.only.split(',')) if a.only else {'intro', 'focus', 'break', 'end', 'outro'}
    total = a.rounds * (a.focus + a.brk) - (a.brk if a.no_last_break else 0)
    length = {60: '1 hour', 90: '1.5 hours', 120: '2 hours', 150: '2.5 hours', 180: '3 hours', 210: '3.5 hours', 240: '4 hours'}.get(total, '')
    intro_lines = [(470, 96, 'study with me', 'ink', sp.FONT_TXT),
                   (590, 38, (length + '  ·  ' if length else '') + f'pomodoro {a.focus} / {a.brk}  ·  calm', 'soft', sp.FONT_TXT)]
    plain = str(tmp / 'plain.png'); sp.base_png(LF, P, plain, disc=False)
    # focus background: the quiet line, and the disc for the small ring
    fbg = str(tmp / 'fbg.png'); bg_png(LF, P, fbg, [(100, 100, 560, 200), (1420, 740, 1850, 1030)])
    im = Image.open(fbg).convert('RGBA'); ImageDraw.Draw(im).text((140, 140), 'one thing at a time', font=sp.font(sp.FONT_TXT, 40), fill=sp.rgba(P['soft']), anchor='lt'); im.convert('RGB').save(fbg)
    bbg = str(tmp / 'bbg.png'); bg_png(LB, P, bbg, [(CX - 390, CY - 390, CX + 390, CY + 390), (1240, 210, 1680, 870)])
    sc, m, box = far_view(P)
    ebg = Image.open(bbg).convert('RGBA'); ebg.paste(sc, box[:2], m)
    ImageDraw.Draw(ebg).rounded_rectangle(box, radius=40, outline=sp.rgba(P['ink']), width=14); ebg.convert('RGB').save(tmp / 'ebg.png')
    sub = f'pomodoro {a.focus} / {a.brk}'
    eye = a.brk * 60 >= 60 and BRK in ('both', 'eyes')
    if BRK == 'eyes':
        eye = True

    def break_layer(s, total_s):
        left = total_s - s
        im = sp.layer(LB, P, left / total_s, sp.mmss(left), 'break', sub)
        g = ImageDraw.Draw(im)
        if eye and s < EYE_S:
            cnt = max(0, 20 - max(0, s - 1))
            g.text((CX, CY - 60), 'rest your eyes', font=sp.font(sp.FONT_TXT, 64), fill=sp.rgba(P['ink']), anchor='mm')
            g.text((CX, CY + 20), 'look away from the screen, at something far away', font=sp.font(sp.FONT_TXT, 30), fill=sp.rgba(P['soft']), anchor='mm')
            g.text((CX, CY + 110), str(cnt), font=sp.font(sp.FONT_NUM, 80), fill=sp.rgba(P['ink']), anchor='mm')
            g.text((CX, CY + 185), 'then blink slowly a few times', font=sp.font(sp.FONT_TXT, 26), fill=sp.rgba(P['soft']), anchor='mm')
        elif BRK == 'eyes':
            g.text((CX, CY - 20), 'let your eyes rest', font=sp.font(sp.FONT_TXT, 56), fill=sp.rgba(P['ink']), anchor='mm')
            g.text((CX, CY + 50), 'stretch, sip some water', font=sp.font(sp.FONT_TXT, 30), fill=sp.rgba(P['soft']), anchor='mm')
        return im

    def focus_layer(s, total_s, rnd):
        left = total_s - s
        if FOC == 'd':
            im = sp.layer(LD, P, left / total_s, sp.mmss(left), f'focus  ·  round {rnd} of {a.rounds}', sub)
            return strip(im, P, rnd - 1, s / total_s, a.rounds)
        return sp.layer(LF, P, left / total_s, sp.mmss(left), 'focus', sub)
    FL = LD if FOC == 'd' else LF
    dbg = str(tmp / 'dbg.png'); bg_png(LD, P, dbg, [(440, 80, 1480, 210), (700, 240, 1220, 915)])
    if FOC == 'd':
        fbg = dbg


    if a.stills:
        def save(im, n): im.convert('RGB').save(out / n, quality=88)
        p = Image.open(plain).convert('RGBA'); sp.card(P, intro_lines, tmp / 'i.png'); p.alpha_composite(Image.open(tmp / 'i.png')); save(p, 'intro.jpg')
        f = sp.hog_still(FL, fbg, 'focus', N); f.alpha_composite(focus_layer(a.focus * 18, a.focus * 60, min(2, a.rounds))); save(f, 'focus.jpg')
        T = a.brk * 60
        if BRK == 'breathe':
            b = sp.hog_still(LB, bbg, 'break', N); b.alpha_composite(breath_frame(2.2, P)); b.alpha_composite(break_layer(T // 2, T)); save(b, 'break.jpg')
            save(b, 'end.jpg')
        else:
            av = tmp / 'a1.png'
            aimg = Image.new('RGB', (W, H)); 
            import subprocess as _s
            aura_video(P, str(tmp / 'aura.mp4'), AURA); _s.run(['ffmpeg', '-v', 'error', '-y', '-ss', '7', '-i', str(tmp / 'aura.mp4'), '-frames:v', '1', str(av)], check=True)
            disc = Image.open(av).convert('RGBA'); cx, cy, d = LB['ring']; sw = max(10, d * .035); r = d / 2 - sw * 1.6
            ImageDraw.Draw(disc).ellipse((cx - r, cy - r, cx + r, cy + r), fill=aura_disc(P, AURA)); disc.convert('RGB').save(tmp / 'aurabg.png')
            e = sp.hog_still(LB, str(tmp / 'aurabg.png'), 'break', N); e.alpha_composite(break_layer(8, T)); save(e, 'break.jpg' if BRK == 'eyes' else 'end.jpg')
            if BRK == 'eyes':
                e2 = sp.hog_still(LB, str(tmp / 'aurabg.png'), 'break', N); e2.alpha_composite(break_layer(T // 2, T)); save(e2, 'end.jpg')
            else:
                b = sp.hog_still(LB, bbg, 'break', N); b.alpha_composite(breath_frame(2.2, P)); b.alpha_composite(break_layer(T // 2, T)); save(b, 'break.jpg')
        save(sp.outro_still(None, P, tmp, N), 'outro.jpg')
        return

    if 'intro' in want:
        sp.card(P, intro_lines, tmp / 'i.png'); sp.fade_piece(plain, tmp / 'i.png', 6.5, str(out / 'intro.mp4'))
    floop = str(tmp / 'floop.mp4')
    if want & {'focus', 'end'}:
        sp.hog_loop(look, FL, fbg, 'focus', floop)
    if 'focus' in want:
        T = a.focus * 60
        if FOC == 'd':   # each round shows its own progress, so each round gets its own piece
            for rnd in range(1, a.rounds + 1):
                rp.timer_piece_full(floop, (focus_layer(s, T, rnd) for s in range(T)), T, str(out / f'focus_{rnd}.mp4'))
            import shutil; shutil.copy(out / 'focus_1.mp4', out / 'focus.mp4')
        else:
            rp.timer_piece_full(floop, (focus_layer(s, T, 1) for s in range(T)), T, str(out / 'focus.mp4'))
    if 'break' in want:
        T = a.brk * 60
        bl = str(tmp / 'bloop.mp4'); sp.hog_loop(look, LB, bbg, 'break', bl)
        if BRK == 'eyes':
            base = aura_base(look, P, str(tmp / 'abase.mp4'), tmp, AURA)
            rp.timer_piece_full(base, (break_layer(s, T) for s in range(T)), T, str(out / 'break.mp4'))
            bl = None
    if 'break' in want and BRK != 'eyes':
        T = a.brk * 60
        bd = tmp / 'breath'; bd.mkdir()
        n = int((BREATH[0] + BREATH[1]) * FPS)
        for i in range(n):
            breath_frame(i / FPS, P).save(bd / f'f{i:05d}.png')
        # 50 s of the sofa hedgehog with the breathing guide (5 whole breaths)
        breathe = str(tmp / 'breathe.mp4')
        rp.run(['ffmpeg', '-v', 'error', '-y', '-i', bl, '-stream_loop', '-1', '-framerate', str(FPS), '-i', str(bd / 'f%05d.png'),
                '-filter_complex', '[0:v][1:v]overlay=format=auto:shortest=1,format=yuv420p', '-t', str(rp.clip_seconds(bl)),
                '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-g', '1200', breathe])
        base = str(tmp / 'bbase.mp4')
        if eye:
            el = aura_base(look, P, str(tmp / 'abase.mp4'), tmp, AURA)
            rp.run(['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-i', el, '-stream_loop', '-1', '-i', breathe,
                    '-filter_complex', f'[0:v]trim=0:{EYE_S + 1.5},setpts=PTS-STARTPTS[e];[1:v]trim=0:{T - EYE_S + 1},setpts=PTS-STARTPTS[b];'
                    f'[e][b]xfade=transition=fade:duration=1.5:offset={EYE_S},format=yuv420p',
                    '-t', str(T), '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', base])
        else:
            base = breathe
        rp.timer_piece_full(base, (break_layer(s, T) for s in range(T)), T, str(out / 'break.mp4'))
    if 'end' in want:
        sp.layer(FL, P, 1, 'done!', 'you did it', sub, done=True).save(tmp / 'end.png')
        rp.run(['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-i', floop, '-loop', '1', '-i', str(tmp / 'end.png'),
                '-filter_complex', '[0:v][1:v]overlay=format=auto,format=yuv420p', '-t', '5', *rp.ENC, str(out / 'end.mp4')])
    if 'outro' in want:
        OL = dict(ring=(960, 380, 380)); obg = str(tmp / 'obg.png'); sp.base_png(OL, P, obg)
        ol = str(tmp / 'loop_outro.mp4'); sp.hog_loop(look, OL, obg, 'break', ol)
        sp.outro_card(P, OL, tmp / 'o.png'); sp.fade_piece(ol, tmp / 'o.png', 15, str(out / 'outro.mp4'), loop=True)
