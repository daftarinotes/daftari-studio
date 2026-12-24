"""The game room: Sabri studies in a 90s room shown on the screen of an old handheld console.
Made for a viewer studying for his board exams (Soaad, 24-25 Dec).

    python studio/render_pieces.py --look game-boards --focus 55 --break 5 --rounds 3 --out pieces/

- Focus: the room loop (assets/gameroom/screen_loop.mp4: Sabri in brown headphones at his desk, the
  retro computer, the cork board, the arcade, soft 90s light), made once from Soaad's clip and pictures.
  The arcade screen shows a short nudge that changes every 15 minutes. The LCD on the right counts down.
- Break: the screen goes black, "STAGE n CLEAR!", an affirmation types itself out; then pixel Sabri
  stretches (4 poses); then "GET READY / STAGE n+1" types. After the last stage: "GAME COMPLETE".
- Sound (join.py, full-day style): soft rain + brown noise, a bell when focus starts and ends,
  quiet blips while letters type, a little chime when stretch time starts.
"""
import json, math, subprocess, tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import render_pieces as rp
import gameroom_pixels as px

HERE = Path(__file__).resolve().parent
A = HERE / 'assets/gameroom'
W, H, FPS = rp.W, rp.H, rp.FPS
MONO = str(HERE / 'assets/fonts/DejaVuSansMono-Bold.ttf')
SANS = str(HERE / 'assets/fonts/DejaVuSans-Bold.ttf')
LAY = json.loads((A / 'layout.json').read_text())
SX0, SY0, SX1, SY1 = LAY['screen']
BW, BH = SX1 - SX0 + 1, SY1 - SY0 + 1
LCD = (1628, 300, 1834, 712)

# what the arcade says, four per stage (every 15 minutes); indexes into layout.json "nudges"
NUDGE_PLAN = [[0, 1, 2, 3], [4, 5, 6, 3], [7, 0, 2, 8], [0, 1, 2, 3], [4, 5, 6, 3], [7, 0, 2, 8]]
BREAKS = [
    (("YOU SHOWED UP TODAY.", "THAT'S THE HARDEST PART."), 'drink some water', ['reach', 'side', 'neck', 'shoulders']),
    (("SLOW PROGRESS", "IS STILL PROGRESS."), 'roll your shoulders', ['twist', 'fold', 'breathe', 'reach']),
    (("YOUR BRAIN IS SAVING", "PROGRESS. LET IT REST."), 'look out a window', ['shoulders', 'neck', 'child', 'breathe']),
    (("YOU KNOW MORE", "THAN YOU THINK."), 'stand up and stretch', ['reach', 'side', 'twist', 'breathe']),
    (("EVERY PAGE YOU FINISH", "IS ONE LESS TO WORRY ABOUT."), 'drink some water', ['shoulders', 'fold', 'neck', 'breathe']),
]
NEXT_SUB = {2: 'you already did the hard part', 3: "last one. you've got this", 4: 'keep the rhythm', 5: 'almost there'}
POSE = {k: (t, s) for k, t, s in px.POSES}

_frame = None


def frame():
    global _frame
    if _frame is None:
        _frame = Image.open(A / 'frame.png').convert('RGBA')
    return _frame


# ---------- the LCD clock ----------
SEG = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abcfgd'}


def seven(d, x, y, w, h, ch, col, t):
    g = t * .6
    P = {'a': [(x + g, y), (x + w - g, y), (x + w - g - t, y + t), (x + g + t, y + t)],
         'd': [(x + g + t, y + h - t), (x + w - g - t, y + h - t), (x + w - g, y + h), (x + g, y + h)],
         'g': [(x + g, y + h / 2), (x + g + t, y + h / 2 - t / 2), (x + w - g - t, y + h / 2 - t / 2), (x + w - g, y + h / 2), (x + w - g - t, y + h / 2 + t / 2), (x + g + t, y + h / 2 + t / 2)],
         'f': [(x, y + g), (x + t, y + g + t), (x + t, y + h / 2 - g), (x, y + h / 2 - g / 2)],
         'b': [(x + w, y + g), (x + w, y + h / 2 - g / 2), (x + w - t, y + h / 2 - g), (x + w - t, y + g + t)],
         'e': [(x, y + h / 2 + g / 2), (x + t, y + h / 2 + g), (x + t, y + h - g - t), (x, y + h - g)],
         'c': [(x + w, y + h / 2 + g / 2), (x + w, y + h - g), (x + w - t, y + h - g - t), (x + w - t, y + h / 2 + g)]}
    for s in SEG.get(ch, ''):
        d.polygon(P[s], fill=col)


