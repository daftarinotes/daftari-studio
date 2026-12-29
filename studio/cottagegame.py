"""The cottage game: the snowy cottage (photo cabin, blue plaid, fireplace) is the game on the oat console,
for the last day of 2026 (Day 31). Planned with Soaad on 29 Dec.

    python studio/render_pieces.py --look cottagegame --focus 50 --break 10 --rounds 3 --out pieces/

- NEW GAME 2027 on the LCD, then each focus round is a LEVEL: Sabri studies by the fire in the cottage,
  seen through its snowy window, on the console screen. The side LCD counts down (LEVEL 1/3).
- Breaks on the grey LCD: LEVEL n CLEAR!, a study power-up (fixed study slot, mistake book, no zero days),
  pixel stretches, GET READY.
- The end: pixel fireworks over the cottage, 2027 UNLOCKED!, goodbye 2026.
- Sound: the fire crackling softly and low brown noise, quiet bells.
- Built on greenhouse.py (same console, LCD and break) and photocabin.py (the cottage).
"""
import json, math, os, random, tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import render_pieces as rp
import gameroom as gr
import gameroom_pixels as px
import spaceship as sp

HERE = Path(__file__).resolve().parent
A = Path(tempfile.mkdtemp())                     # the cottage screen loop is made here at the start
W, H, FPS = rp.W, rp.H, rp.FPS
SW, SH = sp.SW, sp.SH
NS, LOOP = 18, 12.0
FADE = 1.5


COTTAGE = 'calm-blue'                               # the blue plaid wall Soaad liked in the mock-up
POWER = [(('POWER-UP:', 'A FIXED STUDY SLOT'), 'same time, same place'),
         (('POWER-UP:', 'THE MISTAKE BOOK'), 'write wrong answers + why'),
         (('POWER-UP:', 'NO ZERO DAYS'), 'even 15 minutes counts')]


def setup(look='cottagegame'):
    sp._frame = Image.open(HERE / 'assets/frames/console-oat.png').convert('RGBA')
    sp.A = A
    if (A / 'cottage.mp4').exists():
        return
    import photocabin as pc                             # the snowy cottage with the fireplace, cut to the console screen
    pc.DECOR['kind'] = 'hearth'
    t = Path(tempfile.mkdtemp()); pc.build(COTTAGE, True, t)
    full = t / 'full.mp4'; pc.base_loop(t, 'focus', str(full))
    rp.run(['ffmpeg', '-v', 'error', '-y', '-i', str(full), '-vf', 'crop=1180:808:250:120,scale=1036:710:flags=lanczos,format=yuv420p',
            '-r', str(FPS), '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-g', '48', str(A / 'cottage.mp4')])
    d = float(rp.run_out(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(A / 'cottage.mp4')]) if hasattr(rp, 'run_out') else
              __import__('subprocess').run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(A / 'cottage.mp4')], capture_output=True, text=True).stdout)
    globals()['CLOOP'] = d


CLOOP = 192.0


def screen_stretch(t, name, k, of):
    """pixel stretches on the LCD (plain pixel Sabri, no helmet)"""
    alt = name + '_b' if name in ('reach', 'side') else name
    p = np.kron(np.array(px.pose(name if int(t * 1.5) % 2 == 0 else alt)), np.ones((9, 9), np.uint8))
    arr = sp.LCDBG.copy()
    sp.lcd_text(arr, 'STRETCH TIME!', 5, SW / 2, 70)
    ox, oy = (SW - p.shape[1]) // 2, 110
    for val, col in [(px.L, sp.MID), (px.M, sp.MID), (px.D, sp.INK)]:
        m = p == val
        if val == px.D:
            sp.draw_mask(arr, m, ox + 5, oy + 5, sp.SHADOW)
        sp.draw_mask(arr, m, ox, oy, col)
    title, sub = sp.POSE[name]
    sp.lcd_text(arr, title, 5, SW / 2, 585); sp.lcd_text(arr, sub, 4, SW / 2, 640, col=sp.MID); sp.lcd_text(arr, f'{k}/{of}', 3, SW - 70, SH - 36, col=sp.MID)
    return Image.fromarray(arr)


