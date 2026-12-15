"""The simple style: a plain colour, a small hedgehog inside a ring that
empties as the minutes pass, and the time counting down.

A simple look is named  simple-<layout>-<colour>,  for example
simple-center-sage. Layouts: corner, center, side, bottom.
Colours: studio/simple/palettes.json (add more there).

render_pieces.py hands simple looks to this file, so the workflows, the
joiner and the studio page work the same way as for the plaid looks.
"""
import json, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

import render_pieces as rp

HERE = Path(__file__).resolve().parent
W, H = rp.W, rp.H
FONT_NUM = str(HERE / 'assets/fonts/Inter-Bold.otf')
FONT_TXT = str(HERE / 'assets/fonts/ZenKakuGothicNew-Bold.ttf')
SS = 3  # supersampling for smooth rings

# where things go, per layout: ring centre and size, time, label
LAYOUTS = {
    'corner': dict(ring=(1660, 760, 330), time=(1660, 948, 64, 'mt'), label=(1660, 1028, 26, 'mt')),
    'center': dict(ring=(960, 460, 470), time=(960, 740, 120, 'mt'), label=(960, 885, 30, 'mt')),
    'side':   dict(ring=(600, 540, 520), time=(1000, 440, 240, 'lt'), label=(1006, 385, 40, 'ls'), sub=(1006, 735, 32, 'lt')),
    'bottom': dict(ring=(250, 860, 300), time=(460, 822, 88, 'lt'), label=(1760, 878, 30, 'rs'), bar=(460, 930, 1760, 10)),
}
# the visible part of each hedgehog clip (desk / sofa) and how tall it is drawn inside the ring
CLIP_BOX = {'focus': ((240, 70, 840, 1012), .68), 'break': ((170, 70, 910, 930), .64)}


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgba(c):
    if isinstance(c, list):
        return rgb(c[0]) + (round(255 * c[1]),)
    return rgb(c) + (255,)


def plaid_palette(name):
    """Timer colours for a plaid background: see-through frosted glass (the plaid
    blurred and a little darker) with cream writing, so the plaid still shows."""
    look = json.loads((HERE / 'looks' / name / 'look.json').read_text())
    cream = (look.get('ink_on_dark') or ['#FFF6EA'])[0]
    return {'name': look.get('name', name), 'bg': '#2A1F24', 'disc': ['#1E1418', .35], 'track': ['#FFFFFF', .28], 'acc': '#FFD98A',
            'ink': cream, 'soft': [cream, .88], 'plaid': name}


def parse(look):
    """simple-<layout>-<colour>, or fire-<layout>-<background>[_<fireplace colours>].
    The background is a colour from palettes.json or a plaid look's folder name.
    Fireplace colours: a colour name, or a set from fireplaces.json (classic,
    redbrick). Without one, the fireplace matches the background."""
    style, layout, colour = look.split('-', 2)
    if style == 'fire' and layout not in ('corner', 'bottom'):
        raise SystemExit('the fireplace style uses the corner or bottom layout')
    pals = json.loads((HERE / 'simple/palettes.json').read_text())
    fires = json.loads((HERE / 'simple/fireplaces.json').read_text())
    fire_key = ''
    if style == 'fire' and '_' in colour:
        colour, fire_key = colour.split('_', 1)
    if colour in pals:
        P = dict(pals[colour])
    elif style == 'fire' and (HERE / 'looks' / colour / 'look.json').exists():
        P = plaid_palette(colour)
        fire_key = fire_key or 'classic'
    else:
        raise SystemExit(f'unknown look {look}: colours {list(pals)}')
    if layout not in LAYOUTS:
        raise SystemExit(f'unknown layout {layout}: {list(LAYOUTS)}')
    if fire_key:
        if fire_key in fires:
            P['fire'] = fires[fire_key]
        elif fire_key in pals:
            P['fire'] = pals[fire_key]['fire']
        else:
            raise SystemExit(f'unknown fireplace colours {fire_key}')
    return LAYOUTS[layout], layout, P


def font(path, size):
    return ImageFont.truetype(path, size)