def lcd(label, time, stage):
    """The LCD panel picture (its own size), drawn at 3x and made small, so the digits are smooth."""
    S = 3; x0, y0, x1, y1 = LCD
    l = Image.new('RGBA', ((x1 - x0) * S, (y1 - y0) * S), (0, 0, 0, 0)); d = ImageDraw.Draw(l); W_, H_ = l.size
    bg = tuple(int(v) for v in np.median(np.asarray(frame().convert('RGB').crop((1600, 700, 1640, 740))).reshape(-1, 3), 0))
    d.rounded_rectangle((0, 0, W_ - 1, H_ - 1), 18 * S, fill=bg + (255,), outline=(170, 158, 132, 255), width=3 * S)
    d.rounded_rectangle((12 * S, 12 * S, W_ - 12 * S, H_ - 12 * S), 12 * S, fill=(70, 66, 60, 255))
    d.rounded_rectangle((20 * S, 20 * S, W_ - 20 * S, H_ - 20 * S), 8 * S, fill=(158, 170, 138, 255))
    w_, h_ = W_ / S, H_ / S
    d.text((W_ / 2, (h_ * .2) * S), label, font=ImageFont.truetype(SANS, 19 * S), fill=(40, 46, 36, 255), anchor='mm')
    dw = (w_ - 58) / 4.5; dh = dw * 2.6; gap = dw * .18; x = (w_ - (4 * dw + 3 * gap + dw * .35)) / 2; yy = h_ * .5 - dh / 2
    xs = [x, x + dw + gap, x + 2 * dw + 2 * gap + dw * .35, x + 3 * dw + 3 * gap + dw * .35]
    for i, xx in enumerate(xs):
        seven(d, xx * S, yy * S, dw * S, dh * S, '8', (150, 162, 131, 255), dw * .2 * S)       # faint unlit segments
        seven(d, xx * S, yy * S, dw * S, dh * S, time.replace(':', '')[i], (34, 40, 32, 255), dw * .2 * S)
    cxp = x + 2 * dw + gap + (gap + dw * .35) / 2
    for cy in (yy + dh * .3, yy + dh * .7):
        d.ellipse(((cxp - 3.6) * S, (cy - 3.6) * S, (cxp + 3.6) * S, (cy + 3.6) * S), fill=(34, 40, 32, 255))
    if stage:
        d.text((W_ / 2, (h_ * .8) * S), stage, font=ImageFont.truetype(MONO, 17 * S), fill=(40, 46, 36, 255), anchor='mm')
    return l.resize((x1 - x0, y1 - y0), Image.LANCZOS)


def mmss(s):
    s = max(0, int(math.ceil(s))); return f'{s // 60:02d}:{s % 60:02d}'


_shadow = None


def console_over(label, time, stage):
    """The console with its LCD, as a full-frame picture with the screen left see-through."""
    global _shadow
    fr = frame().copy()
    fr.alpha_composite(lcd(label, time, stage), LCD[:2])
    return fr


# ---------- the screen pictures for the breaks ----------
F_BIG, F_MID = ImageFont.truetype(MONO, 50), ImageFont.truetype(MONO, 32)
GOLD, BLUE, GREY, INK = (255, 214, 90), (120, 230, 255), (200, 200, 200), (10, 12, 14)
CPS = 16      # letters typed per second


def scanlines(im, k=.93):
    a = np.asarray(im).astype(np.float32); a[::3] *= k; return Image.fromarray(a.astype(np.uint8))


