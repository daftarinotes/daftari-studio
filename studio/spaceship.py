"""The space room: Sabri studies in a pixel spaceship, shown on the screen of a navy handheld console.
Planned with Soaad on 25 Dec.

    python studio/render_pieces.py --look space-ship --focus 50 --break 10 --rounds 3 --out pieces/
    (--look space-ship-green: the deep pine green console with a raised, slightly turned camera)

- Focus: Sabri (3D, bubble helmet, plain wooden chair) writes at his desk; a porthole shows pixel space
  with twinkling stars. The room is made of 12-second loops (assets/spaceship/focus_*.mp4), all starting
  and ending the same, so they join without a seam. Most loops are plain. A few times per focus round
  something small happens: the cup floats and Sabri catches it, the desk and chair drift up a little,
  a ship passes the window and he turns to watch. Each about once every 10 minutes, at least 2 minutes
  apart, and all three near the start of the video. Shooting stars (silent) in between.
- Moving between focus and break: a pixel ship flies up from the bottom, its smoke fills the screen,
  a big red pixel word (FOCUS / BREAK) shows, the smoke clears.
- Breaks take turns: (1) Sabri floats out of his chair and stretches in zero gravity, a story box types
  an affirmation and an eye-rest tip; (2) the grey LCD screen: STAGE n CLEAR!, a typed affirmation,
  pixel Sabri in his helmet shows four stretches, then GET READY. Affirmations never repeat in a video.
- Sound (join.py + spacesound.py): the "space ambiance" bed (steady engine hum, far vents) and rare,
  soft little sounds.
- The console frame picture was made with AI help (Gemini) and cleaned up by Claude.
"""
import json, math, os, random, subprocess, tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import render_pieces as rp
import gameroom as gr
import gameroom_pixels as px
from spacefont import F as FONT

HERE = Path(__file__).resolve().parent
A = HERE / 'assets/spaceship'
W, H, FPS = rp.W, rp.H, rp.FPS
SX0, SY0 = 442, 176                     # the screen hole in the console
SW, SH = 1476 - 442 + 1, 884 - 176 + 1
LCD = (1628, 240, 1834, 652)
LOOP = 12.0                             # seconds per room loop
TIN, TOUT = 2.0, 1.5                    # the transition: 1.5 s at the end of one part, 2 s at the start of the next

AFFIRM = [
    ("YOU SHOWED UP TODAY.", "THAT'S THE HARDEST PART."), ("SLOW PROGRESS", "IS STILL PROGRESS."),
    ("YOUR BRAIN IS SAVING.", "LET IT REST."), ("YOU KNOW MORE", "THAN YOU THINK."),
    ("ONE PAGE AT A TIME", "STILL GETS YOU THERE."), ("REST IS PART", "OF THE WORK."),
    ("FUTURE YOU", "SAYS THANK YOU."), ("SMALL STEPS,", "EVERY DAY."),
    ("YOU DON'T HAVE TO BE", "PERFECT. JUST HERE."), ("DONE IS BETTER", "THAN PERFECT."),
    ("BREATHE.", "YOU'RE DOING FINE."), ("EVERY MINUTE COUNTS,", "EVEN THE SLOW ONES."),
    ("MISTAKES MEAN", "YOU'RE LEARNING."), ("KEEP YOUR PACE,", "NOT THEIR PACE."),
    ("YOU'VE COME", "FURTHER THAN YESTERDAY."), ("HARD THINGS GET EASIER", "WHEN YOU KEEP GOING."),
]
TIPS = ['rest your eyes', 'look far away for 20 seconds', 'close your eyes, take 3 breaths',
        'blink slowly a few times', 'roll your shoulders', 'stand up for a minute']
STRETCH_SETS = [['reach', 'side', 'neck', 'shoulders'], ['twist', 'fold', 'breathe', 'reach'],
                ['shoulders', 'neck', 'child', 'breathe'], ['reach', 'side', 'twist', 'breathe']]
POSE = {k: (t, s) for k, t, s in px.POSES}
NEXT_SUB = {2: 'you already did the hard part', 3: "last one. you've got this", 4: 'keep the rhythm', 5: 'almost there'}

_frame = None


def frame():
    global _frame
    if _frame is None:
        _frame = Image.open(A / 'frame.png').convert('RGBA')
    return _frame


def console_over(label, time, stage):
    fr = frame().copy()
    fr.alpha_composite(gr.lcd(label, time, stage), LCD[:2])
    return fr


