"""The full study day: long, simple videos built the way studying works best.

Look name:  day-<plan|line>_<colour.colour...>_<place.place...>
  plan: the timer ring with the hedgehog, and a "Today" list with ticks.
  line: big numbers, and the whole day as a bar with the hedgehog walking along it.
  colours: one per pair of sessions (palette names or plaid look folders), repeated if short.
  places: the study sound for each pair of sessions: library, cafe, room, rain, fireplace.
Example: day-plan_night.forest.plum_library.cafe.library

The day: 5 minutes to settle in with brown noise and set goals; then sessions of
<focus> minutes (the last fifth is review: explain it simply, the Feynman way;
the first 3 minutes are brown noise only); <break> minute move breaks with
stretch, walk and yoga pictures that change every 30 seconds; a 30 minute long
break after every 2 sessions (or one in the middle, or none: day-plan-mid, day-plan-none); small encouraging messages; an ending that looks
back at the goals. The number of sessions is --rounds (3 to 8; 3 makes about a 3 hour day).
"""
import json, math, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

import render_pieces as rp
import simple as sp

HERE = Path(__file__).resolve().parent
W, H = rp.W, rp.H
# 12 pictures a second: only the small hedgehog moves, and encoding half the
# pictures makes a long day build about twice as fast (and a little smaller).
FPS = 12
ENC = ['-r', str(FPS)] + rp.ENC[2:]
FD = HERE / 'assets/fonts'
NUM, TXT, MED, TITLE = str(FD / 'Inter-Bold.otf'), str(FD / 'ZenKakuGothicNew-Bold.ttf'), str(FD / 'ZenKakuGothicNew-Medium.ttf'), str(FD / 'ShipporiMincho-Bold.ttf')
TICK = str(FD / 'DejaVuSansMono-Bold.ttf')
GOALS, SETTLE, LONG, END, OUTRO = 300, 180, 30, 60, 15
PLACES = ('library', 'cafe', 'room', 'rain', 'fireplace')
f = sp.font


def hexrgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lum(c):
    def ch(v):
        v /= 255; return v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    r, g, b = c; return .2126 * ch(r) + .7152 * ch(g) + .0722 * ch(b)


def shade(c, l, sat=1.0):
    """The same hue as c at lightness l (0 to 1), a little more saturated."""
    import colorsys
    h, _, s_ = colorsys.rgb_to_hls(*[v / 255 for v in c])
    return tuple(int(v * 255) for v in colorsys.hls_to_rgb(h, l, min(1, s_ * sat)))


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True); return (la + .05) / (lb + .05)


def mix(a, b, t):
    return tuple(int(x * (1 - t) + y * t) for x, y in zip(a, b))


def css(c):
    return '#%02X%02X%02X' % c


# ---------- colours ----------
def colour_set(name):
    """bg, ink, acc, soft, card (+ a background picture for plaids/photos)."""
    pals = json.loads((HERE / 'simple/palettes.json').read_text())
    if name in pals:
        P = pals[name]; bg, ink, acc = hexrgb(P['bg']), hexrgb(P['ink']), hexrgb(P['acc'])
        # Big timers and small text must read well: on a light colour with pale
        # writing (sage, clay...), use a deep shade of the background instead.
        if contrast(ink, bg) < 4.5:
            ink = max((shade(bg, .14, 1.4), (255, 250, 240)), key=lambda c: contrast(c, bg))
        if contrast(acc, bg) < 2.6 or acc == ink:
            acc = max((shade(bg, .3, 1.8), shade(bg, .86, 1.2)), key=lambda c: contrast(c, bg))
        return dict(name=name, bg=bg, ink=ink, acc=acc, soft=mix(ink, bg, .45), card=mix(bg, ink, .07), pic=None)
    if (HERE / 'looks' / name / 'look.json').exists():
        P = sp.plaid_palette(name); t = Path(tempfile.mkdtemp()) / 'p.png'
        rp.make_background(rp.load_look(name), str(t))
        pic = Image.open(t).convert('RGB').filter(ImageFilter.GaussianBlur(3))
        pic = ImageEnhance.Brightness(pic).enhance(.5)
        ink, acc = hexrgb(P['ink']), hexrgb(P['acc'])
        return dict(name=name, bg=(0x2A, 0x1F, 0x24), ink=ink, acc=acc, soft=mix(ink, (40, 30, 34), .4), card=(0x24, 0x1A, 0x1E), pic=pic)
    raise SystemExit(f'unknown colour {name}: a colour from palettes.json or a plaid/photo look folder')