FW = [(.18, .22, 110, 0, 0.0), (.82, .2, 120, 1, .5), (.5, .14, 90, 2, 1.0), (.3, .4, 80, 3, 1.6), (.7, .38, 85, 2, 2.1), (.62, .16, 70, 0, 2.7)]
FWCOL = [(255, 214, 90, 255), (120, 230, 255, 255), (255, 130, 160, 255), (170, 255, 150, 255)]


def fireworks_layer(t):
    """pixel fireworks bursting over the cottage, again and again"""
    lay = Image.new('RGBA', (SW, SH), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for fx, fy, r, c, st in FW:
        u = ((t - st) % 3.0) / 1.3
        if t < st or u > 1: continue
        cx, cy = fx * SW, fy * SH
        for a_ in range(0, 360, 18):
            for k in (.45, .72, 1.0):
                rr = r * k * (1 - (1 - u) ** 2); x = cx + math.cos(math.radians(a_)) * rr; y = cy + math.sin(math.radians(a_)) * rr + u * u * 20
                sz = 8 if k < .9 else 6; al = int(255 * (1 - u) ** .6)
                d.rectangle((x - sz / 2, y - sz / 2, x + sz / 2, y + sz / 2), fill=FWCOL[c][:3] + (al,))
    return lay


BUTTERFLY = ["..OO.....OO..", ".OYYO...OYYO.", "OYYYYO.OYYYYO", "OYYYYODOYYYYO", ".OYYO.D.OYYO.", "..OO..D..OO..", "......D......"]
BCOL = {'O': (214, 120, 40, 255), 'Y': (246, 178, 74, 255), 'D': (60, 42, 30, 255)}


def butterfly_layer(t, seed):
    """a little pixel butterfly fluttering across the room over 12 s"""
    lay = Image.new('RGBA', (SW, SH), (0, 0, 0, 0))
    u = t / LOOP
    if u <= 0 or u >= 1:
        return lay
    r = random.Random(seed); y0 = r.uniform(.25, .45) * SH
    x = SW * (1.08 - 1.16 * u); y = y0 + 60 * math.sin(u * 9 + seed) + 25 * math.sin(u * 23)
    flap = int(t * 9) % 2
    rows = BUTTERFLY if flap == 0 else [row.replace('O', '.').replace('Y', '.') if i in (0, 5) else row for i, row in enumerate(BUTTERFLY)]
    arr = np.array(lay); s = 5
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != '.':
                xx, yy = int(x + i * s), int(y + j * s)
                if 0 <= xx < SW - s and 0 <= yy < SH - s:
                    arr[yy:yy + s, xx:xx + s] = BCOL[ch]
    return Image.fromarray(arr, 'RGBA')


def plan_focus(r, rounds, F, rng):
    """the cottage loop, repeated for the whole round (no butterflies here)"""
    return ['cottage.mp4'] * (int(math.ceil(F / CLOOP)) + 2), []


def plan_focus_greenhouse(r, rounds, F, rng):
    TF = rounds * F; e0 = (r - 1) * F
    n = int(math.ceil(F / LOOP)) + 1
    def stage_at(e):
        return min(NS - 1, (e / TF) * (NS - 1) * 1.0001)
    files = []
    for j in range(n):
        k0, k1 = int(stage_at(e0 + j * LOOP)), int(stage_at(e0 + (j + 1) * LOOP))
        files.append(f'grow_{k0:02d}.mp4' if k1 > k0 and k0 < NS - 1 else f'stage_{k0:02d}.mp4')
    flies = []; j = rng.randrange(20, 45)
    while j < (F - 60) / LOOP:
        if files[j].startswith('stage'):
            flies.append(j)
        j += rng.randrange(40, 60)                      # about every 8 to 12 minutes
    return files, flies


def render(a, out):
    setup(a.look)
    rounds = a.rounds or 3
    last_break = not getattr(a, 'no_last_break', False)
    rng = random.Random(f'gh-{a.focus}-{a.brk}-{rounds}-{os.environ.get("GITHUB_RUN_ID", "")}')
    F, B = a.focus * 60, a.brk * 60
    total_min = rounds * (a.focus + a.brk) - (0 if last_break else a.brk)
    hours = {60: '1 HOUR', 90: '1.5 HOURS', 120: '2 HOURS', 150: '2.5 HOURS', 180: '3 HOURS', 240: '4 HOURS'}.get(total_min, f'{total_min} MINUTES')
    affirm = sp.AFFIRM[:]; rng.shuffle(affirm); tips = sp.TIPS[:]; rng.shuffle(tips)
    tmp = Path(tempfile.mkdtemp())
    if a.stills:
        lst = sp.loop_list(tmp / 's.txt', ['cottage.mp4'])
        sp.compose(next(sp.decode(lst, 3, 1 / FPS)), sp.console_over('FOCUS', '31:20', f'LEVEL 2/{rounds}')).save(out / 'focus.jpg', quality=88)
        print('done:', out); return
    os.environ['PROGRESS_TOTAL'] = str(rounds * F)
    seq, dur, events, segs = [], {}, [], []
    T = [0.0]; n = [0]

    def add(secs, phase):
        name = f'g{n[0]:03d}'; n[0] += 1
        seq.append(name); dur[name] = secs; segs.append((T[0], T[0] + secs, phase)); T[0] += secs
        return str(out / f'{name}.mp4')

    def lcd_piece(path, secs, make, label, timefn, stage, t0, lines_for_blips=()):
        w = sp.Writer(path)
        for i in range(int(round(secs * FPS))):
            t = i / FPS; key, mk = make(t)
            left = timefn(t)
            w.put((key, int(math.ceil(left))), lambda mk=mk, left=left: sp.compose(sp.softer_lcd(mk()), sp.over(label, left, stage)))
        w.close()

    # --- opening: the LCD types the mission
    intro = 9.0; l0 = ('NEW GAME 2027', f'{hours} OF FOCUS'); sub0 = 'the last study session of 2026'
    t0 = T[0]
    for k in range(sum(map(len, l0))):
        events.append((t0 + 1.2 + k / 16, 'sblip'))

    def mk_intro(t):
        n_ = sp.typed_count(t, l0, 1.2)
        return ('i', n_, int(t * 2.5) % 2, t > .3, t > 1.2 + len(''.join(l0)) / 16 + .5), (lambda t=t: sp.screen_typed(t, 'STUDY WITH SABRI', l0, sub0, start=1.2))
    lcd_piece(add(intro, 'break'), intro, mk_intro, 'READY', lambda t: F, f'LEVEL 1/{rounds}', t0)
    prev_lcd = sp.softer_lcd(sp.screen_typed(intro, 'STUDY WITH SABRI', l0, sub0, start=1.2))

    for r in range(1, rounds + 1):
        rp.progress(f'Round {r} of {rounds}', 3 + 90 * (r - 1) / rounds)
        stage = f'LEVEL {r}/{rounds}'
        files, flies = plan_focus(r, rounds, F, rng)
        lst = sp.loop_list(tmp / f'focus_{r}.txt', files)
        events.append((T[0], 'start'))
        # fade in from the LCD
        src = prev_lcd
        sp.frames_piece(add(2.0, 'focus'), lst, 0, 2.0, lambda t, s, src=src: Image.blend(src, s, min(1, t / FADE)),
                        lambda t: sp.over('FOCUS', F - t, stage))
        cur = 2.0
        for j in flies:
            at = j * LOOP
            if at > cur:
                sp.long_piece(add(at - cur, 'focus'), lst, cur, at - cur, lambda s, cur=cur: sp.console_over('FOCUS', gr.mmss(F - cur - s), stage))
            events.append((T[0] + 3, 'chirp'))
            sp.frames_piece(add(LOOP, 'focus'), lst, at, LOOP, lambda t, s, j=j: sp.soft_layer(s, butterfly_layer(t, j)),
                            lambda t, at=at: sp.over('FOCUS', F - at - t, stage))
            cur = at + LOOP
        tail_at = F - FADE
        sp.long_piece(add(tail_at - cur, 'focus'), lst, cur, tail_at - cur, lambda s, cur=cur: sp.console_over('FOCUS', gr.mmss(F - cur - s), stage))
        # fade out to the LCD (the break's first screen), or to the end
        has_break = r < rounds or last_break
        aff, tip = POWER[(r - 1) % len(POWER)]
        title = f'LEVEL {r} CLEAR!'
        dst = sp.softer_lcd(sp.screen_typed(0, title, aff, tip)) if has_break else None
        sp.frames_piece(add(FADE, 'focus'), lst, tail_at, FADE,
                        (lambda t, s, dst=dst: Image.blend(s, dst, min(1, t / FADE))) if dst else (lambda t, s: s),
                        lambda t: sp.over('FOCUS', FADE - t, stage))
        rp.PROG['done'] = r * F
        if not has_break:
            break
        # --- the break on the grey LCD
        nxt = r + 1 if r < rounds else None
        events.append((T[0], 'end'))
        poses = sp.STRETCH_SETS[(r - 1) % len(sp.STRETCH_SETS)]
        tail = ('GET READY', f'LEVEL {nxt}') if nxt else ('ALL LEVELS', 'CLEAR!')
        sub = sp.NEXT_SUB.get(nxt, 'keep going') if nxt else 'see you in 2027'
        typed_len = min(30.0, B / 4); ready = min(30.0, B / 4); st_len = B - typed_len - ready; per = st_len / len(poses)
        t0 = T[0]
        for k in range(sum(map(len, aff))):
            events.append((t0 + 1 + k / 16, 'sblip'))
        for k in range(len(poses)):
            events.append((t0 + typed_len + k * per, 'tick'))
        for k in range(sum(map(len, tail))):
            events.append((t0 + typed_len + st_len + 1 + k / 16, 'sblip'))

        def mk_break(t, aff=aff, tip=tip, title=title, poses=poses, tail=tail, sub=sub, typed_len=typed_len, st_len=st_len, per=per):
            if t < typed_len:
                n_ = sp.typed_count(t, aff)
                return ('a', n_, int(t * 2.5) % 2, t > .3, t > 1 + len(''.join(aff)) / 16 + .5), (lambda t=t: sp.screen_typed(t, title, aff, tip))
            if t < typed_len + st_len:
                ts = t - typed_len; k = min(len(poses) - 1, int(ts // per))
                return ('s', k, int(ts * 1.5) % 2), (lambda ts=ts, k=k: screen_stretch(ts, poses[k], k + 1, len(poses)))
            tr = t - typed_len - st_len; n_ = sp.typed_count(tr, tail)
            return ('r', n_, int(tr * 2.5) % 2, tr > 1 + len(''.join(tail)) / 16 + .5), (lambda tr=tr: sp.screen_typed(tr, None, tail, sub))
        lcd_piece(add(B, 'break'), B, mk_break, 'BREAK', lambda t: B - t, stage, t0)
        prev_lcd = sp.softer_lcd(sp.screen_typed(ready, None, tail, sub))

    # --- the end: fireworks over the cottage, 2027 UNLOCKED
    end = 18.0; lst = sp.loop_list(tmp / 'end.txt', ['cottage.mp4'])
    lines = [('2027 UNLOCKED!', (255, 214, 90)), ('GOODBYE 2026. HELLO 2027.', (240, 236, 224)), (f'* {hours} OF FOCUS. BE PROUD *', (111, 211, 230))]
    events.append((T[0] + 2.5, 'done'))
    for k in range(sum(len(x) for x, _ in lines)):
        events.append((T[0] + 2.0 + k / 16, 'sblip'))
    src = prev_lcd if last_break else None

    def d_end(t, s, src=src):
        if src is not None and t < FADE:
            s = Image.blend(src, s, t / FADE)
        s = sp.soft_layer(s, fireworks_layer(t))
        if t > 2.0:
            s = sp.soft_layer(s, sp.story_box(lines, t - 2.0))
        f = min(1, (end - t) / 2.0)
        return s if f >= 1 else Image.eval(s, lambda v, f=f: int(v * f))
    sp.frames_piece(add(end, 'break'), lst, 0, end, d_end, lambda t: sp.over('DONE', 0, f'LEVEL {rounds}/{rounds}'))

    mix = {'focus': [{'s': 'fireplace', 'lvl': 'soft', 'move': 'steady'}, {'s': 'brown', 'lvl': 'low', 'move': 'steady'}],
           'break': [{'s': 'fireplace', 'lvl': 'soft', 'move': 'steady'}]}
    (out / 'pieces.json').write_text(json.dumps({
        'look': a.look, 'fullday': True, 'intro_mode': 'card', 'sequence': seq, 'durations': dur,
        'segments': segs, 'events': [(round(x, 3), k) for x, k in sorted(events)], 'mix': mix}, indent=1))
    print('done:', out, f'({T[0] / 3600:.2f} h)')