def ring_img(d, frac, P):
    """The ring at full size: a faint track, the time left as a thick arc,
    and a dot at its end."""
    D = d * SS
    sw = max(10, d * .035) * SS
    im = Image.new('RGBA', (D, D), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    pad = sw / 2 + 2 * SS
    box = (pad, pad, D - pad, D - pad)
    g.ellipse(box, outline=rgba(P['track']), width=round(sw))
    R = (D - 2 * pad) / 2
    c = D / 2
    import math
    if frac > 0.0005:
        arc = Image.new('RGBA', (D, D), (0, 0, 0, 0))
        ga = ImageDraw.Draw(arc)
        ga.arc(box, -90, -90 + 360 * frac, fill=rgba(P['acc']), width=round(sw))
        for ang in (-90, -90 + 360 * frac):  # round ends
            a = math.radians(ang)
            x, y = c + R * math.cos(a), c + R * math.sin(a)
            ga.ellipse((x - sw / 2, y - sw / 2, x + sw / 2, y + sw / 2), fill=rgba(P['acc']))
        im.alpha_composite(arc)
    a = math.radians(-90 + 360 * frac)
    x, y = c + R * math.cos(a), c + R * math.sin(a)
    r1, r2 = sw * .95, sw * .95 + sw * .35
    g.ellipse((x - r2, y - r2, x + r2, y + r2), fill=rgba(P['bg']))
    g.ellipse((x - r1, y - r1, x + r1, y + r1), fill=rgba(P['acc']))
    return im.resize((d, d), Image.LANCZOS)


def panel(im, box):
    """Frosted glass over the plaid: the plaid shows through, softly blurred and
    a little darker, so the timer reads well without a white box."""
    from PIL import ImageFilter
    box = [int(v) for v in box]
    mask = Image.new('L', (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle(box, radius=40, fill=255)
    blurred = im.filter(ImageFilter.GaussianBlur(14))
    tint = Image.new('RGBA', (W, H), (24, 16, 20, 105))
    frosted = Image.alpha_composite(blurred, tint)
    im.paste(frosted, (0, 0), mask)
    ImageDraw.Draw(im).rounded_rectangle(box, radius=40, outline=(255, 255, 255, 60), width=2)


def base_png(L, P, path, disc=True):
    if P.get('plaid'):
        look = rp.load_look(P['plaid'])
        tmpbg = Path(tempfile.mkdtemp()) / 'p.png'
        rp.make_background(look, str(tmpbg))
        im = Image.open(tmpbg).convert('RGBA')
        if not disc:
            panel(im, (500, 360, 1420, 680))
        elif 'bar' in L:
            panel(im, (40, 690, 1880, 1050))
        elif 'time' in L:
            cx, cy, d = L['ring']
            panel(im, (cx - d // 2 - 60, cy - d // 2 - 40, cx + d // 2 + 60, min(1060, L['label'][1] + 40)))
        else:
            panel(im, (400, 150, 1520, 900))
    else:
        im = Image.new('RGBA', (W, H), rgba(P['bg']))
    if disc:
        cx, cy, d = L['ring']
        sw = max(10, d * .035)
        r = d / 2 - sw * 1.6
        big = Image.new('RGBA', (W * 1, H * 1), (0, 0, 0, 0))
        g = ImageDraw.Draw(big)
        g.ellipse((cx - r, cy - r, cx + r, cy + r), fill=rgba(P['disc']))
        im.alpha_composite(big)
    im.convert('RGB').save(path)


def hog_geom(L, kind):
    (x0, y0, x1, y1), k = CLIP_BOX[kind]
    cx, cy, d = L['ring']
    h = round(d * k / 2) * 2
    w = round((x1 - x0) * h / (y1 - y0) / 2) * 2
    return (x0, y0, x1 - x0, y1 - y0), (w, h), (round(cx - w / 2), round(cy + d / 2 - d * .14 - h))


def hog_loop(look, L, bg, kind, out):
    crop, (w, h), (x, y) = hog_geom(L, kind)
    speed = rp.STUDY_SPEED if kind == 'focus' else float(look.get('hog_speed', 0.8))
    clip = rp.hog_clip(kind, look.get('night'))
    n = round(rp.clip_seconds(clip) / speed, 2)
    rp.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', str(rp.FPS), '-i', bg,
            '-c:v', 'libvpx-vp9', '-i', str(clip), '-filter_complex',
            f'[1:v]setpts=(PTS-STARTPTS)/{speed},fps={rp.FPS},crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]},'
            f'scale={w}:{h}:flags=lanczos,trim=duration={n},setpts=PTS-STARTPTS[h];[0:v]trim=duration={n}[b];'
            f'[b][h]overlay={x}:{y}:format=auto,format=yuv420p',
            '-t', str(n), '-r', str(rp.FPS), '-c:v', 'libx264', '-preset', 'slow', '-crf', '14',
            '-g', '1200', '-keyint_min', '1200', out])


def hog_still(L, bg, kind, night=False):
    crop, (w, h), (x, y) = hog_geom(L, kind)
    tmp = Path(tempfile.mkdtemp()) / 'h.png'
    # at the desk, 10 s in her eyes are open (at 3 s she looks down at the page and they look closed)
    at = '10' if kind == 'focus' else '3'
    rp.run(['ffmpeg', '-v', 'error', '-y', '-c:v', 'libvpx-vp9', '-ss', at, '-i', str(rp.hog_clip(kind, night)),
            '-frames:v', '1', str(tmp)])
    im = Image.open(bg).convert('RGBA')
    hog = Image.open(tmp).convert('RGBA').crop((crop[0], crop[1], crop[0] + crop[2], crop[1] + crop[3]))
    im.alpha_composite(hog.resize((w, h), Image.LANCZOS), (x, y))
    return im


def text(g, xy, s, path, P, key='ink'):
    x, y, size, anchor = xy
    col = rgba(P[key]) if key == 'ink' else rgba(P['soft'])
    g.text((x, y), s, font=font(path, size), fill=col, anchor=anchor)


def layer(L, P, frac, time_s, label, sub='', done=False):
    """Everything that changes each second, on a transparent picture."""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    cx, cy, d = L['ring']
    im.alpha_composite(ring_img(d, frac, P), (cx - d // 2, cy - d // 2))
    g = ImageDraw.Draw(im)
    text(g, L['time'], time_s, FONT_NUM, P)
    text(g, L['label'], label, FONT_TXT, P, 'soft')
    if 'sub' in L and sub:
        text(g, L['sub'], sub, FONT_TXT, P, 'soft')
    if 'bar' in L:
        x0, y, x1, th = L['bar']
        g.rounded_rectangle((x0, y, x1, y + th), radius=th // 2, fill=rgba(P['track']))
        fill_to = x1 if done else x0 + (x1 - x0) * (1 - frac)
        if fill_to > x0 + th:
            g.rounded_rectangle((x0, y, fill_to, y + th), radius=th // 2, fill=rgba(P['acc']))
    return im


def mmss(s):
    return f'{s // 60}:{s % 60:02d}'


def frames(L, P, minutes, label, sub):
    total = minutes * 60
    for s in range(total):
        left = total - s
        yield layer(L, P, left / total, mmss(left), label, sub)


def card(P, lines, path, hog=None):
    """A centred title card (intro / outro text)."""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    for (y, size, s, key, fpath) in lines:
        g.text((W // 2, y), s, font=font(fpath, size), fill=rgba(P[key]) if key == 'ink' else rgba(P['soft']), anchor='mm')
    im.save(path)


def fade_piece(bg_video_or_png, overlay, seconds, out, loop=False):
    inp = ['-stream_loop', '-1', '-i', bg_video_or_png] if loop else ['-loop', '1', '-framerate', str(rp.FPS), '-i', bg_video_or_png]
    rp.run(['ffmpeg', '-v', 'error', '-y', *inp, '-loop', '1', '-framerate', str(rp.FPS), '-i', str(overlay),
            '-filter_complex',
            f'[1:v]format=rgba,fade=t=in:st=0.3:d=1:alpha=1,fade=t=out:st={seconds - 1}:d=0.8:alpha=1[t];'
            f'[0:v][t]overlay=format=auto:shortest=1,format=yuv420p',
            '-t', str(seconds), *rp.ENC, out])


def render(a, out):
    L, layout, P = parse(a.look)
    look = {'hog_speed': 0.8, 'night': a.night}
    N = a.night
    FIRE = a.look.startswith('fire-')
    if FIRE:
        import fireplace as fp
    tmp = Path(tempfile.mkdtemp())
    bg = str(tmp / 'bg.png'); base_png(L, P, bg)
    plain = str(tmp / 'plain.png'); base_png(L, P, plain, disc=False)
    total = a.rounds * (a.focus + a.brk) - (a.brk if a.no_last_break else 0)
    length = {60: '1 hour', 90: '1.5 hours', 120: '2 hours', 150: '2.5 hours', 180: '3 hours', 210: '3.5 hours', 240: '4 hours'}.get(total, '')
    sub = f'pomodoro {a.focus} / {a.brk}'
    intro_lines = [(470, 96, 'study with me', 'ink', FONT_TXT),
                   (590, 38, (length + '  ·  ' if length else '') + f'pomodoro {a.focus} / {a.brk}  ·  no music', 'soft', FONT_TXT)]
    want = set(a.only.split(',')) if a.only else {'intro', 'focus', 'break', 'end', 'outro'}

    if a.stills:
        def save(im, n): im.convert('RGB').save(out / n, quality=88)
        p = Image.open(plain).convert('RGBA'); card(P, intro_lines, tmp / 'i.png'); p.alpha_composite(Image.open(tmp / 'i.png')); save(p, 'intro.jpg')
        if FIRE:
            fr = fp.render_frames(P, tmp / 'ff', still_at=1.3) / 'f00000.png'
            hs = lambda kind: fp.still(look, L, layout, bg, fr, kind, sys.modules[__name__])
        else:
            hs = lambda kind: hog_still(L, bg, kind, N)
        f = hs('focus'); f.alpha_composite(layer(L, P, .75, mmss(a.focus * 45), 'focus', sub)); save(f, 'focus.jpg')
        b = hs('break'); b.alpha_composite(layer(L, P, .6, mmss(round(a.brk * 36)), 'break', sub)); save(b, 'break.jpg')
        e = hs('focus'); e.alpha_composite(layer(L, P, 1, 'done!', 'you did it', sub, done=True)); save(e, 'end.jpg')
        o = outro_still(L, P, tmp, N); save(o, 'outro.jpg')
        return

    loops = {}
    if FIRE and want & {'focus', 'break', 'end'}:
        ffr = fp.render_frames(P, tmp / 'ff')
    def loop(kind):
        if kind not in loops:
            loops[kind] = str(tmp / f'loop_{kind}.mp4')
            if FIRE:
                fp.base_loop(look, L, layout, bg, ffr, kind, loops[kind], sys.modules[__name__])
            else:
                hog_loop(look, L, bg, kind, loops[kind])
        return loops[kind]
    if 'intro' in want:
        card(P, intro_lines, tmp / 'i.png'); fade_piece(plain, tmp / 'i.png', 6.5, str(out / 'intro.mp4'))
    if 'focus' in want:
        rp.timer_piece_full(loop('focus'), frames(L, P, a.focus, 'focus', sub), a.focus * 60, str(out / 'focus.mp4'))
    if 'break' in want:
        rp.timer_piece_full(loop('break'), frames(L, P, a.brk, 'break', sub), a.brk * 60, str(out / 'break.mp4'))
    if 'end' in want:
        layer(L, P, 1, 'done!', 'you did it', sub, done=True).save(tmp / 'end.png')
        rp.run(['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-i', loop('focus'), '-loop', '1', '-i', str(tmp / 'end.png'),
                '-filter_complex', '[0:v][1:v]overlay=format=auto,format=yuv420p', '-t', '5', *rp.ENC, str(out / 'end.mp4')])
    if 'outro' in want:
        OL = dict(ring=(960, 380, 380))
        obg = str(tmp / 'obg.png'); base_png(OL, P, obg)
        ol = str(tmp / 'loop_outro.mp4'); hog_loop(look, OL, obg, 'break', ol)
        outro_card(P, OL, tmp / 'o.png')
        fade_piece(ol, tmp / 'o.png', 15, str(out / 'outro.mp4'), loop=True)
    return {'intro': 6.5, 'outro': 15, 'end': 5}


def outro_card(P, OL, path):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    cx, cy, d = OL['ring']
    im.alpha_composite(ring_img(d, 1, P), (cx - d // 2, cy - d // 2))
    g = ImageDraw.Draw(im)
    for (y, size, s, key, fp) in [(680, 64, 'thanks for studying with me', 'ink', FONT_TXT),
                                  (780, 34, 'Daftari Notes  ·  a handwriting notebook app with an AI tutor', 'soft', FONT_TXT),
                                  (840, 30, 'join the Android test  ·  link in the description', 'soft', FONT_TXT)]:
        g.text((W // 2, y), s, font=font(fp, size), fill=rgba(P[key]) if key == 'ink' else rgba(P['soft']), anchor='mm')
    im.save(path)


def outro_still(L, P, tmp, night=False):
    OL = dict(ring=(960, 380, 380))
    obg = str(tmp / 'obg.png'); base_png(OL, P, obg)
    im = hog_still(OL, obg, 'break', night)
    outro_card(P, OL, tmp / 'o.png')
    im.alpha_composite(Image.open(tmp / 'o.png'))
    return im