def typed(t, title, lines, sub, start=1.0):
    """Black screen: a small title, then lines that type themselves out with a blinking block cursor."""
    im = Image.new('RGB', (BW, BH), INK); d = ImageDraw.Draw(im)
    if title and t > .3:
        d.text((BW / 2, 170), title, font=F_MID, fill=BLUE, anchor='mm')
    n = int(max(0, t - start) * CPS); shown = 0; cur = None; y = 320 if title else 290; x0 = BW / 2
    for line in lines:
        k = max(0, min(len(line), n - shown)); x0 = BW / 2 - d.textlength(line, font=F_BIG) / 2
        d.text((x0, y), line[:k], font=F_BIG, fill=GOLD, anchor='lm')
        if k < len(line) and cur is None:
            cur = (x0 + d.textlength(line[:k], font=F_BIG) + 4, y)
        shown += len(line); y += 80
    if cur is None:
        cur = (x0 + d.textlength(lines[-1], font=F_BIG) + 4, y - 80)
    if int(t * 2.5) % 2 == 0:
        d.rectangle((cur[0], cur[1] - 26, cur[0] + 26, cur[1] + 26), fill=GOLD)
    if sub and n > sum(map(len, lines)) + 8:
        d.text((BW / 2, y + 70), sub, font=F_MID, fill=GREY, anchor='mm')
    return scanlines(im), min(n, sum(map(len, lines)))


def stretch(t, name, k, of):
    G = px.G; im = Image.new('RGB', (BW, BH), G[3]); d = ImageDraw.Draw(im)
    d.text((BW / 2, 80), 'STRETCH TIME!', font=ImageFont.truetype(MONO, 46), fill=G[0], anchor='mm')
    alt = name + '_b' if name in ('reach', 'side') else name
    p = px.pose(name if int(t * 1.5) % 2 == 0 else alt).convert('RGB').resize((48 * 9, 48 * 9), Image.NEAREST)
    im.paste(p, ((BW - 432) // 2, 110))
    title, sub = POSE[name]
    d.text((BW / 2, 580), title, font=ImageFont.truetype(MONO, 40), fill=G[0], anchor='mm')
    d.text((BW / 2, 630), sub, font=ImageFont.truetype(MONO, 28), fill=G[1], anchor='mm')
    d.text((BW - 60, BH - 40), f'{k}/{of}', font=ImageFont.truetype(MONO, 26), fill=G[1], anchor='mm')
    return scanlines(im, .96)


def compose(screen, label, time, stage, fade=1.0):
    base = Image.new('RGB', (W, H), (0, 0, 0))
    if fade > 0:
        s = screen if fade >= 1 else Image.eval(screen, lambda v: int(v * fade))
        base.paste(s, (SX0, SY0))
    b = base.convert('RGBA'); b.alpha_composite(console_over(label, time, stage)); return b.convert('RGB')


class Writer:
    """Frames to one piece, with the studio's encoder settings; repeated frames are cheap."""
    def __init__(self, out):
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                                   '-i', '-', *rp.ENC, out], stdin=subprocess.PIPE)
        self.key = None; self.buf = None

    def put(self, key, make):
        if key != self.key:
            self.key, self.buf = key, make().tobytes()
        self.p.stdin.write(self.buf)

    def close(self):
        self.p.stdin.close()
        if self.p.wait():
            raise SystemExit('ffmpeg failed')


# ---------- the pieces ----------
def typed_piece(out, secs, title, lines, sub, label, timefn, stage, events, t0, fade_in=.6, fade_out=.8):
    w = Writer(out); last = 0
    for i in range(int(secs * FPS)):
        t = i / FPS
        f = min(1, t / fade_in) if fade_in else 1
        if fade_out and t > secs - fade_out:
            f = min(f, (secs - t) / fade_out)
        scr_key = (int(max(0, t - 1) * CPS), int(t * 2.5) % 2, t > .3)
        def make(t=t, f=f):
            return compose(typed(t, title, lines, sub)[0], label, timefn(t), stage, f)
        n = int(max(0, t - 1) * CPS)
        if n > last and n <= sum(map(len, lines)):
            events.append((t0 + t, 'blip'))
        last = n
        w.put((scr_key, timefn(t), round(f, 2)), make)
    w.close()