_over = {}


def over(label, secs, stage):
    key = (label, int(math.ceil(max(0, secs))), stage)
    if key not in _over:
        _over.clear(); _over[key] = console_over(label, gr.mmss(secs), stage)
    return _over[key]


def compose(scr, ov, fade=1.0):
    base = Image.new('RGB', (W, H), (0, 0, 0))
    if fade > 0:
        base.paste(scr if fade >= 1 else Image.eval(scr, lambda v: int(v * fade)), (SX0, SY0))
    b = base.convert('RGBA'); b.alpha_composite(ov); return b.convert('RGB')


# ---------- the soft LCD look (the room loops already have it) ----------
_gy, _gx = np.mgrid[0:SH, 0:SW]
_vig = 1 - .16 * (((_gx / SW - .5) ** 2 + (_gy / SH - .5) ** 2) * 2.4)
_glare = np.clip(1 - ((_gx / SW) * .9 + (_gy / SH) * .6), 0, 1) ** 3 * .08
_edge = np.minimum.reduce([_gx, _gy, SW - 1 - _gx, SH - 1 - _gy]).astype(np.float32)
_g = np.ones((SH, SW), np.float32); _g[(_gy % 3) == 2] *= .975; _g[(_gx % 3) == 2] *= .98
MUL = (_g * _vig * (1 - .25 * np.exp(-_edge / 14)))[..., None].astype(np.float32)
ADD = _glare[..., None].astype(np.float32)


def softer_lcd(img):
    a = np.asarray(img.filter(ImageFilter.GaussianBlur(.7))).astype(np.float32) / 255
    L = a.mean(2, keepdims=True); a = L + (a - L) * .9; a = .035 + a * .94
    return Image.fromarray((np.clip(a * MUL + ADD, 0, 1) * 255).astype(np.uint8))


def soft_layer(scr, layer):
    """Put a sharp RGBA layer (smoke, a story box) onto a screen that already has the soft LCD look."""
    a = layer.getchannel('A').filter(ImageFilter.GaussianBlur(.7))
    rgb = softer_lcd(layer.convert('RGB'))
    return Image.composite(rgb, scr, a)


# ---------- pixel text ----------
def bitmap(t):
    rows = [[] for _ in range(7)]
    for ch in t.upper():
        g = FONT.get(ch, FONT[' '])
        for r in range(7):
            rows[r] += [c == '1' for c in g[r].ljust(5, '0')[:5]] + [False]
    return np.array(rows, bool)[:, :-1]


def draw_mask(arr, m, x, y, col):
    h, w = m.shape; x = int(x); y = int(y)
    sub = arr[y:y + h, x:x + w]; sub[m[:sub.shape[0], :sub.shape[1]]] = col


# ---------- the grey LCD screens (opening, the pixel break, the end) ----------
LBG = np.array([185, 191, 174], np.float32); INK = (30, 33, 28); MID = (88, 94, 82); SHADOW = (160, 166, 150)
_lb = LBG[None, None, :] * (1 + .05 * (1 - (_gx / SW * .6 + _gy / SH * .4)))[..., None]
_lg = np.ones((SH, SW), np.float32); _lg[(_gy % 4) == 3] *= .985; _lg[(_gx % 4) == 3] *= .985
LCDBG = np.clip(_lb * _lg[..., None], 0, 255).astype(np.uint8)


