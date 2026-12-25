"""Space Rings (look rings-space): a water ring toss toy in space, made with Soaad on 25 Dec.

    python studio/render_pieces.py --look rings-space --focus 50 --break 10 --rounds 3 --out pieces/

- The frame is a simple see-through navy toy with water inside: a wide screen, one round air button on
  each side (gold left, cyan right) and the timer strip on top. No other buttons.
- The screen: a pixel space card ("SPACE RINGS", nebula, planets, a tiny pixel Sabri in his helmet) behind
  water, two rocket poles and 10 floating rings.
- Focus: every few minutes a button presses on its own, soft bubbles push the rings up, they tumble and sink
  (rings_sim.py). Some land, some just miss, and the last ring lands near the end of each round.
- Break: both buttons press together and every ring lets go (the reset). The big 3D Sabri floats in and
  stretches while a box types an affirmation and an eye-rest tip, then GET READY for the next round.
- Sound (join.py + spacesound.py): the space ambiance with soft, muffled bubbles and gentle chimes only.
- Quiet stretches cost almost nothing: when nothing moves, the screen is drawn once a second.
"""
import json, math, os, random, subprocess, tempfile
from pathlib import Path

import numpy as np
import cairocffi as cairo
from PIL import Image, ImageDraw, ImageFilter

import render_pieces as rp
import gameroom as gr
import spaceship as sp
import rings_sim as S
from spacefont import F as FONT

HERE = Path(__file__).resolve().parent
A = HERE / 'assets/rings'
W, H, FPS = rp.W, rp.H, rp.FPS
SW, SH = S.SW, S.SH
BX, BY, BW, BH, BR = 36, 36, 1848, 1008, 170       # the toy's body
SX, SY = 300, 178                                  # the screen
LX, LY, LW, LH = SX + SW // 2 - 300, 66, 600, 86   # the timer strip
SAB = (378, 470)                                   # the floating Sabri clip (packed: colour left, alpha right)
THEMES = {}
THEMES['rings-space'] = TH = dict(page='#121a33', body0='#2B3E78', body1='#1A2450', bezel='#141b38', label='#C9D6FF', btn=['#FFD66B', '#7FE7FF'],
          rings=['#FF9AD1', '#7FE7FF', '#FFD66B', '#B79AFF', '#8DF0B0'], water='#7FB8FF', nose='#D2473B',
          sky0=(20, 26, 60), sky1=(34, 22, 70), title=(255, 214, 107), title_sh=(180, 70, 58),
          nebula=[(.33, .45, 40, (120, 60, 160)), (.72, .6, 30, (200, 80, 140)), (.2, .7, 26, (60, 110, 190))])
# the pink one (Day 29): see-through lilac plastic, a pastel pink galaxy, pink and cyan buttons
THEMES['rings-pastel'] = dict(page='#E9E1F5', body0='#CDBDF0', body1='#B6A3E6', bezel='#7D6BB8', label='#FFFFFF', btn=['#FFB3D9', '#9FE6FF'],
          rings=['#FF9AD1', '#7FE7FF', '#FFD66B', '#B79AFF', '#FFFFFF'], water='#FFC4E8', nose='#FF7AA8',
          sky0=(120, 110, 200), sky1=(230, 150, 200), title=(255, 255, 255), title_sh=(150, 90, 170),
          nebula=[(.33, .45, 40, (250, 190, 230)), (.72, .6, 30, (170, 210, 255)), (.2, .7, 26, (255, 220, 240))])


def hexc(h, a=1.0):
    h = h.lstrip('#'); return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


def rrect(cr, x, y, w, h, r):
    cr.new_sub_path(); cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); cr.close_path()


def to_img(surf):
    return Image.frombuffer('RGBA', (surf.get_width(), surf.get_height()), bytes(surf.get_data()), 'raw', 'BGRA', 0, 1).copy()


def surf_of(img):
    return cairo.ImageSurface.create_for_data(bytearray(img.convert('RGBA').tobytes('raw', 'BGRA')), cairo.FORMAT_ARGB32, img.width, img.height)


def bitmap(t):
    rows = [[] for _ in range(7)]
    for ch in t.upper():
        g = FONT.get(ch, FONT[' '])
        for r in range(7):
            rows[r] += [c == '1' for c in g[r].ljust(5, '0')[:5]] + [False]
    return np.array(rows, bool)[:, :-1]


# ---------- the printed space card behind the water ----------
_sab = None


def small_sabri():
    global _sab
    if _sab is None:
        _sab = Image.open(A / 'sabri_small.png').convert('RGBA')
    return _sab