def focus_piece(out, secs, stage, of, nudges, tmp):
    """The room loop + the console, the LCD and the arcade's nudge, made one picture per second."""
    patches = [Image.open(A / f'arcade_{k}.png').convert('RGB') for k in nudges]
    ax0, ay0, _, _ = LAY['arcade_box']
    p = subprocess.Popen(
        ['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-i', str(A / 'screen_loop.mp4'),
         '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', '1', '-i', '-',
         '-filter_complex',
         f'[0:v]fps={FPS},crop={BW}:{BH}:0:0,fade=t=in:st=0:d=0.8,fade=t=out:st={secs - .8}:d=0.8,pad={W}:{H}:{SX0}:{SY0}:black[b];'
         f'[1:v]fps={FPS}[c];[b][c]overlay=0:0:format=auto:eof_action=pass,format=yuv420p',
         '-t', str(secs), *rp.ENC, out], stdin=subprocess.PIPE)
    lab = f'STAGE {stage}/{of}'
    for s in range(int(secs)):
        fr = console_over('FOCUS', mmss(secs - s), lab)
        k = min(len(patches) - 1, s // 900)
        fr.paste(patches[k], (SX0 + ax0, SY0 + ay0))
        p.stdin.write(fr.tobytes())
        rp.PROG['done'] = rp.PROG.get('done', 0) + 1
        if s % 120 == 0:
            rp.progress(f'Stage {stage} of {of}', 3 + 90 * rp.PROG['done'] / max(1, int(__import__('os').environ.get('PROGRESS_TOTAL', 1))))
    p.stdin.close()
    if p.wait():
        raise SystemExit(f'ffmpeg failed for {out}')


def break_piece(out, secs, nth, rounds, events, t0, hours='3 hours'):
    lines, sub, poses = BREAKS[(nth - 1) % len(BREAKS)]
    last_one = nth >= rounds
    w = Writer(out); typed_len = 30.0; ready = 30.0
    stretch_len = secs - typed_len - ready; per = stretch_len / len(poses)
    lastn = lastr = 0; stage = f'STAGE {nth}/{rounds}'
    events.append((t0 + typed_len, 'chime'))
    for i in range(int(secs * FPS)):
        t = i / FPS; left = mmss(secs - t)
        if t < typed_len:
            n = int(max(0, t - 1) * CPS)
            if lastn < n <= sum(map(len, lines)):
                events.append((t0 + t, 'blip'))
            lastn = n
            w.put(('a', n, int(t * 2.5) % 2, t > .3, left, min(1, t / .6) >= 1),
                  lambda t=t, left=left: compose(typed(t, f'STAGE {nth} CLEAR!', lines, sub)[0], 'BREAK', left, stage, min(1, t / .6)))
        elif t < typed_len + stretch_len:
            ts = t - typed_len; k = int(ts // per); name = poses[k]
            w.put(('s', k, int(ts * 1.5) % 2, left),
                  lambda ts=ts, name=name, k=k, left=left: compose(stretch(ts, name, k + 1, len(poses)), 'BREAK', left, stage))
        else:
            tr = t - typed_len - stretch_len
            if last_one:
                title, ls, sb = None, ('GAME COMPLETE',), f'{hours}. be proud of today.'
            else:
                title, ls, sb = None, ('GET READY', f'STAGE {nth + 1}'), NEXT_SUB.get(nth + 1, 'keep going')
            n = int(max(0, tr - 1) * CPS)
            if lastr < n <= sum(map(len, ls)):
                events.append((t0 + t, 'blip'))
            lastr = n
            f = min(1, (secs - t) / .8) if not last_one else 1
            w.put(('r', n, int(tr * 2.5) % 2, left, round(f, 2)),
                  lambda tr=tr, left=left, f=f, title=title, ls=ls, sb=sb: compose(typed(tr, title, ls, sb)[0], 'BREAK', left, stage, f))
    w.close()


def render(a, out):
    rounds = a.rounds or 3
    tmp = Path(tempfile.mkdtemp())
    if a.stills:
        def save(im, n): im.save(out / n, quality=88)
        loop0 = tmp / 'l.png'
        rp.run(['ffmpeg', '-v', 'error', '-y', '-ss', '10', '-i', str(A / 'screen_loop.mp4'), '-frames:v', '1', str(loop0)])
        scr = Image.open(loop0).convert('RGB').crop((0, 0, BW, BH))
        scr.paste(Image.open(A / 'arcade_0.png'), tuple(LAY['arcade_box'][:2]))
        save(compose(typed(3, None, ('PLAYER 1 READY',), 'study session loading...')[0], 'READY', mmss(a.focus * 60), f'STAGE 1/{rounds}'), 'intro.jpg')
        save(compose(scr, 'FOCUS', mmss(a.focus * 37), f'STAGE 1/{rounds}'), 'focus.jpg')
        save(compose(typed(4, 'STAGE 1 CLEAR!', BREAKS[0][0], BREAKS[0][1])[0], 'BREAK', mmss(a.brk * 60 - 3), f'STAGE 1/{rounds}'), 'break.jpg')
        save(compose(stretch(.2, 'reach', 1, 4), 'BREAK', mmss(a.brk * 40), f'STAGE 1/{rounds}'), 'stretch.jpg')
        save(compose(typed(5, None, ('GAME COMPLETE',), 'be proud of today.')[0], 'DONE', '00:00', f'STAGE {rounds}/{rounds}'), 'end.jpg')
        print('done:', out)
        return
    import os
    os.environ['PROGRESS_TOTAL'] = str(rounds * a.focus * 60)
    seq, dur, events, segs = [], {}, [], []
    t = 0.0

    def add(name, secs, phase):
        nonlocal t
        seq.append(name); dur[name] = secs; segs.append((t, t + secs, phase)); t += secs

    intro_len = 8.0
    typed_piece(str(out / 'intro.mp4'), intro_len, None, ('PLAYER 1 READY',), 'study session loading...', 'READY',
                lambda _t: mmss(a.focus * 60), f'STAGE 1/{rounds}', events, 0.0, fade_in=.4, fade_out=.8)
    add('intro', intro_len, 'break')
    for r in range(1, rounds + 1):
        rp.progress(f'Stage {r} of {rounds}', 3 + 90 * (r - 1) / rounds)
        events.append((t, 'start'))
        focus_piece(str(out / f'focus_{r}.mp4'), a.focus * 60, r, rounds, NUDGE_PLAN[(r - 1) % len(NUDGE_PLAN)], tmp)
        add(f'focus_{r}', a.focus * 60, 'focus')
        events.append((t, 'end'))
        total = rounds * (a.focus + a.brk)
        hours = {60: '1 hour', 90: '1.5 hours', 120: '2 hours', 150: '2.5 hours', 180: '3 hours', 240: '4 hours'}.get(total, f'{total} minutes')
        break_piece(str(out / f'break_{r}.mp4'), a.brk * 60, r, rounds, events, t, hours)
        add(f'break_{r}', a.brk * 60, 'break')
    end_len = 12.0
    typed_piece(str(out / 'end.mp4'), end_len, None, ('THANKS FOR STUDYING', 'WITH SABRI'), 'see you next time', 'DONE',
                lambda _t: '00:00', f'STAGE {rounds}/{rounds}', events, t, fade_in=.4, fade_out=2.0)
    add('end', end_len, 'break')
    mix = {'focus': [{'s': 'rain', 'lvl': 'soft', 'move': 'steady'}, {'s': 'brown', 'lvl': 'low', 'move': 'steady'}],
           'break': [{'s': 'rain', 'lvl': 'low', 'move': 'steady'}, {'s': 'brown', 'lvl': 'low', 'move': 'steady'}]}
    (out / 'pieces.json').write_text(json.dumps({
        'look': a.look, 'fullday': True, 'intro_mode': 'card', 'sequence': seq, 'durations': dur,
        'segments': segs, 'events': [(round(x, 3), k) for x, k in events], 'mix': mix}, indent=1))
    print('done:', out, f'({t / 3600:.2f} h)')