def lcd_text(arr, t, s, cx, cy, col=INK, anchor='m'):
    m = np.kron(bitmap(t), np.ones((s, s), bool)); h, w = m.shape
    x = cx - w / 2 if anchor == 'm' else cx; y = cy - h / 2
    draw_mask(arr, m, x + max(2, s // 2), y + max(2, s // 2), SHADOW)
    draw_mask(arr, m, x, y, col); return x + w


def screen_off():
    return Image.new('RGB', (SW, SH), (8, 10, 8))


def screen_typed(t, title, lines, sub, start=1.0, cps=16):
    arr = LCDBG.copy()
    if title and t > .3:
        lcd_text(arr, title, 5, SW / 2, 150)
    n = int(max(0, t - start) * cps); shown = 0; y = 300 if title else 270; cur = None; end = SW / 2
    for ln in lines:
        k = max(0, min(len(ln), n - shown)); x0 = SW / 2 - (len(ln) * 36 - 6) / 2
        end = lcd_text(arr, ln[:k], 6, x0, y, anchor='l') if k else x0
        if k < len(ln) and cur is None:
            cur = (end + 8, y)
        shown += len(ln); y += 80
    if cur is None:
        cur = (end + 8, y - 80)
    if int(t * 2.5) % 2 == 0:
        arr[int(cur[1] - 21):int(cur[1] + 21), int(cur[0]):int(cur[0] + 30)] = INK
    if sub and n > shown + 8:
        lcd_text(arr, sub, 4, SW / 2, y + 60, col=MID)
    return Image.fromarray(arr)


def typed_count(t, lines, start=1.0, cps=16):
    return min(int(max(0, t - start) * cps), sum(map(len, lines)))


_orig_sabri = px.sabri


def _sabri_helmet(d, cx, cy, **kw):      # pixel Sabri in his bubble helmet
    hx, hy = _orig_sabri(d, cx, cy, **kw)
    d.ellipse((hx - 12, hy - 14, hx + 12, hy + 10), outline=px.D); d.line([(hx - 11, hy + 9), (hx + 11, hy + 9)], fill=px.D)
    return hx, hy


def screen_stretch(t, name, k, of):
    px.sabri = _sabri_helmet
    try:
        alt = name + '_b' if name in ('reach', 'side') else name
        p = np.kron(np.array(px.pose(name if int(t * 1.5) % 2 == 0 else alt)), np.ones((9, 9), np.uint8))
    finally:
        px.sabri = _orig_sabri
    arr = LCDBG.copy()
    lcd_text(arr, 'STRETCH TIME!', 5, SW / 2, 70)
    ox, oy = (SW - p.shape[1]) // 2, 110
    for val, col in [(px.L, MID), (px.M, MID), (px.D, INK)]:
        m = p == val
        if val == px.D:
            draw_mask(arr, m, ox + 5, oy + 5, SHADOW)
        draw_mask(arr, m, ox, oy, col)
    title, sub = POSE[name]
    lcd_text(arr, title, 5, SW / 2, 585); lcd_text(arr, sub, 4, SW / 2, 640, col=MID); lcd_text(arr, f'{k}/{of}', 3, SW - 70, SH - 36, col=MID)
    return Image.fromarray(arr)


# ---------- the transition: a pixel ship, its smoke, a big word ----------
PX = 6; LW, LH = SW // PX + 1, SH // PX + 1
SHIP = ["......W......", ".....WWW.....", ".....WCW.....", "....WWCWW....", "....WWWWW....", "...SWWRWWS...", "..GSWWWWWSG..",
        ".GGSWWWWWSGG.", "GGGSWWWWWSGGG", "GG.SWW.WWS.GG", "G..SW...WS..G", "...OO...OO...", "...YY...YY...", "....Y...Y...."]
SPAL = {'W': (233, 238, 252), 'S': (170, 180, 212), 'C': (62, 198, 224), 'R': (196, 64, 72), 'G': (143, 155, 196), 'O': (255, 122, 47), 'Y': (255, 214, 107)}
_puffs = {}
_lyy, _lxx = np.mgrid[0:LH, 0:LW]


def _make_puffs(seed):
    r = random.Random(seed); P = []
    for i in range(70):
        u = i / 70; P.append((u * 1.4, LW * (.42 + .16 * math.sin(u * 5)) + r.uniform(-4, 4), LH * (1.1 - u * 1.25) + r.uniform(-3, 3), r.uniform(10, 20), r.uniform(0, .5)))
    for i in range(60):
        P.append((1.0 + r.uniform(0, .45), r.uniform(-5, LW + 5), r.uniform(-5, LH + 5), r.uniform(14, 24), r.uniform(0, .6)))
    return P


def transition_layer(tt, word, seed):
    """tt: seconds since the transition started (0 .. 3.5). The screen is fully covered at about 1.5 s."""
    if seed not in _puffs:
        _puffs[seed] = _make_puffs(seed)
    lay = np.zeros((LH, LW, 4), np.uint8)

    def disc(cx, cy, rad, col):
        lay[(_lxx - cx) ** 2 + (_lyy - cy) ** 2 <= rad * rad] = col
    clear = max(0, (tt - 1.6) / 1.2)
    for when, x, y, size, dl in _puffs[seed]:
        age = tt - when
        if age < 0:
            continue
        rad = min(size, 3 + age * size * 1.8) * (1 - max(0, min(1, clear * 1.4 - dl)))
        if rad < 1:
            continue
        disc(x, y, rad + 1, (122, 118, 150, 255)); disc(x + .8, y + .8, rad, (196, 192, 214, 255)); disc(x - .7, y - .9, rad * .82, (246, 243, 236, 255))
    if 1.45 < tt < 1.75:
        lay[...] = (246, 243, 236, 255)
    if tt < 1.5:
        u = tt / 1.5; sx = int(LW * (.42 + .16 * math.sin(u * 7))); sy = int(LH * (1.15 - u * 1.45))
        for j, row in enumerate(SHIP):
            for i, c in enumerate(row):
                if c == '.':
                    continue
                if c in 'OY' and int(tt * 24) % 2:
                    c = 'O' if c == 'Y' else 'Y'
                for a_ in range(2):
                    for b_ in range(2):
                        X, Y = sx - 13 + i * 2 + a_, sy - 14 + j * 2 + b_
                        if 0 <= X < LW and 0 <= Y < LH:
                            lay[Y, X] = SPAL[c] + (255,)
    arr = np.array(Image.fromarray(lay, 'RGBA').resize((LW * PX, LH * PX), Image.NEAREST).crop((0, 0, SW, SH)))
    if word and 1.35 < tt < 3.4:
        a = min(1, (tt - 1.35) / .15) * (1 if tt < 2.9 else max(0, 1 - (tt - 2.9) / .5))
        big = np.kron(np.kron(bitmap(word), np.ones((3, 3), bool)), np.ones((PX, PX), bool)); h, w = big.shape
        ox, oy = (SW - w) // 2, (SH - h) // 2 - 20
        sh = np.zeros_like(big); sh[PX:, PX:] = big[:-PX, :-PX]
        for m, col in [(sh, (122, 40, 36)), (big, (180, 70, 58))]:
            reg = arr[oy:oy + h, ox:ox + w]; reg[m] = (*col, int(255 * a))
        if tt < 2.4:
            for q in range(8):
                ang = q / 8 * 2 * math.pi; d = (tt - 1.35) * 360 + 60
                x = int(SW / 2 + math.cos(ang) * d * 1.6); y = int(SH / 2 - 20 + math.sin(ang) * d * .8)
                for dx, dy in [(0, 0), (PX, 0), (-PX, 0), (0, PX), (0, -PX)]:
                    if 0 <= x + dx < SW - PX and 0 <= y + dy < SH - PX:
                        arr[y + dy:y + dy + PX, x + dx:x + dx + PX] = (255, 214, 107, 255)
    return Image.fromarray(arr, 'RGBA')


# ---------- the story box (3D break) ----------
def story_box(lines, tsec, cps=16):
    """RGBA screen-size layer: a dark box with pixel words that type themselves out."""
    lay = Image.new('RGBA', (SW, SH), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x0, y0, x1, y1 = 46, SH - 214, SW - 46, SH - 40
    d.rectangle([x0, y0, x1, y1], fill=(16, 26, 48, 200)); d.rectangle([x0, y0, x1, y1], outline=(111, 211, 230, 255), width=4)
    for cx, cy in [(x0, y0), (x1, y0), (x0, y1), (x1, y1)]:
        d.rectangle([cx - 8, cy - 8, cx + 8, cy + 8], fill=(111, 211, 230, 255))
    arr = np.array(lay); n = int(tsec * cps)
    for li, (txt, col) in enumerate(lines):
        show = txt[:max(0, n)]; n -= len(txt)
        if not show:
            break
        m = np.kron(bitmap(show), np.ones((4, 4), bool))
        draw_mask(arr, m, x0 + 30, y0 + 26 + li * 44, (*col, 255))
    return Image.fromarray(arr, 'RGBA')


# ---------- encoding ----------
class Writer(gr.Writer):
    pass


def decode(list_file, ss, secs):
    """Screen frames (PIL, SW x SH) from a list of room loops, starting ss seconds in."""
    n = int(round(secs * FPS))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{ss:.4f}', '-f', 'concat', '-safe', '0', '-i', str(list_file),
                          '-vf', f'setpts=PTS-STARTPTS,format=rgb24,crop={SW}:{SH}:0:0', '-frames:v', str(n), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    size = SW * SH * 3; last = None
    for _ in range(n):
        buf = p.stdout.read(size)
        if len(buf) == size:
            last = Image.frombytes('RGB', (SW, SH), buf)
        yield last
    p.stdout.close(); p.wait()


def loop_list(path, files):
    Path(path).write_text(''.join(f"file '{A / f}'\n" for f in files)); return path


def long_piece(out, list_file, ss, secs, overlay):
    """A long stretch of a room loop list, with the console drawn once per second (fast)."""
    p = subprocess.Popen(
        ['ffmpeg', '-v', 'error', '-y', '-ss', f'{ss:.4f}', '-f', 'concat', '-safe', '0', '-i', str(list_file),
         '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', '1', '-i', '-',
         '-filter_complex', f'[0:v]setpts=PTS-STARTPTS,fps={FPS},format=rgb24,crop={SW}:{SH}:0:0,pad={W}:{H}:{SX0}:{SY0}:black[b];[1:v]fps={FPS}[c];[b][c]overlay=0:0:format=auto:eof_action=pass,format=yuv420p',
         '-t', f'{secs:.4f}', *rp.ENC, out], stdin=subprocess.PIPE)
    for s in range(int(math.ceil(secs))):
        p.stdin.write(overlay(s).tobytes())
        rp.PROG['done'] = rp.PROG.get('done', 0) + 1
        if s % 120 == 0:
            rp.progress('Making the video', 3 + 90 * rp.PROG['done'] / max(1, int(os.environ.get('PROGRESS_TOTAL', 1))))
    p.stdin.close()
    if p.wait():
        raise SystemExit(f'ffmpeg failed for {out}')


def frames_piece(out, list_file, ss, secs, draw, ov_fn):
    """A short stretch made frame by frame: draw(t, screen) -> screen; ov_fn(t) -> the console."""
    w = Writer(out)
    for i, scr in enumerate(decode(list_file, ss, secs)):
        t = i / FPS
        img = compose(draw(t, scr), ov_fn(t))
        w.key = None; w.put(i, lambda img=img: img)
    w.close()


# ---------- planning the rare moments ----------
def plan_focus(secs, rnd, rng):
    """Which 12-second loop plays when. Returns (files, events as (time, kind)).
    Soaad, 25 Dec: each moment about once every 10 minutes (the cup floats, the desk drifts up, a ship
    passes), spread out so they don't bunch up, and in the first round all three show near the start
    so people see them straight away. Shooting stars and a chirp fill in quietly."""
    n = int(math.ceil(secs / LOOP)) + 1
    files = ['focus_plain.mp4'] * n; ev = []
    last = int((secs - 30) / LOOP)                  # nothing in the last half minute, before the smoke
    taken = []

    def put(slot, kind):
        files[slot] = f'focus_{kind}.mp4'; taken.append(slot)
        if kind == 'cup':
            ev.append((slot * LOOP + 2.2, 'bloop'))
        elif kind == 'ship':
            ev.append((slot * LOOP + 3.0, 'ship'))
    start = 0
    if rnd == 1 and last >= 8:                      # the opening: a ship, then the cup, then the desk
        for slot, kind in ((1, 'ship'), (4, 'cup'), (7, 'desk')):
            put(slot, kind)
        start = 10 * 60
    block = int(600 / LOOP); gap = int(120 / LOOP)
    for b0 in range(int(start / LOOP), last, block):
        b1 = min(b0 + block, last)
        kinds = ['cup', 'desk', 'ship']; rng.shuffle(kinds)
        for kind in kinds:
            for _ in range(300):
                sl = rng.randrange(max(b0, 1), max(b0 + 1, b1))
                if all(abs(sl - x) >= gap for x in taken):
                    put(sl, kind); break
    for kind, count in (('star', int(secs / 600) * 2), ('chirp', 1)):
        for _ in range(count):
            for _ in range(200):
                sl = rng.randrange(1, max(2, last))
                if all(abs(sl - x) >= 3 for x in taken):
                    taken.append(sl)
                    if kind == 'star':
                        files[sl] = 'focus_star.mp4'
                    else:
                        ev.append((sl * LOOP + rng.uniform(2, 9), 'chirp'))
                    break
    return files, ev


# ---------- the pieces ----------
LOOKS = {'space-ship': 'spaceship',            # navy console, Sabri from the front
         'space-ship-green': 'spaceship-green'} # deep pine green console, camera raised and turned a little to his face side


def render(a, out):
    global A, _frame
    A = HERE / 'assets' / LOOKS.get(a.look, 'spaceship'); _frame = None
    rounds = a.rounds or 3
    last_break = not getattr(a, 'no_last_break', False)
    rng = random.Random(f'{a.focus}-{a.brk}-{rounds}-{os.environ.get("GITHUB_RUN_ID", "")}')
    total_min = rounds * (a.focus + a.brk) - (0 if last_break else a.brk)
    hours = {60: '1 HOUR', 90: '1.5 HOURS', 120: '2 HOURS', 150: '2.5 HOURS', 180: '3 HOURS', 240: '4 HOURS'}.get(total_min, f'{total_min} MINUTES')
    tmp = Path(tempfile.mkdtemp())
    affirm = AFFIRM[:]; rng.shuffle(affirm); tips = TIPS[:]; rng.shuffle(tips)
    F, B = a.focus * 60, a.brk * 60
    if a.stills:
        return stills(a, out, tmp, hours, rounds)
    os.environ['PROGRESS_TOTAL'] = str(rounds * F)
    seq, dur, events, segs = [], {}, [], []
    T = [0.0]
    tr_n = [0]

    def add(name, secs, phase):
        seq.append(name); dur[name] = secs; segs.append((T[0], T[0] + secs, phase)); T[0] += secs

    def blips(t0, t, lines, last, start=1.0, cps=16):
        n = typed_count(t, lines, start, cps)
        if n > last[0]:
            events.append((t0 + t, 'sblip'))
        last[0] = n

    def seed():
        return tr_n[0] * 31 + 5

    # --- opening: the screen turns on and types the mission
    intro = 9.0; lines = ('MISSION:', f'{hours} OF FOCUS'); last = [0]; w = Writer(str(out / 'intro.mp4')); t0 = T[0]
    events.append((t0 + intro - TOUT, 'whoosh'))
    for i in range(int(intro * FPS)):
        t = i / FPS
        if t < .6:
            scr = screen_off()
        else:
            scr = screen_typed(t, 'STUDY WITH SABRI', lines, 'stage 1', start=1.2)
            if t < .9 and int(t * 20) % 2:
                scr = Image.blend(scr, Image.new('RGB', (SW, SH), (255, 255, 255)), .35)
            scr = softer_lcd(scr)
            blips(t0, t, lines, last, 1.2)
        if t >= intro - TOUT:
            scr = soft_layer(scr, transition_layer(t - (intro - TOUT), 'FOCUS', seed()))
        w.key = None; w.put(i, lambda: compose(scr, over('READY', F, f'STAGE 1/{rounds}')))
    w.close(); add('intro', intro, 'break')

    for r in range(1, rounds + 1):
        rp.progress(f'Stage {r} of {rounds}', 3 + 90 * (r - 1) / rounds)
        stage = f'STAGE {r}/{rounds}'
        # --- focus
        files, fev = plan_focus(F, r, rng)
        lst = loop_list(tmp / f'focus_{r}.txt', files)
        has_after = r < rounds or last_break
        t0 = T[0]; events.append((t0, 'power'))
        events += [(t0 + x, k) for x, k in fev]
        sd = seed()
        frames_piece(str(out / f'focus_{r}_in.mp4'), lst, 0, TIN,
                     lambda t, s, sd=sd: soft_layer(s, transition_layer(TOUT + t, 'FOCUS', sd)),
                     lambda t: over('FOCUS', F - t, stage))
        add(f'focus_{r}_in', TIN, 'focus')
        tr_n[0] += 1
        mid = F - TIN - TOUT
        long_piece(str(out / f'focus_{r}.mp4'), lst, TIN, mid, lambda s: console_over('FOCUS', gr.mmss(F - TIN - s), stage))
        add(f'focus_{r}', mid, 'focus')
        word = 'BREAK' if has_after else None
        sd = seed()
        if has_after:
            events.append((T[0], 'whoosh'))
        frames_piece(str(out / f'focus_{r}_out.mp4'), lst, F - TOUT, TOUT,
                     (lambda t, s, sd=sd: soft_layer(s, transition_layer(t, word, sd))) if has_after else (lambda t, s: s),
                     lambda t: over('FOCUS', TOUT - t, stage))
        add(f'focus_{r}_out', TOUT, 'focus')
        if not has_after:
            break
        # --- break, taking turns between the two styles
        nxt = r + 1 if r < rounds else None
        aff = affirm[(r - 1) % len(affirm)]; tip = tips[(r - 1) % len(tips)]
        events.append((T[0], 'clear'))
        if r % 2 == 1:
            break_3d(out, r, B, stage, aff, tip, nxt, rounds, sd, seed, events, add, T, tmp)
        else:
            break_lcd(out, r, B, stage, aff, tip, nxt, rounds, sd, seed, events, add, T)
        tr_n[0] += 1

    # --- the end
    end = 12.0; w = Writer(str(out / 'end.mp4')); t0 = T[0]; l1 = ('3 HOURS LATER...',) if hours == '3 HOURS' else (f'{hours} LATER...',)
    l2 = ('MISSION COMPLETE!',); la, lb = [0], [0]
    events.append((t0 + 1.9, 'done'))
    for i in range(int(end * FPS)):
        t = i / FPS
        if t < 1.6:
            scr = screen_typed(t, None, l1, None, start=.2, cps=20); blips(t0, t, l1, la, .2, 20)
        else:
            scr = screen_typed(t - 1.6, None, l2, f'{hours.lower()}. be proud of today.', start=.3); blips(t0 + 1.6, t - 1.6, l2, lb, .3)
        f = min(1, (end - t) / 2.0)
        w.key = None; w.put(i, lambda: compose(softer_lcd(scr), over('DONE', 0, f'STAGE {rounds}/{rounds}'), f))
    w.close(); add('end', end, 'break')

    mix = {'focus': [{'s': 'space', 'lvl': 'full', 'move': 'steady'}],
           'break': [{'s': 'space', 'lvl': 'medium', 'move': 'steady'}]}
    (out / 'pieces.json').write_text(json.dumps({
        'look': a.look, 'fullday': True, 'intro_mode': 'card', 'sequence': seq, 'durations': dur,
        'segments': segs, 'events': [(round(x, 3), k) for x, k in sorted(events)], 'mix': mix}, indent=1))
    print('done:', out, f'({T[0] / 3600:.2f} h)')


def _break_tail(nxt, rounds):
    if nxt is None:
        return ('ALL STAGES', 'CLEAR!'), 'mission almost complete'
    return ('GET READY', f'STAGE {nxt}'), NEXT_SUB.get(nxt, 'keep going')


def break_3d(out, r, B, stage, aff, tip, nxt, rounds, sd, seed, events, add, T, tmp):
    """Sabri floats out of his chair and stretches; a story box types an affirmation and a tip."""
    n = int(math.ceil(B / 24)) + 2
    lst = loop_list(tmp / f'break_{r}.txt', ['break_rise.mp4'] + ['break_float.mp4'] * n)
    box1 = [(aff[0], (240, 236, 224)), (aff[1], (240, 236, 224)), (f'* {tip.upper()} *', (111, 211, 230))]
    tail, sub = _break_tail(nxt, rounds)
    box2 = [(tail[0], (240, 236, 224)), (tail[1], (240, 236, 224)), (f'* {sub.upper()} *', (111, 211, 230))]
    a_end = min(62.0, B / 2)              # the first box shows for about a minute
    z_start = max(a_end, B - 32.0)        # the last half minute: what comes next
    t0 = T[0]; ov = lambda base: (lambda t: over('BREAK', B - base - t, stage))
    for k in range(int(sum(map(len, [x for x, _ in box1])))):
        events.append((t0 + 2.6 + k / 16, 'sblip'))
    for k in range(int(sum(map(len, [x for x, _ in box2])))):
        events.append((t0 + z_start + .6 + k / 16, 'sblip'))

    def d_a(t, s):
        if t < TIN:
            s = s.copy()
        if t > 2.6:
            s = soft_layer(s, story_box(box1, t - 2.6))
        if t < TIN:
            s = soft_layer(s, transition_layer(TOUT + t, 'BREAK', sd))
        return s
    frames_piece(str(out / f'break_{r}_a.mp4'), lst, 0, a_end, d_a, ov(0)); add(f'break_{r}_a', a_end, 'break')
    if z_start > a_end:
        long_piece(str(out / f'break_{r}.mp4'), lst, a_end, z_start - a_end, lambda s: console_over('BREAK', gr.mmss(B - a_end - s), stage))
        add(f'break_{r}', z_start - a_end, 'break')
    sd2 = seed() + 31
    if nxt is not None:
        events.append((T[0] + (B - z_start) - TOUT, 'whoosh'))

    def d_z(t, s):
        s = soft_layer(s, story_box(box2, t - .6))
        if nxt is not None and t >= (B - z_start) - TOUT:
            s = soft_layer(s, transition_layer(t - ((B - z_start) - TOUT), 'FOCUS', sd2))
        return s
    frames_piece(str(out / f'break_{r}_z.mp4'), lst, z_start, B - z_start, d_z, ov(z_start)); add(f'break_{r}_z', B - z_start, 'break')


def break_lcd(out, r, B, stage, aff, tip, nxt, rounds, sd, seed, events, add, T):
    """The grey LCD: STAGE n CLEAR!, a typed affirmation, pixel stretches, then GET READY."""
    poses = STRETCH_SETS[(r // 2) % len(STRETCH_SETS)]
    tail, sub = _break_tail(nxt, rounds)
    typed_len = min(30.0, B / 4); ready = min(30.0, B / 4); st_len = B - typed_len - ready; per = st_len / len(poses)
    t0 = T[0]; w = Writer(str(out / f'break_{r}.mp4')); la, lb = [0], [0]; sd2 = seed() + 31
    for k in range(len(poses)):
        events.append((t0 + typed_len + k * per, 'tick'))
    if nxt is not None:
        events.append((t0 + B - TOUT, 'whoosh'))
    for i in range(int(B * FPS)):
        t = i / FPS; left = B - t
        if t < typed_len:
            n = typed_count(t, aff)
            if n > la[0]:
                events.append((t0 + t, 'sblip'))
            la[0] = n
            key = ('a', n, int(t * 2.5) % 2, t > .3, t > 1 + len(''.join(aff)) / 16 + .5)
            make = lambda t=t: screen_typed(t, f'STAGE {r} CLEAR!', aff, tip)
        elif t < typed_len + st_len:
            ts = t - typed_len; k = min(len(poses) - 1, int(ts // per))
            key = ('s', k, int(ts * 1.5) % 2)
            make = lambda ts=ts, k=k: screen_stretch(ts, poses[k], k + 1, len(poses))
        else:
            tr = t - typed_len - st_len; n = typed_count(tr, tail)
            if n > lb[0]:
                events.append((t0 + t, 'sblip'))
            lb[0] = n
            key = ('r', n, int(tr * 2.5) % 2, tr > 1 + len(''.join(tail)) / 16 + .5)
            make = lambda tr=tr: screen_typed(tr, None, tail, sub)
        trans = t < TIN or (nxt is not None and t >= B - TOUT)
        key = ('t', i) if trans else (key, int(math.ceil(left)))      # the LCD clock ticks once a second

        def build(make=make, left=left, t=t, trans=trans):
            scr = softer_lcd(make())
            if t < TIN:
                scr = soft_layer(scr, transition_layer(TOUT + t, 'BREAK', sd))
            elif trans:
                scr = soft_layer(scr, transition_layer(t - (B - TOUT), 'FOCUS', sd2))
            return compose(scr, over('BREAK', left, stage))
        w.put(key, build)
    w.close(); add(f'break_{r}', B, 'break')


def stills(a, out, tmp, hours, rounds):
    def save(im, n): im.save(out / n, quality=88)
    lst = loop_list(tmp / 's.txt', ['focus_cup.mp4'])
    scr = next(decode(lst, 4.0, 1 / FPS))
    save(compose(softer_lcd(screen_typed(6, 'STUDY WITH SABRI', ('MISSION:', f'{hours} OF FOCUS'), 'stage 1')), console_over('READY', gr.mmss(a.focus * 60), f'STAGE 1/{rounds}')), 'intro.jpg')
    save(compose(scr, console_over('FOCUS', gr.mmss(a.focus * 37), f'STAGE 1/{rounds}')), 'focus.jpg')
    lst = loop_list(tmp / 'b.txt', ['break_rise.mp4', 'break_float.mp4'])
    b = next(decode(lst, 9.0, 1 / FPS))
    b = soft_layer(b, story_box([(AFFIRM[4][0], (240, 236, 224)), (AFFIRM[4][1], (240, 236, 224)), ('* REST YOUR EYES *', (111, 211, 230))], 9))
    save(compose(b, console_over('BREAK', gr.mmss(a.brk * 50), f'STAGE 1/{rounds}')), 'break.jpg')
    save(compose(softer_lcd(screen_stretch(.2, 'reach', 1, 4)), console_over('BREAK', gr.mmss(a.brk * 40), f'STAGE 2/{rounds}')), 'stretch.jpg')
    save(compose(softer_lcd(screen_typed(5, None, ('MISSION COMPLETE!',), f'{hours.lower()}. be proud of today.')), console_over('DONE', '00:00', f'STAGE {rounds}/{rounds}')), 'end.jpg')
    print('done:', out)