# ---------- the day plan ----------
def is_long(i, n, mode):
    """Is the break after session i a 30 minute long break? mode: two (every 2 sessions), mid (one in the middle), none."""
    if mode == 'none': return False
    if mode == 'mid': return i == (n + 1) // 2
    return i % 2 == 0


def plan(n, focus_min, brk_min, long_mode='two'):
    """Pieces in order: dicts with kind, name, seconds, session number, colour pair."""
    review = max(1, round(focus_min / 5))      # 50 -> 10 minutes of review, 25 -> 5
    items = [dict(kind='goals', name='goals', secs=GOALS, sess=0, pair=0)]
    for i in range(1, n + 1):
        pair = (i - 1) // 2
        items.append(dict(kind='session', name=f'session_{i}', secs=focus_min * 60, sess=i, pair=pair, review=review * 60))
        if i < n:
            long = is_long(i, n, long_mode)
            items.append(dict(kind='long' if long else 'break', name=f'break_{i}', secs=(LONG if long else brk_min) * 60, sess=i,
                              pair=i // 2 if long else pair))     # a long break already shows the next colour
    items.append(dict(kind='end', name='end', secs=END, sess=n, pair=(n - 1) // 2))
    items.append(dict(kind='outro', name='outro', secs=OUTRO, sess=n, pair=(n - 1) // 2))
    t = 0
    for it in items:
        it['start'] = t; t += it['secs']
    return items, t


# ---------- stretch, walk and yoga figures ----------
def _p(**k): return k
POSES = [
    ('Reach for the sky', _p(head=(0, -270), neck=(0, -235), hip=(0, -120), le=(-35, -300), lh=(-55, -360), re=(35, -300), rh=(55, -360), lk=(-18, -60), lf=(-25, 0), rk=(18, -60), rf=(25, 0))),
    ('Side bend', _p(head=(-52, -262), neck=(-35, -228), hip=(0, -120), le=(-50, -185), lh=(-62, -140), re=(10, -295), rh=(-60, -330), lk=(-18, -60), lf=(-25, 0), rk=(18, -60), rf=(25, 0))),
    ('Tree pose', _p(head=(0, -270), neck=(0, -235), hip=(0, -120), le=(-30, -300), lh=(0, -345), re=(30, -300), rh=(0, -345), lk=(-5, -60), lf=(-5, 0), rk=(55, -95), rf=(0, -70))),
    ('Forward fold', _p(head=(48, -62), neck=(40, -95), hip=(0, -165), le=(55, -55), lh=(58, -8), re=(62, -55), rh=(68, -8), lk=(-2, -82), lf=(-10, 0), rk=(6, -82), rf=(12, 0))),
    ('Walk around', _p(head=(5, -270), neck=(5, -235), hip=(0, -120), le=(-25, -180), lh=(-40, -135), re=(35, -185), rh=(60, -145), lk=(-35, -62), lf=(-60, 0), rk=(30, -55), rf=(45, 0))),
    ('Walk around', _p(head=(5, -270), neck=(5, -235), hip=(0, -120), le=(35, -185), lh=(55, -140), re=(-25, -180), rh=(-45, -140), lk=(30, -60), lf=(55, 0), rk=(-30, -58), rf=(-50, 0))),
    ('Arm circles', _p(head=(0, -270), neck=(0, -235), hip=(0, -120), le=(-70, -235), lh=(-140, -235), re=(70, -235), rh=(140, -235), lk=(-18, -60), lf=(-25, 0), rk=(18, -60), rf=(25, 0))),
    ('Warrior', _p(head=(-10, -250), neck=(-10, -215), hip=(0, -105), le=(-80, -215), lh=(-150, -215), re=(65, -215), rh=(135, -215), lk=(-75, -55), lf=(-90, 0), rk=(50, -55), rf=(95, 0))),
    ('Neck stretch', _p(head=(-26, -262), neck=(0, -235), hip=(0, -120), le=(-62, -255), lh=(-40, -295), re=(22, -180), rh=(28, -130), lk=(-18, -60), lf=(-25, 0), rk=(18, -60), rf=(25, 0))),
    ('Shoulder rolls', _p(head=(0, -270), neck=(0, -238), hip=(0, -120), le=(-30, -200), lh=(-30, -150), re=(30, -200), rh=(30, -150), lk=(-18, -60), lf=(-25, 0), rk=(18, -60), rf=(25, 0))),
]
WALK = 'walk'
BREAK_ORDER = [0, WALK, 1, WALK, 2, 6, WALK, 3, 7, WALK, 8, 9]
LONG_ORDER = [WALK, WALK, 0, WALK, WALK, 1, WALK, 9, WALK, WALK, 7, WALK]


def pose_at(kind, t, nth):
    order = LONG_ORDER if kind == 'long' else BREAK_ORDER
    p = order[(int(t) // 30 + nth * 5) % len(order)]
    return (4 + int(t) % 2) if p == WALK else p     # walking: the two steps swap every second


_pose_cache = {}


def pose_img(i, col, size):
    key = (i, col, size)
    if key not in _pose_cache:
        k = 3; im = Image.new('RGBA', (size * k, size * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        pose = POSES[i][1]; s = size / 420 * k * .95; cx, cy, w = size * k / 2, size * k * .94, 12 * size / 420 * k
        pt = lambda n: (cx + pose[n][0] * s, cy + pose[n][1] * s)
        for a, b in (('neck', 'hip'), ('neck', 'le'), ('le', 'lh'), ('neck', 're'), ('re', 'rh'), ('hip', 'lk'), ('lk', 'lf'), ('hip', 'rk'), ('rk', 'rf')):
            d.line([pt(a), pt(b)], fill=col, width=round(w))
        for n in pose:
            if n != 'head':
                x, y = pt(n); d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=col)
        hx, hy = pt('head'); r = 26 * s
        d.ellipse((hx - r, hy - r, hx + r, hy + r), outline=col, width=round(w))
        _pose_cache[key] = im.resize((size, size), Image.LANCZOS)
    return _pose_cache[key]


# ---------- encouraging messages ----------
MSGS = ['you can do this', "you're doing great", 'something is better than nothing', 'proud of you for showing up',
        'small steps still count', 'one page at a time', "keep going, you've got this", 'look how far you came']
BREAK_MSGS = ['drink some water', 'stretch it out, you earned it', "you're doing great", 'rest is part of studying']
_pill_cache = {}


def pill(text, bg, ink):
    key = (text, bg, ink)
    if key not in _pill_cache:
        fn = f(TXT, 40); w = int(ImageDraw.Draw(Image.new('RGBA', (1, 1))).textlength(text, font=fn) + 90)
        im = Image.new('RGBA', (w + 40, 120), (0, 0, 0, 0))
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((20, 26, w + 20, 106), 40, fill=(0, 0, 0, 55))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)))
        d = ImageDraw.Draw(im); d.rounded_rectangle((20, 16, w + 20, 96), 40, fill=bg)
        d.text((20 + w / 2, 56), text, font=fn, fill=ink, anchor='mm')
        _pill_cache[key] = im
    return _pill_cache[key]


def message_at(it, t, counter):
    """The message showing at second t of a piece (or None). 8 seconds each."""
    k = it['kind']
    if k == 'session':
        F = it['secs'] - it['review']
        for at in (2, F // 2, F + 2):
            if at <= t < at + 8:
                return MSGS[(counter + at) % len(MSGS)]
    elif k in ('break', 'long'):
        for at in ((3, 900) if k == 'long' else (3,)):
            if at <= t < at + 8:
                return BREAK_MSGS[(counter + at) % len(BREAK_MSGS)]
    elif k == 'goals' and 4 <= t < 12:
        return "you showed up, that's the hardest part"
    return None


def settle_len(F):
    """Brown noise at the start of each session: 3 minutes, less for short sessions."""
    return min(SETTLE, F // 4)


def mmss(s):
    s = max(0, int(round(s))); h, m = divmod(s // 60, 60)
    return f'{h}:{m:02d}:{s % 60:02d}' if h else f'{m}:{s % 60:02d}'


# ---------- what each second says ----------
def phase(it, t, place):
    """(label, timer seconds left, ring fraction left, prompt lines, title)."""
    k = it['kind']
    if k == 'goals':
        return ('settle in · set your goals', GOALS - t, 1 - t / GOALS,
                ['1 to 3 goals for the whole day', 'one small goal for each session'], 'Set your goals for today')
    if k == 'session':
        F = it['secs'] - it['review']
        if t < F:
            lab = 'settle in · brown noise' if t < settle_len(F) else f'focus · {place}'
            return (lab, F - t, 1 - t / F, [], None)
        r = t - F
        return ('review · explain it simply', it['review'] - r, 1 - r / it['review'],
                [f"what did you learn in the last {F // 60} minutes?", 'explain it as if teaching a friend', 'find the gaps, then fill them'],
                'Review: explain it simply')
    if k in ('break', 'long'):
        title = 'Long break' if k == 'long' else 'stand up, move a little'
        lines = ['eat something, walk outside, rest your eyes'] if k == 'long' else ['a new move every 30 seconds']
        return ('long break · 30 minutes' if k == 'long' else f'move · {it["secs"] // 60} minute break', it['secs'] - t, 1 - t / it['secs'], lines, title)
    return ('done', 0, 1, ['look back at your goals', 'what did you finish today?'], 'You did it!')


class Day:
    def __init__(self, a):
        try:
            head, cols, places = a.look.split('_', 2)
            bits = head.split('-')[1:]                  # day-plan, day-plan-mid, day-line-none
            self.layout = bits[0]
            self.long_mode = bits[1] if len(bits) > 1 and bits[1] in ('two', 'mid', 'none') else 'two'
        except ValueError:
            raise SystemExit('full day looks: day-<plan|line>[-two|-mid|-none]_<colours>_<places>')
        if self.layout not in ('plan', 'line'):
            raise SystemExit('full day layout: plan or line')
        self.n = max(1, min(10, a.rounds))
        self.items, self.total = plan(self.n, a.focus, a.brk, self.long_mode)
        names = [c for c in cols.split('.') if c] or ['night']
        self.places = [p if p in PLACES else 'library' for p in places.split('.') if p] or ['library']
        pairs = (self.n + 1) // 2
        self.cols = [colour_set(names[i % len(names)]) for i in range(pairs)]
        self.place_of = lambda pair: self.places[pair % len(self.places)]
        self.hog_clip = rp.hog_clip('focus', False)

    # ----- the parts that stay the same for a whole piece -----
    def static(self, it):
        C = self.cols[it['pair']]
        im = (C['pic'].convert('RGBA') if C['pic'] is not None else Image.new('RGBA', (W, H), C['bg'] + (255,)))
        d = ImageDraw.Draw(im)
        done = sum(1 for x in self.items if x['kind'] == 'session' and x['start'] < it['start'])
        if self.layout == 'plan':
            self._plan_list(d, im, it, C, done)
        else:
            self._timeline(d, it, C, done)
        return im, done

    def _plan_list(self, d, im, it, C, done):
        rows = [x for x in self.items if x['kind'] in ('goals', 'session', 'long')]
        shown = rows if len(rows) <= 11 else [x for x in rows if x['kind'] != 'long']
        x0, rh = 1180, min(74, int(760 / len(shown)))
        ch = min(900, 165 + len(shown) * rh + 50)          # a short day (3 sessions) gets a shorter card, centred
        y0 = 90 + (900 - ch) // 2
        if C['pic'] is not None:
            sp.panel(im, (x0, y0, x0 + 600, y0 + ch))
        else:
            d.rounded_rectangle((x0, y0, x0 + 600, y0 + ch), 36, fill=C['card'])
        d.text((x0 + 50, y0 + 46), 'Today', font=f(TITLE, 54), fill=C['ink'])
        d.text((x0 + 550, y0 + 76), f'{done} of {self.n} done', font=f(TXT, 32), fill=C['acc'], anchor='rm')
        cur = it
        if it['kind'] == 'break':
            cur = next(x for x in self.items if x['kind'] == 'session' and x['sess'] == it['sess'])
        for i, x in enumerate(shown):
            y = y0 + 165 + i * rh
            is_cur = x is cur and it['kind'] not in ('end', 'outro')
            is_done = x['start'] < it['start'] and (x is not cur or it['kind'] == 'break')
            dot = self.cols[x['pair']]['acc']
            if is_cur:
                d.rounded_rectangle((x0 + 30, y - 12, x0 + 570, y + rh - 22), 20, fill=mix(C['card'], C['ink'], .08) + (255,))
            if is_done:
                d.ellipse((x0 + 47, y + 5, x0 + 77, y + 35), fill=dot)
                d.text((x0 + 62, y + 21), '✓', font=f(TICK, 24), fill=self.cols[x['pair']]['bg'], anchor='mm')
            else:
                d.ellipse((x0 + 50, y + 8, x0 + 74, y + 32), outline=dot, width=4, fill=dot if is_cur else None)
            name = {'goals': 'Set goals', 'session': f'Session {x["sess"]}', 'long': 'Long break'}[x['kind']]
            sub = {'goals': f'{GOALS // 60} min', 'session': f'{(x["secs"] - x.get("review", 0)) // 60} + {x.get("review", 0) // 60} review', 'long': f'{LONG} min'}[x['kind']]
            if is_cur and it['kind'] == 'break':
                sub = 'break now'
            d.text((x0 + 100, y + 20), name, font=f(TXT, 38), fill=C['soft'] if is_done else C['ink'], anchor='lm')
            d.text((x0 + 540, y + 20), sub, font=f(MED, 28), fill=C['acc'] if is_cur else C['soft'], anchor='rm')

    def _timeline(self, d, it, C, done):
        # sessions done: dots, top right
        x = W - 160
        for i in range(self.n, 0, -1):
            r = 15; cx = x - (self.n - i) * 46 - r
            if i <= done:
                d.ellipse((cx - r, 135 - r, cx + r, 135 + r), fill=C['acc'])
            else:
                d.ellipse((cx - r, 135 - r, cx + r, 135 + r), outline=C['soft'], width=4)
        d.text((W - 160, 180), f'{done} of {self.n} sessions done', font=f(MED, 30), fill=C['soft'], anchor='ra')
        # the day as blocks, each pair of sessions in its own colour
        xx, y, span = 160, 900, W - 320
        day = [x for x in self.items if x['kind'] not in ('end', 'outro')]
        tot = sum(x['secs'] for x in day)
        for x in day:
            w = span * x['secs'] / tot; past = x['start'] < it['start'] or it['kind'] in ('end', 'outro')
            Cx = self.cols[x['pair']]
            fade = lambda c: mix(C['bg'], c, .35)
            if x['kind'] == 'session':
                fw = w * (x['secs'] - x['review']) / x['secs']
                d.rounded_rectangle((xx + 3, y, xx + fw - 2, y + 26), 8, fill=Cx['ink'] if past else fade(Cx['ink']))
                d.rounded_rectangle((xx + fw + 2, y, xx + w - 2, y + 26), 8, fill=Cx['acc'] if past else fade(Cx['acc']))
            else:
                d.rounded_rectangle((xx + 3, y + 8, xx + w - 3, y + 18), 5, fill=Cx['acc'] if past else fade(Cx['acc']))
            xx += w
        d.text((160, y + 60), 'start', font=f(MED, 28), fill=C['soft'])
        d.text((W - 160, y + 60), 'done', font=f(MED, 28), fill=C['soft'], anchor='ra')
        if it['kind'] in ('break', 'long'):
            mx = self.marker_x(it)
            d.polygon([(mx - 14, y - 26), (mx + 14, y - 26), (mx, y - 6)], fill=C['acc'])

    def marker_x(self, it):
        day = [x for x in self.items if x['kind'] not in ('end', 'outro')]
        tot = sum(x['secs'] for x in day)
        return 160 + (W - 320) * min(1, (it['start'] + (it['secs'] * .5 if it['kind'] in ('break', 'long') else 0)) / tot)

    def small_hog(self, h, tmp):
        """The hedgehog clip cut out and shrunk to h pixels tall, once (a light
        RGBA file that is quick to read), instead of every frame."""
        if not hasattr(self, '_small'):
            self._small = {}
        if h not in self._small:
            bb = self.hog_bbox; hw = round(h * bb[2] / bb[3]); hw += hw % 2
            out = tmp / f'hog_{h}.mov'
            rp.run(['ffmpeg', '-v', 'error', '-y', '-c:v', 'libvpx-vp9', '-i', str(self.hog_clip),
                    '-vf', f'setpts=(PTS-STARTPTS)/{rp.STUDY_SPEED},fps={FPS},crop={bb[2]}:{bb[3]}:{bb[0]}:{bb[1]},scale={hw}:{h}:flags=lanczos,format=argb',
                    '-c:v', 'qtrle', str(out)])
            self._small[h] = (out, hw)
        return self._small[h]

    # ----- where the hedgehog sits -----
    def hog_box(self, it):
        """(height, x, y) of the hedgehog for pieces that show her at her desk, else None."""
        if it['kind'] not in ('goals', 'session', 'end'):
            return None
        if self.layout == 'plan':
            return (330, 620, 460)        # centre of the ring
        mx = self.marker_x(it) if it['kind'] != 'end' else W - 160
        return (120, mx, 900 - 64)

    # ----- the part that changes every second -----
    REGION = {'plan': (0, 0, 1160, 1080), 'line': (0, 0, 1920, 860)}

    def layer(self, it, t, nth, cache):
        C = self.cols[it['pair']]; rx, ry, rw, rh = self.REGION[self.layout]
        lab, left, frac, lines, title = phase(it, t, self.place_of(it['pair']))
        im = Image.new('RGBA', (rw, rh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        k = it['kind']; ink, acc = C['ink'], C['acc']
        msg = message_at(it, t, nth)
        if self.layout == 'plan':
            cx, cy, D = 620, 450, 560
            q = round(frac * 480) / 480
            key = ('ring', it['pair'], q)
            if key not in cache:
                cache.clear() if len(cache) > 1200 else None
                cache[key] = sp.ring_img(D, q, {'track': [css(ink), .22], 'acc': css(acc), 'bg': css(C['bg'])})
            im.alpha_composite(cache[key], (cx - D // 2, cy - D // 2))
            if k in ('break', 'long'):
                pz = pose_at(k, t, nth); im.alpha_composite(pose_img(pz, acc, 360), (cx - 180, cy - 200))
                lab = ('long break · ' if k == 'long' else 'move · ') + POSES[pz][0].lower()
            if k == 'outro':
                return self._outro(it)
            d.text((cx, cy + D // 2 + 80), mmss(left) if k != 'end' else 'done!', font=f(NUM, 120), fill=ink, anchor='mm')
            d.text((cx, cy + D // 2 + 160), lab if k != 'end' else 'look back at your goals', font=f(TXT, 38), fill=acc, anchor='mm')
            if lines and k in ('goals', 'session', 'long', 'end'):
                top = ' · '.join(lines[:2]) if k != 'session' else lines[0] + ' ' + lines[1]
                d.text((cx, 70), top, font=f(MED, 32), fill=ink + (215,), anchor='mm')
            if msg:
                p = pill(msg, acc, C['bg']); im.alpha_composite(p, (cx - p.width // 2, 110 if not lines else 105))
        else:
            if k == 'outro':
                return self._outro(it)
            d.text((160, 120), lab.upper().replace(' · ', '  ·  '), font=f(TXT, 36), fill=acc)
            if k == 'session' and not lines:
                d.text((W // 2, 470), mmss(left), font=f(NUM, 300), fill=ink, anchor='mm')
            elif k in ('break', 'long'):
                pz = pose_at(k, t, nth)
                im.alpha_composite(pose_img(pz, acc, 460), (250, 230))
                d.text((480, 730), POSES[pz][0], font=f(TITLE, 48), fill=ink, anchor='mm')
                d.text((1180, 380), mmss(left), font=f(NUM, 200), fill=ink, anchor='mm')
                d.text((1180, 540), title, font=f(TITLE, 56), fill=ink, anchor='mm')
                for i, l in enumerate(lines):
                    d.text((1180, 620 + i * 50), l, font=f(MED, 36), fill=ink + (180,), anchor='mm')
            else:
                d.text((W // 2, 350), mmss(left) if k != 'end' else 'done!', font=f(NUM, 170), fill=ink, anchor='mm')
                d.text((W // 2, 510), title, font=f(TITLE, 64), fill=ink, anchor='mm')
                for i, l in enumerate(lines):
                    d.text((W // 2, 600 + i * 56), l, font=f(MED, 38), fill=ink + (190,), anchor='mm')
            if msg:
                p = pill(msg, acc, C['bg'])
                im.alpha_composite(p, (W // 2 - p.width // 2, 190 if k in ('break', 'long') else 730 if k == 'session' and not lines else 760))
        return im

    def _outro(self, it):
        C = self.cols[it['pair']]; rx, ry, rw, rh = self.REGION[self.layout]
        im = Image.new('RGBA', (rw, rh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        cx = rw // 2
        d.text((cx, 330), 'thanks for studying with me', font=f(TXT, 64), fill=C['ink'], anchor='mm')
        d.text((cx, 420), 'Daftari Notes  ·  a handwriting notebook app with an AI tutor', font=f(TXT, 34 if self.layout == 'line' else 28), fill=C['soft'], anchor='mm')
        d.text((cx, 480), 'join the Android test  ·  link in the description', font=f(TXT, 30 if self.layout == 'line' else 26), fill=C['soft'], anchor='mm')
        return im


# ---------- pieces ----------
def hog_frame(clip, at=10):
    t = Path(tempfile.mkdtemp()) / 'h.png'
    rp.run(['ffmpeg', '-v', 'error', '-y', '-c:v', 'libvpx-vp9', '-ss', str(at), '-i', str(clip), '-frames:v', '1', str(t)])
    im = Image.open(t).convert('RGBA'); return im.crop(im.getbbox())


def piece(day, it, nth, tmp, out):
    """One piece. Each second is drawn once as a whole picture (it only changes
    once a second), turned into video colours once, and repeated; only the small
    hedgehog clip is laid on top of every frame. That keeps long days quick."""
    import subprocess
    bg, _ = day.static(it)
    box = day.hog_box(it) if it['kind'] != 'outro' else None
    rx, ry, rw, rh = day.REGION[day.layout]
    if box:
        h, x, y = box
        small, hw = day.small_hog(h, tmp)
        hog_in = ['-stream_loop', '-1', '-i', str(small)]
        filt = f'[0:v]format=yuv420p,fps={FPS}[b];[b][1:v]overlay={round(x - hw / 2)}:{round(y - h / 2)}:format=auto,format=yuv420p'
    else:
        hog_in = []
        filt = f'[0:v]format=yuv420p,fps={FPS}'
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '1', '-i', '-',
           *hog_in, '-filter_complex', filt, '-t', str(it['secs']), *ENC, str(out / f'{it["name"]}.mp4')]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cache = {}
    try:
        for t in range(it['secs']):
            fr = bg.copy(); fr.alpha_composite(day.layer(it, t, nth, cache), (rx, ry))
            proc.stdin.write(fr.convert('RGB').tobytes())
            PROG[0] += 1
            if PROG[0] % 60 == 0:
                rp.progress(f'Making the video ({it["name"].replace("_", " ")})', 3 + 85 * PROG[0] / max(1, PROG[1]))
    except BrokenPipeError:
        pass
    proc.stdin.close()
    if proc.wait():
        raise SystemExit(f'ffmpeg failed for {it["name"]}')


PROG = [0, 1]


def still(day, it, t, nth):
    bg, _ = day.static(it)
    box = day.hog_box(it)
    if box:
        h, x, y = box; hog = day.hog_still
        hw = round(h * hog.width / hog.height); hs = hog.resize((hw, h), Image.LANCZOS)
        bg.alpha_composite(hs, (round(x - hw / 2), round(y - h / 2)))
    rx, ry, rw, rh = day.REGION[day.layout]
    bg.alpha_composite(day.layer(it, t, nth, {}), (rx, ry))
    return bg.convert('RGB')


def sound_plan(day):
    """Segments (start, end, phase) and the mix for each phase."""
    segs, events = [], []
    for it in day.items:
        a, k = it['start'], it['kind']; place = day.place_of(it['pair'])
        if k == 'goals':
            segs.append((a, a + it['secs'], 'settle'))
        elif k == 'session':
            F = it['secs'] - it['review']
            S = settle_len(F)
            segs += [(a, a + S, 'settle'), (a + S, a + F, f'focus:{place}'), (a + F, a + it['secs'], f'review:{place}')]
            events += [(a, 'start'), (a + F, 'pop')]
        else:
            segs.append((a, a + it['secs'], 'break'))
            if k in ('break', 'long', 'end'):
                events.append((a, 'end'))
    lvl = {'library': ('soft', 'steady'), 'cafe': ('soft', 'waves'), 'room': ('medium', 'steady'), 'rain': ('soft', 'steady'), 'fireplace': ('soft', 'steady')}
    mixd = {'settle': [{'s': 'brown', 'lvl': 'soft', 'move': 'steady'}],
            'break': [{'s': 'rain', 'lvl': 'low', 'move': 'steady'}], 'focus': [], }
    for p in set(day.places):
        l, m = lvl[p]
        mixd[f'focus:{p}'] = [{'s': p, 'lvl': l, 'move': m}, {'s': 'brown', 'lvl': 'low', 'move': 'steady'}]
        mixd[f'review:{p}'] = [{'s': p, 'lvl': 'low', 'move': m}, {'s': 'brown', 'lvl': 'low', 'move': 'steady'}]
    return segs, events, mixd


def render(a, out):
    day = Day(a)
    tmp = Path(tempfile.mkdtemp())
    # where the hedgehog is in the clip's square frame (the same for every frame)
    t0 = tmp / 'h0.png'
    rp.run(['ffmpeg', '-v', 'error', '-y', '-c:v', 'libvpx-vp9', '-ss', '10', '-i', str(day.hog_clip), '-frames:v', '1', str(t0)])
    b = Image.open(t0).getbbox(); pad = 20
    ww, hh = Image.open(t0).size
    b = (max(0, b[0] - pad), max(0, b[1] - pad), min(ww, b[2] + pad), min(hh, b[3] + pad))
    day.hog_bbox = (b[0], b[1], b[2] - b[0], b[3] - b[1])
    day.hog_still = Image.open(t0).convert('RGBA').crop(b)
    if a.stills:
        def save(im, n): im.save(out / n, quality=88)
        it = {x['name']: x for x in day.items}
        save(still(day, day.items[0], 6, 0), 'intro.jpg')
        s = it.get('session_3') or it['session_1']; save(still(day, s, 18 * 60, 2), 'focus.jpg')
        save(still(day, s, s['secs'] - 300, 2), 'review.jpg')
        b1 = it.get('break_1'); save(still(day, b1 or day.items[-2], 4, 1), 'break.jpg')
        save(still(day, day.items[-2], 10, 0), 'end.jpg')
        save(still(day, day.items[-1], 5, 0), 'outro.jpg')
        print('done:', out)
        return
    PROG[1] = day.total
    for nth, it in enumerate(day.items):
        piece(day, it, nth, tmp, out)
    segs, events, mixd = sound_plan(day)
    (out / 'pieces.json').write_text(json.dumps({
        'look': a.look, 'fullday': True, 'intro_mode': 'card',
        'sequence': [it['name'] for it in day.items],
        'durations': {it['name']: it['secs'] for it in day.items},
        'segments': segs, 'events': events, 'mix': mixd}, indent=1))
    print('done:', out, f'({day.total / 3600:.2f} h)')
