"""The greenhouse: Sabri studies in a lush pixel greenhouse on a rainy day, on the pine green console.
Planned with Soaad on 25 Dec.

    python studio/render_pieces.py --look greenhouse --focus 50 --break 10 --rounds 3 --out pieces/

- Sabri (3D, headphones, the raised and slightly turned camera) writes at his desk. Behind him: glass walls
  with rain running down, hanging baskets, a bench with jars, flowers, pampas grass, ferns and pots.
- The plants grow over the whole video: empty pots sprout, flowers open, pampas grass rises. The room is made
  of 12-second loops at 18 growth stages, with 12-second "growing" loops between them, so it never jumps.
  By the last round the greenhouse is in full bloom.
- Now and then a butterfly flutters across the room (about every 10 minutes).
- Breaks: the grey LCD screen (ROUND n CLEAR!, a typed affirmation and an eye-rest tip, pixel stretches,
  GET READY). Soft fades between the greenhouse and the LCD.
- Sound: soft rain and low brown noise, quiet bells.
- The console picture was made with AI help (Gemini), recoloured to pine green by Claude. Look greenhouse-oat uses the oat recolour
  (the D-pad keeps a clean grey). greenhouse-oat-cycle: the plants grow from empty pots to full bloom in each round.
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
A = HERE / 'assets/greenhouse'
W, H, FPS = rp.W, rp.H, rp.FPS
SW, SH = sp.SW, sp.SH
NS, LOOP = 18, 12.0
FADE = 1.5


CYCLE = [False]                                      # greenhouse-oat-cycle: the garden grows from empty to full bloom in every round


def setup(look='greenhouse'):
    parts = look.split('-'); CYCLE[0] = 'cycle' in parts
    colour = parts[1] if len(parts) > 1 and parts[1] != 'cycle' else 'pine'     # greenhouse-oat: the oat console (Soaad, 29 Dec)
    sp._frame = Image.open(HERE / f'assets/frames/console-{colour}.png').convert('RGBA')
    sp.A = A                                            # the loop lists point at the greenhouse loops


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
    """the 12 s loops for one round (growth across the whole video), and the butterfly slots"""
    TF = rounds * F; e0 = (r - 1) * F
    if CYCLE[0]:                                        # every round grows a whole garden (Soaad, 29 Dec)
        TF, e0 = F, 0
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
        lst = sp.loop_list(tmp / 's.txt', ['stage_09.mp4'])
        sp.compose(next(sp.decode(lst, 3, 1 / FPS)), sp.console_over('FOCUS', '31:20', f'STAGE 2/{rounds}')).save(out / 'focus.jpg', quality=88)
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
    intro = 9.0; l0 = ('MISSION:', f'{hours} OF FOCUS'); sub0 = "let's grow a garden"
    t0 = T[0]
    for k in range(sum(map(len, l0))):
        events.append((t0 + 1.2 + k / 16, 'sblip'))

    def mk_intro(t):
        n_ = sp.typed_count(t, l0, 1.2)
        return ('i', n_, int(t * 2.5) % 2, t > .3, t > 1.2 + len(''.join(l0)) / 16 + .5), (lambda t=t: sp.screen_typed(t, 'STUDY WITH SABRI', l0, sub0, start=1.2))
    lcd_piece(add(intro, 'break'), intro, mk_intro, 'READY', lambda t: F, f'STAGE 1/{rounds}', t0)
    prev_lcd = sp.softer_lcd(sp.screen_typed(intro, 'STUDY WITH SABRI', l0, sub0, start=1.2))

    for r in range(1, rounds + 1):
        rp.progress(f'Round {r} of {rounds}', 3 + 90 * (r - 1) / rounds)
        stage = f'STAGE {r}/{rounds}'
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
        aff = affirm[(r - 1) % len(affirm)]; tip = tips[(r - 1) % len(tips)]
        title = f'ROUND {r} CLEAR!'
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
        tail = ('GET READY', f'ROUND {nxt}') if nxt else ('ALL ROUNDS', 'DONE!')
        sub = sp.NEXT_SUB.get(nxt, 'keep going') if nxt else 'look how much has grown'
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

    # --- the end: the greenhouse in full bloom
    end = 14.0; lst = sp.loop_list(tmp / 'end.txt', [f'stage_{NS - 1:02d}.mp4', f'stage_{NS - 1:02d}.mp4'])
    lines = [('MISSION COMPLETE!', (240, 236, 224)), ('THE GREENHOUSE IS IN FULL BLOOM.', (240, 236, 224)), (f'* {hours} OF FOCUS. BE PROUD *', (111, 211, 230))]
    events.append((T[0] + 2.5, 'done'))
    for k in range(sum(len(x) for x, _ in lines)):
        events.append((T[0] + 2.0 + k / 16, 'sblip'))
    src = prev_lcd if last_break else None

    def d_end(t, s, src=src):
        if src is not None and t < FADE:
            s = Image.blend(src, s, t / FADE)
        if t > 2.0:
            s = sp.soft_layer(s, sp.story_box(lines, t - 2.0))
        f = min(1, (end - t) / 2.0)
        return s if f >= 1 else Image.eval(s, lambda v, f=f: int(v * f))
    sp.frames_piece(add(end, 'break'), lst, 0, end, d_end, lambda t: sp.over('DONE', 0, f'STAGE {rounds}/{rounds}'))

    mix = {'focus': [{'s': 'rain', 'lvl': 'medium', 'move': 'steady'}, {'s': 'brown', 'lvl': 'low', 'move': 'steady'}],
           'break': [{'s': 'rain', 'lvl': 'soft', 'move': 'steady'}]}
    (out / 'pieces.json').write_text(json.dumps({
        'look': a.look, 'fullday': True, 'intro_mode': 'card', 'sequence': seq, 'durations': dur,
        'segments': segs, 'events': [(round(x, 3), k) for x, k in sorted(events)], 'mix': mix}, indent=1))
    print('done:', out, f'({T[0] / 3600:.2f} h)')