def card(with_sabri=True, seed=3):
    Sc = 5; w, h = SW // Sc + 1, SH // Sc + 1; r = random.Random(seed)
    yy, xx = np.mgrid[0:h, 0:w]
    k = (yy / h)[..., None]; img = (np.array(TH['sky0']) * (1 - k) + np.array(TH['sky1']) * k).astype(np.uint8)
    for (fx, fy, rad, col) in TH['nebula']:
        d = ((xx - fx * w) ** 2 + (yy - fy * h) ** 2) / rad ** 2
        m = (d < 1) & (((xx + yy) % 2 == 0) | (d < .45)); img[m] = (img[m] * .45 + np.array(col) * .55).astype(np.uint8)
    for _ in range(150):
        x, y = r.randrange(w), r.randrange(h); img[y, x] = r.choice([(255, 255, 255), (190, 230, 255), (255, 230, 160)])
    for _ in range(12):
        x, y = r.randrange(4, w - 4), r.randrange(4, h - 4); c = r.choice([(255, 255, 255), (127, 231, 255), (255, 154, 209), (255, 214, 107)])
        for dx, dy in [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2)]:
            img[y + dy, x + dx] = c

    def disc(cx, cy, rad, c0, c1):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2); m = d <= rad; sh = ((xx - cx) + (yy - cy)) / rad
        img[m & (sh <= .3)] = c0; img[m & (sh > .3)] = c1
        img[m & (((yy - cy) % 5) == 0) & (sh <= .3)] = (np.array(c0) * .85).astype(np.uint8)
    disc(w - 50, 34, 14, (232, 170, 90), (162, 119, 63))
    for a in np.linspace(0, 2 * math.pi, 240):
        x = int(w - 50 + math.cos(a) * 24); y = int(34 + math.sin(a) * 6)
        if math.sin(a) > 0 or ((x - (w - 50)) ** 2 + (y - 34) ** 2) > 196:
            img[y, x] = (240, 220, 170)
    disc(30, 30, 11, (98, 150, 224), (58, 96, 170))
    disc(int(w * .68), int(h * .75), 5, (226, 96, 84), (160, 60, 56))
    SHIP = ["..W..", ".WCW.", "WWWWW", "S.W.S", "O...O"]; pal = {'W': (233, 238, 252), 'C': (62, 198, 224), 'S': (170, 180, 212), 'O': (255, 122, 47)}
    for j, row in enumerate(SHIP):
        for i, c in enumerate(row):
            if c != '.':
                img[int(h * .78) + j, w - 45 + i] = pal[c]
    for (x, y) in [(int(w * .27), 30), (int(w * .83), 22), (int(w * .4), h - 12)]:
        for dx, dy in [(0, 0), (1, 0), (0, 1), (1, 1), (2, 1), (1, 2)]:
            img[y + dy, x + dx] = (150, 150, 160)
    t = np.kron(bitmap('SPACE RINGS'), np.ones((2, 2), bool)); th_, tw = t.shape; ox = (w - tw) // 2; oy = 6
    img[oy + 2:oy + 2 + th_, ox + 2:ox + 2 + tw][t] = TH['title_sh']; img[oy:oy + th_, ox:ox + tw][t] = TH['title']
    im = Image.fromarray(img).resize((w * Sc, h * Sc), Image.NEAREST).crop((0, 0, SW, SH)).convert('RGBA')
    if with_sabri:
        sb = Image.open(A / 'sabri_small.png').convert('RGBA')   # the 3D Sabri from the space game, sharp (not pixelated)
        im.alpha_composite(sb, (SW // 2 - sb.width // 2, int(SH * .22)))
    tint = Image.new('RGBA', (SW, SH), tuple(int(v * 255) for v in hexc(TH['water'])[:3]) + (36,))
    return Image.alpha_composite(im, tint)


# ---------- the screen: rings, rockets, bubbles ----------
def rocket(cr, p):
    x, base, top, k = p['x'], p['base'], p['top'], S.RS
    cr.save(); cr.translate(x, base + 4); cr.scale(1, .35); cr.arc(0, 0, 30, 0, 7); cr.restore(); cr.set_source_rgba(*hexc('#C9D2E6')); cr.fill()
    cr.set_source_rgba(.85, .9, 1, .95); cr.set_line_width(6); cr.move_to(x, base); cr.line_to(x, top); cr.stroke()
    cr.save(); cr.translate(x, top); cr.scale(k, k)
    cr.move_to(0, -62); cr.curve_to(23, -44, 21, -9, 18, 11); cr.line_to(-18, 11); cr.curve_to(-21, -9, -23, -44, 0, -62); cr.close_path()
    cr.set_source_rgba(*hexc('#F3F1EA')); cr.fill_preserve(); cr.set_source_rgba(*hexc('#9AA3B8')); cr.set_line_width(3); cr.stroke()
    cr.move_to(0, -62); cr.curve_to(12, -53, 16, -44, 17, -39); cr.line_to(-17, -39); cr.curve_to(-16, -44, -12, -53, 0, -62); cr.close_path()
    cr.set_source_rgba(*hexc(TH['nose'])); cr.fill()
    cr.arc(0, -19, 8, 0, 7); cr.set_source_rgba(*hexc('#3EC6E0')); cr.fill_preserve(); cr.set_source_rgba(*hexc('#5E6A86')); cr.set_line_width(3); cr.stroke()
    for sg in (-1, 1):
        cr.move_to(sg * 18, -5); cr.line_to(sg * 32, 20); cr.line_to(sg * 16, 11); cr.close_path(); cr.set_source_rgba(*hexc(TH['nose'])); cr.fill()
    cr.restore()


def ring_half(cr, r, front):
    f = .34 if r.caught is not None else .3 + .7 * abs(math.sin(r.spin))
    f = f * (1 - r.flat) + .34 * r.flat
    cr.save(); cr.translate(r.x, r.y); cr.rotate(r.ang); cr.scale(1, f)
    a0, a1 = (0, math.pi) if front else (math.pi, 2 * math.pi)
    cr.arc(0, 0, S.R, a0, a1); cr.set_line_width(11 / max(f, .5) if f < .5 else 11); cr.set_source_rgba(*hexc(r.col, .96)); cr.stroke()
    if front:
        cr.arc(0, 0, S.R, math.pi * .15, math.pi * .45); cr.set_line_width(3.5); cr.set_source_rgba(1, 1, 1, .7); cr.stroke()
    cr.restore()


def pixel_text(cr, t, s, cx, cy, col, sh=(.47, .17, .14, 1)):
    m = bitmap(t); h, w = m.shape; x0 = cx - w * s / 2; y0 = cy - h * s / 2
    for (c, dx) in ((sh, s * .6), (col, 0)):
        cr.set_source_rgba(*c)
        for j in range(h):
            for i in range(w):
                if m[j, i]:
                    cr.rectangle(x0 + i * s + dx, y0 + j * s + dx, s, s)
        cr.fill()


_cards = {}
IDLE = 6.0                                           # the water's gentle motion repeats every 6 s (seamless)


class _Drift:
    """while drawing, nudge every ring a little as if the water keeps moving (starts and ends at rest)"""
    def __init__(s, sim, t):
        s.sim, s.t = sim, t
    def __enter__(s):
        w = 2 * math.pi / IDLE; s.saved = []
        for r in s.sim.rings:
            s.saved.append((r.x, r.y, r.ang, r.spin))
            ph = r.i * 1.7
            if r.caught is None:
                r.x += 12 * math.sin(w * s.t) * math.cos(ph); r.y -= 12 * abs(math.sin(w * s.t)) * (.6 + .4 * math.sin(ph))
                r.ang += .16 * math.sin(2 * w * s.t) * math.sin(ph); r.spin += .25 * math.sin(w * s.t)
            else:
                r.y -= 3 * abs(math.sin(w * s.t)) * (.5 + .5 * math.cos(ph))
    def __exit__(s, *a):
        for r, (x, y, ang, spin) in zip(s.sim.rings, s.saved):
            r.x, r.y, r.ang, r.spin = x, y, ang, spin


def water(cr, t):
    """soft light ripples and tiny specks drifting up (loops every IDLE seconds)"""
    w = 2 * math.pi / IDLE
    for k in range(5):
        y0 = 90 + k * 150
        cr.move_to(0, y0)
        for x in range(0, SW + 40, 40):
            cr.line_to(x, y0 + 14 * math.sin(x / 90 + w * t + k) + 8 * math.sin(x / 37 - 2 * w * t))
        cr.set_line_width(30); cr.set_source_rgba(1, 1, 1, .06); cr.stroke()
    rnd = random.Random(8)
    for i in range(44):
        x0, y0, sz = rnd.uniform(0, SW), rnd.uniform(0, SH), rnd.uniform(1.5, 4)
        y = (y0 - (t / IDLE) * SH * .25 * (1 + i % 3)) % SH
        x = x0 + 6 * math.sin(w * t + i)
        cr.arc(x, y, sz, 0, 7); cr.set_source_rgba(1, 1, 1, .28); cr.fill()


def screen(sim, sabri=True, over=None, t=None):
    if t is not None:
        with _Drift(sim, t):
            return _screen(sim, sabri, over, t)
    return _screen(sim, sabri, over, None)


def _screen(sim, sabri=True, over=None, t=None):
    if sabri not in _cards:
        _cards[sabri] = card(sabri)
    base = _cards[sabri]
    if sabri and t is not None:
        if 'bob' not in _cards:
            _cards['bob'] = card(False)
        base = _cards['bob'].copy(); sb = small_sabri()
        dy = int(10 * math.sin(2 * math.pi * t / IDLE)); dx = int(4 * math.sin(4 * math.pi * t / IDLE))
        base.alpha_composite(sb, (SW // 2 - sb.width // 2 + dx, int(SH * .22) + dy))
    surf = surf_of(base); cr = cairo.Context(surf)
    for r in sim.rings:
        ring_half(cr, r, False)
    for p in S.POLES:
        rocket(cr, p)
    for r in sim.rings:
        ring_half(cr, r, True)
    for b in sim.bubbles:
        cr.arc(b[0], b[1], b[4], 0, 7); cr.set_source_rgba(1, 1, 1, max(0, .7 - b[5] * .25)); cr.set_line_width(1.6); cr.stroke()
    water(cr, t if t is not None else 0)
    img = to_img(surf)
    if over:
        img = over(img)
    surf = surf_of(img); cr = cairo.Context(surf)
    for (x0, w_) in ((220, 110), (380, 36), (800, 60)):
        cr.move_to(x0, 0); cr.line_to(x0 + w_, 0); cr.line_to(x0 + w_ - 240, SH); cr.line_to(x0 - 240, SH); cr.close_path()
        cr.set_source_rgba(1, 1, 1, .05); cr.fill()
    return to_img(surf).convert('RGB')


# ---------- the toy frame, in layers that are made once ----------
_base = None
_tops = {}


def base_layer():
    global _base
    if _base is not None:
        return _base
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
    cr.set_source_rgba(*hexc(TH['page'])); cr.paint()
    g = cairo.LinearGradient(0, BY, 0, BY + BH); c0, c1 = hexc(TH['body0']), hexc(TH['body1'])
    g.add_color_stop_rgba(0, *c0[:3], 1); g.add_color_stop_rgba(1, *c1[:3], 1)
    rrect(cr, BX, BY, BW, BH, BR); cr.set_source(g); cr.fill()
    cr.save(); rrect(cr, BX + 18, BY + 18, BW - 36, BH - 36, BR - 16); cr.clip(); rnd = random.Random(4)
    for i in range(34):
        x = rnd.choice([rnd.uniform(BX + 40, SX - 30), rnd.uniform(SX + SW + 30, BX + BW - 40), rnd.uniform(BX, BX + BW)]); y = rnd.uniform(BY + 40, BY + BH - 40)
        if SX - 20 < x < SX + SW + 20 and SY - 20 < y < SY + SH + 20:
            continue
        if y < BY + 230 or abs(y - (BY + BH * .62)) < 120:
            continue
        cr.save(); cr.translate(x, y); cr.rotate(rnd.uniform(0, 3)); cr.scale(1, rnd.uniform(.3, 1)); cr.arc(0, 0, 20, 0, 7)
        cr.set_line_width(7); cr.set_source_rgba(*hexc(rnd.choice(TH['rings']), .55)); cr.stroke(); cr.restore()
    for i in range(140):
        x, y = rnd.uniform(BX, BX + BW), rnd.uniform(BY, BY + BH)
        if SX - 10 < x < SX + SW + 10 and SY - 10 < y < SY + SH + 10:
            continue
        cr.arc(x, y, rnd.uniform(2, 6), 0, 7); cr.set_source_rgba(1, 1, 1, .35); cr.set_line_width(1.4); cr.stroke()
    cr.restore()
    for x in (SX - 46, SX + SW + 46):
        for dx, a in ((-4, .18), (0, .35), (4, .18)):
            cr.move_to(x + dx, BY + 60); cr.line_to(x + dx, BY + BH - 60); cr.set_source_rgba(1, 1, 1, a); cr.set_line_width(3); cr.stroke()
    rrect(cr, SX - 16, SY - 16, SW + 32, SH + 32, 40); cr.set_source_rgba(*hexc(TH['bezel'])); cr.fill()
    rrect(cr, SX - 16, SY - 16, SW + 32, SH + 32, 40); cr.set_source_rgba(1, 1, 1, .25); cr.set_line_width(3); cr.stroke()
    rrect(cr, LX - 12, LY - 12, LW + 24, LH + 24, 26); cr.set_source_rgba(*hexc(TH['bezel'])); cr.fill()
    _base = to_img(surf).convert('RGB')
    return _base


def top_layer(pl, pr):
    """buttons (pressed by pl, pr in 0..1), labels, and the clear plastic shine"""
    key = (round(pl * 4), round(pr * 4))
    if key in _tops:
        return _tops[key]
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
    for k, (bx, col) in enumerate(((BX + (SX - 46 - BX) // 2, TH['btn'][0]), (SX + SW + 46 + (BX + BW - (SX + SW + 46)) // 2, TH['btn'][1]))):
        pv = key[k] / 4; by = BY + BH * .62 + 9 * pv
        cr.arc(bx, by + 20 - 9 * pv, 82, 0, 7); cr.set_source_rgba(0, 0, 0, .18); cr.fill()
        cr.arc(bx, by + 9 - 9 * pv, 80, 0, 7); cr.set_source_rgba(*hexc(col, .55)); cr.fill()
        c = hexc(col); dk = 1 - .12 * pv; c = (c[0] * dk, c[1] * dk, c[2] * dk, 1)
        g = cairo.RadialGradient(bx - 26, by - 30, 8, bx, by, 78)
        g.add_color_stop_rgba(0, min(1, c[0] + .25), min(1, c[1] + .25), min(1, c[2] + .25), 1); g.add_color_stop_rgba(1, c[0] * .82, c[1] * .82, c[2] * .82, 1)
        cr.arc(bx, by, 74, 0, 7); cr.set_source(g); cr.fill()
        cr.arc(bx - 24, by - 28, 20, 0, 7); cr.set_source_rgba(1, 1, 1, .45); cr.fill()
    cr.select_font_face('DejaVu Sans', 0, 1); cr.set_font_size(30); cr.set_source_rgba(*hexc(TH['label']))
    for t, y, cx in (('STUDY WITH', BY + 150, BX + (SX - 46 - BX) / 2), ('SABRI', BY + 188, BX + (SX - 46 - BX) / 2),
                     ('DAFTARI', BY + 150, SX + SW + 46 + (BX + BW - (SX + SW + 46)) / 2), ('NOTES', BY + 188, SX + SW + 46 + (BX + BW - (SX + SW + 46)) / 2)):
        e = cr.text_extents(t); cr.move_to(cx - e[2] / 2, y); cr.show_text(t)
    rrect(cr, BX, BY, BW, BH, BR); cr.set_line_width(26); cr.set_source_rgba(1, 1, 1, .22); cr.stroke()
    rrect(cr, BX + 18, BY + 18, BW - 36, BH - 36, BR - 16); cr.set_line_width(4); cr.set_source_rgba(1, 1, 1, .45); cr.stroke()
    cr.save(); rrect(cr, BX, BY, BW, BH, BR); cr.clip()
    for (x0, w_) in ((420, 150), (640, 50), (1380, 90)):
        cr.move_to(x0, BY); cr.line_to(x0 + w_, BY); cr.line_to(x0 + w_ - 380, BY + BH); cr.line_to(x0 - 380, BY + BH); cr.close_path()
        cr.set_source_rgba(1, 1, 1, .05); cr.fill()
    cr.restore()
    _tops[key] = to_img(surf)
    return _tops[key]


_lcd = {}


def lcd_strip(label, time, stage):
    key = (label, time, stage)
    if key in _lcd:
        return _lcd[key]
    _lcd.clear()
    arr = np.full((LH, LW, 3), (178, 188, 166), np.uint8); yy = np.mgrid[0:LH, 0:LW][0]
    arr[(yy % 4) == 3] = (arr[(yy % 4) == 3] * .98).astype(np.uint8)

    def text(t, s, x, y, col=(34, 38, 30)):
        m = np.kron(bitmap(t), np.ones((s, s), bool)); h, w = m.shape
        arr[y + s:y + s + h, x + s:x + s + w][m] = (150, 160, 140); arr[y:y + h, x:x + w][m] = col; return w
    text(label, 4, 26, (LH - 28) // 2); text(time, 7, LW // 2 - 115, (LH - 49) // 2); text(stage, 4, LW - 26 - len(stage) * 24 + 4, (LH - 28) // 2)
    im = Image.fromarray(arr); m = Image.new('L', (LW, LH), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, LW - 1, LH - 1), 16, fill=255)
    _lcd[key] = (im, m)
    return _lcd[key]


_smask = None


def compose(scr, label, time, stage, press=(0, 0)):
    global _smask
    if _smask is None:
        _smask = Image.new('L', (SW, SH), 0); ImageDraw.Draw(_smask).rounded_rectangle((0, 0, SW - 1, SH - 1), 26, fill=255)
    img = base_layer().copy(); img.paste(scr, (SX, SY), _smask)
    im, m = lcd_strip(label, time, stage); img.paste(im, (LX, LY), m)
    img = img.convert('RGBA'); img.alpha_composite(top_layer(*press)); return img.convert('RGB')


# ---------- the floating Sabri (break) ----------
def sabri_frames(start, count):
    """RGBA frames of the 24 s float loop, starting at frame index start"""
    w, h = SAB; n = 0
    while n < count:
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{(start % 576) / FPS:.4f}', '-i', str(A / 'sabri_float.mp4'),
                              '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        while n < count:
            buf = p.stdout.read(2 * w * h * 3)
            if len(buf) < 2 * w * h * 3:
                break
            fr = Image.frombytes('RGB', (2 * w, h), buf)
            im = fr.crop((0, 0, w, h)); im.putalpha(fr.crop((w, 0, 2 * w, h)).convert('L')); yield im
            n += 1; start += 1
        p.stdout.close(); p.wait()


SAB_SCALE = 1.0
SAB_XY = (SW // 2 - SAB[0] // 2, 96)


def with_sabri(img, sab, alpha=1.0):
    if alpha <= 0:
        return img
    if alpha < 1:
        sab = sab.copy(); sab.putalpha(sab.getchannel('A').point(lambda v: int(v * alpha)))
    img = img.copy(); img.alpha_composite(sab, SAB_XY); return img


def box(lines, tsec):
    b = sp.story_box(lines, tsec)                    # drawn for the console screen size, so cut out its bottom band and stretch to fit
    b = b.crop((0, b.height - 230, b.width, b.height)); return b.resize((SW, int(230 * SW / b.width)))


def with_box(img, lines, tsec):
    b = box(lines, tsec); img = img.copy(); img.alpha_composite(b, (0, SH - b.height - 10)); return img


# ---------- writing pieces ----------
class Writer(gr.Writer):
    pass


def idle_loop(sim, sabri, over=None, sab_frames=None):
    """6 seconds of the water moving gently (no timer), as a seamless clip"""
    path = tempfile.mktemp(suffix='.mp4')
    w = Writer(path)
    for f in range(int(IDLE * FPS)):
        t = f / FPS
        scr = screen(sim, sabri, over, t)
        w.key = None; w.put(f, lambda: compose(scr, '', '', ''))
    w.close()
    return path


def idle_piece(out, secs, sim, sabri, lcd_fn, over=None):
    """nothing is pressed: the water keeps moving gently (a 6 s loop), the timer once a second"""
    loop = idle_loop(sim, sabri, over)
    blank = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-i', loop,
                          '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', '1', '-i', '-',
                          '-filter_complex', f'[1:v]fps={FPS}[t];[0:v][t]overlay=0:0:eof_action=repeat,format=yuv420p',
                          '-t', str(secs), *rp.ENC, out], stdin=subprocess.PIPE)
    for s_ in range(int(math.ceil(secs)) + 1):
        lab, tm, st = lcd_fn(s_); im, mk = lcd_strip(lab, tm, st)
        o = blank.copy(); o.paste(im, (LX, LY), mk); p.stdin.write(o.tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit(f'ffmpeg failed for {out}')
    os.remove(loop)


def sabri_long_piece(out, secs, sim, start_frame, lcd_fn):
    """the middle of a break: a still screen with the Sabri float loop on top, the timer once a second (all in ffmpeg)"""
    loop = idle_loop(sim, False)
    blank = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    w, h = SAB; x, y = SX + SAB_XY[0], SY + SAB_XY[1]
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-i', loop,
                          '-stream_loop', '-1', '-ss', f'{(start_frame % 576) / FPS:.4f}', '-i', str(A / 'sabri_float.mp4'),
                          '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', '1', '-i', '-',
                          '-filter_complex', f'[1:v]setpts=PTS-STARTPTS,format=rgb24,split[a][b];[a]crop={w}:{h}:0:0[c];[b]crop={w}:{h}:{w}:0,format=gray[m];[c][m]alphamerge[s];'
                          f'[0:v][s]overlay={x}:{y}:shortest=0[bg];[2:v]fps={FPS}[t];[bg][t]overlay=0:0:eof_action=repeat,format=yuv420p',
                          '-t', str(secs), *rp.ENC, out], stdin=subprocess.PIPE)
    for s in range(int(secs) + 1):
        lab, tm, st = lcd_fn(s); im, mk = lcd_strip(lab, tm, st)
        o = blank.copy(); o.paste(im, (LX, LY), mk)
        p.stdin.write(o.tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit(f'ffmpeg failed for {out}')
    os.remove(loop)


# ---------- the story of one focus round ----------
def plan_round(F, rnd):
    """press times (whole seconds) and whether each try should land. Near misses all through,
    and the last ring lands about a minute before the round ends."""
    n_ok, n_miss = 10, 6
    start, end = 30, F - 150
    if end - start < 120:                            # short test rounds: fewer, closer tries
        n_miss = 1; gap = max(16, (end - start) // (n_ok + n_miss))
    tries = n_ok + n_miss
    gap = (end - start) / max(1, tries - 1)
    times = [int(start + i * gap + rnd.uniform(-gap * .25, gap * .25)) if 0 < i < tries - 1 else int(start + i * gap) for i in range(tries)]
    for i in range(1, tries):                        # keep at least 16 s between tries
        times[i] = max(times[i], times[i - 1] + 16)
    # misses spread out (never two in a row), then a near miss and the last ring at the end
    kinds = [True] * tries; kinds[-2] = False
    spots = list(range(1, tries - 3)); rnd.shuffle(spots); used = []
    for i in spots:
        if len(used) >= n_miss - 1:
            break
        if all(abs(i - j) > 1 for j in used):
            used.append(i); kinds[i] = False
    return list(zip(times, kinds))


def press_amt(dt):
    if dt < 0: return 0
    if dt < .15: return dt / .15
    if dt < .75: return 1
    if dt < 1.05: return 1 - (dt - .75) / .3
    return 0


def busy_piece(out, sim, rnd, t0, lcd_fn, side, target, events, both=False, over=None, sabri=True, max_secs=24, min_secs=12):
    """a button press and what follows, frame by frame, until everything rests (whole seconds)"""
    w = Writer(out); dt = 1 / (FPS * 2); f = 0; t = 0.0
    if target is not None:
        sim.target = dict(target, t0=sim.t)
    landed0 = sim.landed()
    while True:
        for _ in range(2):
            amt = press_amt(t)
            sim.press = [amt, amt] if both else ([amt, 0] if side == 0 else [0, amt])
            sim.step(dt); t += dt
        lab, tm, st = lcd_fn(int(t))
        scr = screen(sim, sabri, (lambda im, t=t: over(im, t)) if over else None, t)
        w.key = None; w.put(f, lambda: compose(scr, lab, tm, st, tuple(sim.press))); f += 1
        if f % FPS == 0:
            secs = f // FPS
            if secs % int(IDLE) == 0 and ((secs >= min_secs and sim.asleep()) or secs >= max_secs):
                break
    sim.settle(); sim.target = None
    for e in sim.events:
        if e[1] == 'land' and e[0] >= sim.t - t:
            events.append((t0 + e[0] - (sim.t - t), 'ringland'))
    sim.events = []
    w.close()
    return f // FPS, sim.landed() - landed0


def use_theme(look):
    global TH, _base
    TH = THEMES.get(look, THEMES['rings-space']); _base = None; _tops.clear(); _cards.clear(); globals()['_sab'] = None
    S.COLS[:] = TH['rings']


def render(a, out):
    use_theme(a.look)
    rounds = a.rounds or 3
    last_break = not getattr(a, 'no_last_break', False)
    rnd = random.Random(f'rings-{a.focus}-{a.brk}-{rounds}-{os.environ.get("GITHUB_RUN_ID", "")}')
    F, B = a.focus * 60, a.brk * 60
    total_min = rounds * (a.focus + a.brk) - (0 if last_break else a.brk)
    hours = {60: '1 HOUR', 90: '1.5 HOURS', 120: '2 HOURS', 150: '2.5 HOURS', 180: '3 HOURS', 240: '4 HOURS'}.get(total_min, f'{total_min} MINUTES')
    affirm = sp.AFFIRM[:]; rnd.shuffle(affirm); tips = sp.TIPS[:]; rnd.shuffle(tips)
    sim = S.Sim(10, 3)
    for _ in range(int(4 * FPS * 2)):                 # let the rings settle on the floor first
        sim.step(1 / (FPS * 2))
    sim.settle(); sim.events = []
    if a.stills:
        return stills(a, out, sim, hours)
    os.environ['PROGRESS_TOTAL'] = str(rounds * F)
    seq, dur, events, segs = [], {}, [], []
    T = [0.0]
    n = [0]

    def add(secs, phase, kind='p'):
        name = f'{kind}{n[0]:03d}'; n[0] += 1
        seq.append(name); dur[name] = secs; segs.append((T[0], T[0] + secs, phase)); T[0] += secs
        return str(out / f'{name}.mp4')

    def typed_box(lines, start=1.0):
        return lambda im, t: with_box(im, lines, max(0, t - start))

    def blips(t0, lines, start=1.0, cps=16):
        for k in range(sum(len(x) for x, _ in lines)):
            events.append((t0 + start + k / cps, 'sblip'))

    # --- opening: the toy, the rings resting, a box types the mission
    intro = 12
    l0 = [('SPACE RINGS', (255, 214, 107)), (f'MISSION: {hours} OF FOCUS', (240, 236, 224)), ('* LAND ALL 10 RINGS *', (111, 211, 230))]
    blips(T[0], l0, 1.0)
    path = add(intro, 'break', 'i')
    w = Writer(path)
    for f in range(intro * FPS):
        t = f / FPS
        scr = screen(sim, True, lambda im, t=t: with_box(im, l0, max(0, t - 1.0)) if t < intro - 1.0 else im, t)
        w.key = None; w.put(f, lambda: compose(scr, 'READY', gr.mmss(F), f'1/{rounds}'))
    w.close()

    for r in range(1, rounds + 1):
        rp.progress(f'Round {r} of {rounds}', 3 + 90 * (r - 1) / rounds)
        stage = f'{r}/{rounds}'
        events.append((T[0], 'power'))
        t_round = T[0]; cur = 0
        lcd = lambda base: (lambda s, base=base: ('FOCUS', gr.mmss(max(0, F - base - s)), stage))
        plan = plan_round(F, rnd); extra = 0
        k = 0
        while k < len(plan) or (sim.landed() < 10 and cur < F - 40):
            if k < len(plan):
                at, ok = plan[k]
                if sum(1 for _, o in plan[k:] if o) < 10 - sim.landed():
                    ok = True                          # a try that should have landed didn't: catch up
            else:
                at, ok = cur + 8, True; extra += 1
            k += 1
            left = 10 - sim.landed()
            if left == 0:
                break
            if ok is False and left == 1 and k >= len(plan) - 1:
                pass                                   # the last near miss before the last ring
            at = max(at, cur)
            at = cur + int(math.ceil((at - cur) / IDLE) * IDLE)
            if at > F - 30:
                break
            if at > cur:
                idle_piece(add(at - cur, 'focus'), at - cur, sim, True, lcd(cur)); cur = at
            side = rnd.randrange(2) if left > 1 else (k % 2)
            pole = side if rnd.random() < .7 else 1 - side
            off = 0 if ok else rnd.choice([-1, 1]) * rnd.uniform(26, 32)
            last = (left == 1 and ok)
            events.append((t_round + cur, 'bubL' if side == 0 else 'bubR'))
            over = None
            path = add(1, 'focus', 'b')                # length fixed after rendering
            secs, landed = busy_piece(path, sim, rnd, t_round + cur, lcd(cur), side,
                                      dict(ring=pick(sim, side), pole=pole, off=off, ok=ok, lift=2.6), events)
            dur[seq[-1]] = secs; segs[-1] = (segs[-1][0], segs[-1][0] + secs, 'focus'); T[0] = segs[-1][1]; cur += secs
            if os.environ.get('RINGS_DEBUG'): print(f'round {r} at {cur - secs:5d}s side {side} pole {pole} ok {ok} landed {landed} now {sim.landed()} secs {secs}')
            if sim.landed() == 10:
                events.append((t_round + cur, 'allin'))
                hold = min(6, F - cur)
                if hold > 0:
                    lines = [('ALL RINGS IN!', (255, 214, 107)), (f'ROUND {r} DONE', (240, 236, 224)), ('* NICE AND STEADY *', (111, 211, 230))]
                    w = Writer(add(hold, 'focus'))
                    for f in range(hold * FPS):
                        t = f / FPS
                        scr = screen(sim, True, lambda im, t=t: with_box(im, lines, t * 3), t)
                        lab, tm, st = lcd(cur)(int(t))
                        w.key = None; w.put(f, lambda: compose(scr, lab, tm, st))
                    w.close(); cur += hold
                break
        if cur < F:
            idle_piece(add(F - cur, 'focus'), F - cur, sim, True, lcd(cur)); cur = F
        rp.PROG['done'] = r * F
        if r == rounds and not last_break:
            break
        # --- the break: the bubble reset, Sabri floats in, a box, GET READY
        nxt = r + 1 if r < rounds else None
        events.append((T[0], 'clear')); events.append((T[0], 'bubL')); events.append((T[0], 'bubR'))
        lcdb = lambda base: (lambda s, base=base: ('BREAK', gr.mmss(max(0, B - base - s)), stage))
        sim.release_all(rnd)
        path = add(1, 'break', 'b')
        secs, _ = busy_piece(path, sim, rnd, T[0] - 1, lcdb(0), 0, None, events, both=True, max_secs=12, min_secs=12)
        dur[seq[-1]] = secs; segs[-1] = (segs[-1][0], segs[-1][0] + secs, 'break'); T[0] = segs[-1][1]; bt = secs
        aff = affirm[(r - 1) % len(affirm)]; tip = tips[(r - 1) % len(tips)]
        l1 = [(aff[0], (240, 236, 224)), (aff[1], (240, 236, 224)), (f'* {tip.upper()} *', (111, 211, 230))]
        tail = ('GET READY', f'ROUND {nxt}') if nxt else ('ALL ROUNDS', 'DONE!')
        l2 = [(tail[0], (240, 236, 224)), (tail[1], (240, 236, 224)), ('* YOU ARE DOING GREAT *' if nxt else '* BE PROUD OF TODAY *', (111, 211, 230))]
        a_len = min(60, (B - bt) // 3); z_len = min(30, (B - bt) // 4); mid = B - bt - a_len - z_len
        blips(T[0], l1, 3.0)
        w = Writer(add(a_len, 'break')); fr = 0
        for sab in sabri_frames(0, a_len * FPS):
            t = fr / FPS; al = min(1, t / 3)
            scr = screen(sim, False, lambda im, t=t, sab=sab, al=al: with_box(with_sabri(im, sab, al), l1, max(0, t - 3.0)) if t > 3 else with_sabri(im, sab, al), t)
            lab, tm, st = lcdb(bt)(int(t)); w.key = None; w.put(fr, lambda: compose(scr, lab, tm, st)); fr += 1
        w.close(); start = a_len * FPS
        if mid > 0:
            sabri_long_piece(add(mid, 'break'), mid, sim, start, lcdb(bt + a_len)); start += mid * FPS
        blips(T[0], l2, 1.0)
        w = Writer(add(z_len, 'break')); fr = 0
        for sab in sabri_frames(start, z_len * FPS):
            t = fr / FPS; al = min(1, max(0, (z_len - 1 - t) / 3))
            scr = screen(sim, al < .5, lambda im, t=t, sab=sab, al=al: with_box(with_sabri(im, sab, al), l2, max(0, t - 1.0)), t)
            lab, tm, st = lcdb(bt + a_len + mid)(int(t)); w.key = None; w.put(fr, lambda: compose(scr, lab, tm, st)); fr += 1
        w.close()

    # --- the end
    end = 12; l3 = [('MISSION COMPLETE!', (255, 214, 107)), (f'{hours.lower()}. be proud of today.', (240, 236, 224)), ('* SEE YOU NEXT TIME *', (111, 211, 230))]
    events.append((T[0] + .5, 'done')); blips(T[0], l3, 1.0)
    w = Writer(add(end, 'break', 'e'))
    for f in range(end * FPS):
        t = f / FPS; fade = min(1, (end - t) / 2)
        scr = screen(sim, True, lambda im, t=t: with_box(im, l3, max(0, t - 1.0)), t)
        img = compose(scr, 'DONE', '00:00', f'{rounds}/{rounds}')
        if fade < 1:
            img = Image.eval(img, lambda v, fade=fade: int(v * fade))
        w.key = None; w.put(f, lambda: img)
    w.close()

    mix = {'focus': [{'s': 'space', 'lvl': 'full', 'move': 'steady'}], 'break': [{'s': 'space', 'lvl': 'medium', 'move': 'steady'}]}
    (out / 'pieces.json').write_text(json.dumps({
        'look': a.look, 'fullday': True, 'intro_mode': 'card', 'sequence': seq, 'durations': dur,
        'segments': segs, 'events': [(round(x, 3), k) for x, k in sorted(events)], 'mix': mix}, indent=1))
    print('done:', out, f'({T[0] / 3600:.2f} h)')


def pick(sim, side):
    free = [r for r in sim.rings if r.caught is None]
    jx = 70 if side == 0 else SW - 70
    return min(free, key=lambda r: abs(r.x - jx) + (S.FLOOR - r.y))


def stills(a, out, sim, hours):
    compose(screen(sim, True), 'FOCUS', gr.mmss(a.focus * 37), '1/3').save(out / 'focus.jpg', quality=88)
    print('done:', out)
