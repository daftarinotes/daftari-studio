"""Short: start messy, the notebook version (1080x1920). Same story and narrator as short_messy.py, drawn on a
page of graph paper: an ink line plotted week by week with a round Sabri sticker hopping along it, a highlighter
trend, START / NOW in handwriting, sticky notes for reading / training / running, a watercolour hill, sticky-note
stairs for the little pieces, and the real Sabri in a taped polaroid (studying, then tea when she looks back).
Run: python studio/short_paper.py out.mp4 [stills t1,t2,...]"""
import sys, math, random, subprocess, tempfile, wave
from pathlib import Path
import numpy as np
import cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import short_messy as M

W, H, FPS = 1080, 1920, 24
HERE = Path(__file__).resolve().parent
HAND = str(HERE / 'assets/fonts/DfHand.ttf')
def FH(s): return ImageFont.truetype(HAND, s)
THEMES = {
    # name: page colour, grid kind and colour, ink, highlighter/accent, hill, note colours, note ink, tapes, soft text
    'notebook':  dict(paper=(250, 245, 234), grid='lines', gridc=(196, 214, 226), ink=(38, 52, 92), accent=(214, 112, 84), hill=(126, 166, 128),
                      notes=[(240, 200, 90), (244, 170, 170), (170, 214, 190), (190, 200, 240)], nink=(38, 52, 92), tapes=[(240, 180, 170), (170, 214, 190)],
                      soft=(110, 110, 120), margin=True),
    'periwinkle': dict(paper=(196, 202, 248), grid='dots', gridc=(236, 238, 255), ink=(44, 40, 110), accent=(255, 150, 120), hill=(150, 120, 220),
                      notes=[(255, 236, 150), (255, 196, 214), (196, 240, 220), (255, 255, 255)], nink=(44, 40, 110), tapes=[(255, 196, 214), (255, 236, 150)],
                      soft=(80, 76, 150), margin=False),
    'azure':     dict(paper=(16, 150, 235), grid='none', gridc=(255, 255, 255), ink=(255, 255, 255), accent=(255, 224, 60), hill=(255, 255, 255),
                      notes=[(255, 224, 60), (255, 120, 150), (120, 255, 190), (255, 170, 60)], nink=(10, 40, 90), tapes=[(255, 224, 60), (255, 120, 150)],
                      soft=(210, 240, 255), margin=False),
    'nature':    dict(paper=(236, 240, 222), grid='none', gridc=(200, 214, 180), ink=(70, 52, 34), accent=(232, 150, 60), hill=(110, 160, 80),
                      notes=[(222, 196, 150), (246, 214, 160), (200, 222, 170), (240, 230, 200)], nink=(70, 52, 34), tapes=[(200, 222, 170), (222, 196, 150)],
                      soft=(110, 120, 90), margin=False),
}
TH = THEMES['notebook']
PAPER, GRID, INK, TERRA, SAGE = TH['paper'], TH['gridc'], TH['ink'], TH['accent'], TH['hill']
WEEKS, T, LINES, DUR, END = M.WEEKS, M.T, M.LINES, M.DUR, M.END
T_PLAY, HOP, HOPS, T_SAD, T_ZOOM, T_ZOOMED = M.T_PLAY, M.HOP, M.HOPS, M.T_SAD, M.T_ZOOM, M.T_ZOOMED
ACTS, T_ACT, T_HILL, T_LOOK, T_SMALL, PIECE_AT, T_END, LEN = M.ACTS, M.T_ACT, M.T_HILL, M.T_LOOK, M.T_SMALL, M.PIECE_AT, M.T_END, M.LEN
TREND = M.TREND
GX0, GX1, GY1 = 110, 990, 1380                          # the graph on the page (baseline GY1)
POL = (700, 1490, 300)                                  # the polaroid: x, y, picture size
rnd = random.Random(7)
JIT = [(rnd.uniform(-4, 4), rnd.uniform(-4, 4)) for _ in range(52)]


def ease(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)


def to_img(surf):
    a = np.frombuffer(bytes(surf.get_data()), np.uint8).reshape(surf.get_height(), surf.get_width(), 4).astype(np.float32)
    al = a[..., 3:4]; rgb = np.where(al > 0, a[..., [2, 1, 0]] * 255 / np.maximum(al, 1), 0)
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), al], -1).astype(np.uint8), 'RGBA')


def rgb(c, a=1.): return (c[0] / 255, c[1] / 255, c[2] / 255, a)


# ---------- the page (made once) ----------
def page():
    im = Image.new('RGB', (W, H), PAPER); d = ImageDraw.Draw(im)
    if TH['grid'] == 'lines':
        for x in range(30, W, 45): d.line((x, 0, x, H), fill=GRID, width=1)
        for y in range(30, H, 45): d.line((0, y, W, y), fill=GRID, width=1)
    elif TH['grid'] == 'dots':
        for x in range(30, W, 45):
            for y in range(30, H, 45): d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=GRID)
    if TH.get('margin'): d.line((80, 0, 80, H), fill=(232, 160, 160), width=3)
    r = random.Random(11)
    if THEME == 'azure':                                   # soft bubbles
        for _ in range(26):
            x, y, rr = r.uniform(0, W), r.uniform(0, H), r.uniform(20, 90)
            d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=(120, 200, 255), width=4)
    if THEME == 'nature':                                  # a soft sky, a sun and leaves around the edges
        top = Image.new('RGB', (W, 700), (200, 228, 240)); m = Image.linear_gradient('L').resize((W, 700)).point(lambda v: 255 - v)
        im.paste(top, (0, 0), m); d = ImageDraw.Draw(im)
        d.ellipse((W - 250, 360, W - 110, 500), fill=(250, 214, 120))
        leaf = Image.open(HERE / 'assets/stickers/st_leaf.png').convert('RGBA')
        for _ in range(9):
            l = leaf.resize((r.randint(60, 110),) * 2).rotate(r.uniform(0, 360), expand=True)
            x = r.choice([r.uniform(-20, 60), r.uniform(W - 120, W - 30)]); y = r.uniform(500, H - 200)
            im.paste(l, (int(x), int(y)), l)
    try:
        gr = Image.open(HERE / 'assets/grain.png').convert('L').resize((W, H))
        dark = tuple(max(0, c - 14) for c in PAPER)
        im = Image.composite(im, Image.new('RGB', (W, H), dark), gr.point(lambda v: 255 - v // 6))
    except Exception: pass
    d = ImageDraw.Draw(im)
    d.text((W - 40, H - 40), 'Daftari Notes', font=FH(34), fill=TH['soft'], anchor='rs')
    return im.convert('RGBA')


def tape(im, x, y, w, ang, col=(240, 200, 90)):
    t = Image.new('RGBA', (w, 54), col + (170,)); d = ImageDraw.Draw(t)
    for k in range(0, w, 18): d.line((k, 0, k + 10, 54), fill=(255, 255, 255, 50), width=4)
    t = t.rotate(ang, expand=True, resample=Image.BICUBIC); im.alpha_composite(t, (int(x - t.width / 2), int(y - t.height / 2)))


# ---------- Sabri: the round sticker and the polaroid clips ----------
def sticker():
    fr = Image.open(sys_frame('hedgehog-transparent', 2)).convert('RGBA'); cx, cy, r = 556, 232, 196
    c = fr.crop((cx - r, cy - r, cx + r, cy + r)); bg = Image.new('RGBA', c.size, (252, 244, 228, 255)); bg.alpha_composite(c)
    m = Image.new('L', c.size, 0); ImageDraw.Draw(m).ellipse((0, 0, 2 * r - 1, 2 * r - 1), fill=255); bg.putalpha(m)
    out = Image.new('RGBA', (2 * r + 28, 2 * r + 28), (0, 0, 0, 0)); d = ImageDraw.Draw(out)
    d.ellipse((4, 8, 2 * r + 24, 2 * r + 28), fill=(0, 0, 0, 50)); d.ellipse((0, 0, 2 * r + 20, 2 * r + 20), fill=(255, 255, 255, 255))
    out.alpha_composite(bg, (10, 10)); return out


def sys_frame(name, at):
    p = Path(tempfile.gettempdir()) / f'{name}_{at}.png'
    if not p.exists():
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-c:v', 'libvpx-vp9', '-ss', str(at), '-i', str(HERE / f'assets/hog/{name}.webm'), '-frames:v', '1', str(p)])
    return p


def clip_frames(name, n, size):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-c:v', 'libvpx-vp9', '-i', str(HERE / f'assets/hog/{name}.webm'),
                          '-vf', f'fps={FPS},scale={size}:{size}', '-frames:v', str(n), '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], stdout=subprocess.PIPE)
    out = []
    while True:
        b = p.stdout.read(size * size * 4)
        if len(b) < size * size * 4: break
        out.append(Image.frombytes('RGBA', (size, size), b))
    return out


# ---------- the camera ----------
def view(t):
    z = ease((t - T_ZOOM) / (T_ZOOMED - T_ZOOM)) if t > T_ZOOM else 0.
    pw = 150 + (16.4 - 150) * z                          # pixels per week
    lu = 200 - 80 * z                                    # pixels per level
    k = sabri_k(min(t, T_ZOOM))
    left = min(GX0 + 60, GX0 + 600 - (k + .5) * pw)           # keep the last few weeks in view
    left = left * (1 - z) + (GX0 + 20) * z
    return z, pw, lu, left


def sabri_k(t):
    u = (t - T_PLAY) / HOP
    return max(0., min(HOPS - 1., u))


def pt(i, pw, lu, left, z):
    j = JIT[i]; s = 1 - z * .6
    return left + (i + .5) * pw + j[0] * s, GY1 - WEEKS[i] * lu + j[1] * s


def graph(cr, t, alpha=1.):
    z, pw, lu, left = view(t)
    if t < T_ZOOM:
        u = max(0., (min(t, T_SAD) - T_PLAY) / HOP); k = int(min(HOPS - 1, u)); f = u - k if u < HOPS - 1 else 0
        shown_f = k + 1 + ease((f - .4) / .6)
    else: shown_f = HOPS + (52 - HOPS) * ease((t - T_ZOOM) / 2.2)
    shown_f = max(1., min(52., shown_f)); n = int(shown_f)
    # axes, drawn by hand
    cr.set_source_rgba(*rgb(INK, .8 * alpha)); cr.set_line_width(4)
    cr.move_to(GX0 - 10, GY1 + 6); cr.curve_to(400, GY1 + 2, 700, GY1 + 9, GX1 + 10, GY1 + 4); cr.stroke()
    cr.move_to(GX0, GY1 + 14); cr.curve_to(GX0 - 4, 1100, GX0 + 3, 800, GX0 - 2, 560); cr.stroke()
    hill = ease((t - T_HILL) / 1.0) if t > T_HILL else 0.
    if hill > 0:                                         # a watercolour hill under the trend
        cr.move_to(left + .5 * pw, GY1)
        for i in range(52): cr.line_to(left + (i + .5) * pw, GY1 - TREND[i] * lu - 8)
        cr.line_to(left + 51.5 * pw, GY1); cr.close_path(); cr.set_source_rgba(*rgb(SAGE, (.7 if THEME == 'nature' else .4) * hill * alpha)); cr.fill()
        if THEME == 'nature':                            # grass tufts and little flowers along the hill
            rr = random.Random(2)
            for i in range(0, 52, 2):
                x = left + (i + .5) * pw; y = GY1 - TREND[i] * lu - 8
                cr.set_source_rgba(.3, .5, .2, hill * alpha); cr.set_line_width(3)
                for dx in (-6, 0, 6): cr.move_to(x + dx, y + 4); cr.line_to(x + dx * 1.6, y - 14 - rr.uniform(0, 8)); cr.stroke()
                if i % 6 == 0:
                    cr.arc(x + 10, y - 20, 7, 0, 7); cr.set_source_rgba(1, .85, .9, hill * alpha); cr.fill()
                    cr.arc(x + 10, y - 20, 3, 0, 7); cr.set_source_rgba(.95, .75, .2, hill * alpha); cr.fill()
    cr.save(); cr.rectangle(GX0 + 4, 300, W, GY1 - 300 + 40); cr.clip()
    pts = [pt(i, pw, lu, left, z) for i in range(n)]
    f = shown_f - n
    if n < 52 and f > 0:
        a, b = pt(n - 1, pw, lu, left, z), pt(n, pw, lu, left, z); pts.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
    cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_source_rgba(*rgb(INK, alpha)); cr.set_line_width(8 - 4 * z)
    cr.move_to(*pts[0])
    for p in pts[1:]: cr.line_to(*p)
    cr.stroke()
    for p in pts[:n]:
        cr.arc(p[0], p[1], 9 - 6 * z, 0, 7); cr.set_source_rgba(*rgb(INK, alpha)); cr.fill()
    if t > T[5] - .2:                                    # the highlighter trend
        a = ease((t - T[5] + .2) / 1.6); m = max(2, int(52 * a))
        cr.set_source_rgba(*rgb(TERRA, .5 * alpha)); cr.set_line_width(26)
        cr.move_to(left + .5 * pw, GY1 - TREND[0] * lu - 8)
        for i in range(1, m): cr.line_to(left + (i + .5) * pw, GY1 - TREND[i] * lu - 8)
        cr.stroke()
    cr.restore()
    return z, pw, lu, left


def marks(im, t, z, pw, lu, left, alpha=1.):
    """START circled, a dashed pencil line, and an arrow up to NOW"""
    if t < T[5] + .9: return
    a = ease((t - T[5] - .9) / .8) * alpha
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
    x0, y0 = left + .5 * pw, GY1 - TREND[0] * lu - 8; x1, y1 = left + 51.5 * pw, GY1 - TREND[-1] * lu - 8
    cr.set_source_rgba(*rgb(INK, a)); cr.set_line_width(4)
    cr.save(); cr.translate(x0, y0); cr.scale(1.3, 1); cr.arc(0, 0, 30, .3, 6.5); cr.restore(); cr.stroke()
    cr.set_dash([14, 12]); cr.move_to(x0 + 40, y0); cr.line_to(x0 + 40 + (x1 + 30 - x0 - 40) * ease((t - T[5] - .9) / 1.0), y0); cr.stroke(); cr.set_dash([])
    b = ease((t - T[5] - 1.8) / .7)
    if b > 0:
        ya = y0 + (y1 - y0) * b; cr.set_source_rgba(*rgb(TERRA, alpha)); cr.set_line_width(7)
        cr.move_to(x1 + 30, y0); cr.line_to(x1 + 30, ya); cr.stroke()
        cr.move_to(x1 + 14, ya + 22); cr.line_to(x1 + 30, ya); cr.line_to(x1 + 46, ya + 22); cr.stroke()
    over = to_img(surf); im.alpha_composite(over); d = ImageDraw.Draw(im)
    d.text((x0 - 30, y0 + 40), 'start', font=FH(54), fill=INK + (int(255 * a),))
    if b > .95: d.text((x1 - 40, y1 - 100), 'now', font=FH(60), fill=TERRA + (int(255 * alpha),))


# ---------- sticky notes and doodles ----------
def doodle(cr, kind, cx, cy, s=1.):
    cr.set_source_rgba(*rgb(TH['nink'])); cr.set_line_width(5); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    if kind == 'read':
        for sg in (-1, 1):
            cr.move_to(cx, cy - 30 * s); cr.curve_to(cx + sg * 30 * s, cy - 42 * s, cx + sg * 55 * s, cy - 36 * s, cx + sg * 62 * s, cy - 30 * s)
            cr.line_to(cx + sg * 62 * s, cy + 30 * s); cr.curve_to(cx + sg * 40 * s, cy + 22 * s, cx + sg * 20 * s, cy + 26 * s, cx, cy + 34 * s); cr.stroke()
        cr.move_to(cx, cy - 30 * s); cr.line_to(cx, cy + 34 * s); cr.stroke()
    elif kind == 'lift':
        cr.move_to(cx - 60 * s, cy); cr.line_to(cx + 60 * s, cy); cr.stroke()
        for sg in (-1, 1):
            cr.rectangle(cx + sg * 52 * s - 9 * s, cy - 26 * s, 18 * s, 52 * s); cr.stroke()
            cr.rectangle(cx + sg * 72 * s - 6 * s, cy - 16 * s, 12 * s, 32 * s); cr.stroke()
    elif kind == 'run':
        cr.move_to(cx - 55 * s, cy - 10 * s); cr.curve_to(cx - 50 * s, cy - 40 * s, cx - 20 * s, cy - 40 * s, cx - 10 * s, cy - 12 * s)
        cr.curve_to(cx + 20 * s, cy - 6 * s, cx + 60 * s, cy - 4 * s, cx + 62 * s, cy + 14 * s); cr.line_to(cx - 58 * s, cy + 16 * s); cr.close_path(); cr.stroke()
        cr.move_to(cx - 58 * s, cy + 26 * s); cr.line_to(cx + 62 * s, cy + 26 * s); cr.stroke()
        for k in range(3): cr.move_to(cx - 110 * s, cy - 20 * s + k * 18 * s); cr.line_to(cx - 80 * s, cy - 20 * s + k * 18 * s); cr.stroke()


def note_img(w, h, col, kind=None, text=None, sub=None, size=54):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w + 30, h + 30); cr = cairo.Context(surf)
    cr.rectangle(14, 18, w, h); cr.set_source_rgba(0, 0, 0, .16); cr.fill()
    cr.rectangle(6, 6, w, h); cr.set_source_rgba(*rgb(col)); cr.fill()
    cr.rectangle(6, 6, w, 26); cr.set_source_rgba(0, 0, 0, .05); cr.fill()
    if kind: doodle(cr, kind, 6 + w / 2, 6 + h * .36, w / 300)
    im = to_img(surf); d = ImageDraw.Draw(im)
    if text: d.text((6 + w / 2, 6 + (h * .72 if kind else h * .5)), text, font=FH(size), fill=TH['nink'], anchor='mm')
    if sub: d.text((6 + w / 2, 6 + h * .88), sub, font=FH(size - 14), fill=TH['nink'], anchor='mm')
    return im


def make_notes():
    global NOTES, PIECE_NOTES
    c = TH['notes']
    NOTES = {'read': note_img(300, 300, c[0], 'read', 'times you read', 'a week', 44),
             'lift': note_img(300, 300, c[1], 'lift', 'times you train', 'a week', 44),
             'run': note_img(300, 300, c[2], 'run', 'times you run', 'a week', 44)}
    PIECE_NOTES = [note_img(230, 130, col, None, s_.replace('+ ', ''), None, 44) for col, s_ in zip(c, M.PIECES)]
NOTE_AT = {'read': (240, 760, -6), 'lift': (540, 840, 4), 'run': (840, 760, -3)}


def put_rot(im, src, cx, cy, ang, s=1., alpha=1.):
    if s != 1: src = src.resize((max(1, int(src.width * s)), max(1, int(src.height * s))), Image.LANCZOS)
    r = src.rotate(ang, expand=True, resample=Image.BICUBIC)
    if alpha < 1: r.putalpha(r.getchannel('A').point(lambda v: int(v * alpha)))
    im.alpha_composite(r, (int(cx - r.width / 2), int(cy - r.height / 2)))


def wrap(s, n=24):
    out, cur = [], ''
    for w_ in s.split():
        if len(cur) + len(w_) + 1 > n and cur: out.append(cur); cur = w_
        else: cur = (cur + ' ' + w_).strip()
    return out + [cur]


def subtitle(im, t):
    d = ImageDraw.Draw(im)
    for i in range(len(LINES)):
        if i == 17: continue
        stop = min(END(i) + .5, T[i + 1] - .05) if i + 1 < len(T) else END(i) + .5
        if T[i] - .05 <= t < stop:
            words = LINES[i].split(); shown = min(len(words), 1 + int((t - T[i]) / max(.1, DUR[i]) * len(words)))
            a = ease((stop - t) / .2)
            ls = wrap(' '.join(words[:shown])); full = wrap(LINES[i])
            for j, l in enumerate(ls):
                d.text((W / 2, 230 + j * 92 - (len(full) - 1) * 40), l, font=FH(84), fill=INK + (int(255 * a),), anchor='mm')


def end_card(im, t):
    lt = t - T_END; d = ImageDraw.Draw(im)
    a = ease(lt / .4)
    d.text((W / 2, 560), 'start messy.', font=FH(150), fill=INK + (int(255 * a),), anchor='mm')
    if lt > .3:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf); u = ease((lt - .3) / .8)
        cr.set_source_rgba(*rgb(TERRA)); cr.set_line_width(12); cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.move_to(170, 650)
        for k in range(1, int(40 * u) + 1):
            x = 170 + k * 18; cr.line_to(x, 650 + 10 * math.sin(k * 1.3) + (k % 7 == 0) * 14)
        cr.stroke(); im.alpha_composite(to_img(surf))
    if lt > 1.4: d.text((W / 2, 760), 'it smooths out over time.', font=FH(70), fill=INK, anchor='mm')
    if lt > 3.0: d.text((W / 2, 930), 'save this for 2027', font=FH(70), fill=TERRA, anchor='mm')
    if lt > 3.4: d.text((W / 2, 1020), 'what\u2019s your ONE goal?', font=FH(70), fill=TERRA, anchor='mm')
    if lt > 4.0: d.text((W / 2, 1160), '3 hour study with me on my channel', font=FH(52), fill=TH['soft'], anchor='mm')


# ---------- one frame ----------
class Art:
    def __init__(self):
        make_notes()
        self.page = page(); self.stk = sticker()
        n = int(LEN * FPS) + 2; sz = POL[2]
        self.desk = clip_frames('hedgehog-transparent', n, sz); self.sofa = clip_frames('break', n, sz)


def polaroid(im, art, t, i):
    x, y, sz = POL
    pol = Image.new('RGBA', (sz + 40, sz + 110), (255, 255, 255, 255))
    inner = Image.new('RGBA', (sz, sz), (238, 228, 208, 255))
    clip = (art.sofa if T_LOOK <= t < T_SMALL + 2 else art.desk)
    inner.alpha_composite(clip[i % len(clip)]); pol.alpha_composite(inner, (20, 20))
    d = ImageDraw.Draw(pol); d.text((pol.width / 2, sz + 62), 'me, studying' if not (T_LOOK <= t < T_SMALL + 2) else 'me, looking back', font=FH(40), fill=INK, anchor='mm')
    sh = Image.new('RGBA', (pol.width + 30, pol.height + 30), (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle((18, 22, pol.width + 12, pol.height + 16), fill=(0, 0, 0, 60))
    sh = sh.filter(ImageFilter.GaussianBlur(8)); sh.alpha_composite(pol, (6, 6))
    r = sh.rotate(4, expand=True, resample=Image.BICUBIC); im.alpha_composite(r, (x - 40, y - 20))
    tape(im, x + pol.width / 2 + 10, y + 4, 170, -8, TH['tapes'][1])


def sabri_on_graph(im, art, t, z, pw, lu, left):
    if t < T_ZOOM + .4:
        u = (t - T_PLAY) / HOP; k = int(max(0, min(HOPS - 1, u))); f = u - k if u < HOPS - 1 else 0
        a = pt(k, pw, lu, left, z); b = pt(min(51, k + 1), pw, lu, left, z)
        j = ease((f - .4) / .6) if f > .4 and t < T_SAD else 0
        x = a[0] + (b[0] - a[0]) * j; y = a[1] + (b[1] - a[1]) * j - math.sin(j * math.pi) * 70
        s = (.42 - .25 * z); ang = -8 * math.sin(j * math.pi)
        if T_SAD <= t < T_ZOOM: ang = 18 * ease((t - T_SAD) / .4); y += 10
        put_rot(im, art.stk, x, y - 95 * s / .42, ang, s)
    elif T_HILL + .6 < t < T_SMALL:
        u = ease((t - T_HILL - .6) / max(1, T_LOOK - T_HILL - 1.0)); i = min(51., u * 51.); i0 = int(i); fr = i - i0
        ht = TREND[i0] * (1 - fr) + TREND[min(51, i0 + 1)] * fr
        x = left + (i + .5) * pw; y = GY1 - ht * lu - 8
        bob = abs(math.sin(t * 8)) * 10 if u < 1 else 0
        put_rot(im, art.stk, x, y - 60 - bob, 6 * math.sin(t * 8) if u < 1 else 0, .26)


def frame(art, t, i):
    im = art.page.copy()
    # the graph fades out for the little pieces
    ga = 1. if t < T_SMALL else 1 - ease((t - T_SMALL) / .6)
    z = pw = lu = left = None
    if ga > 0 and t < T_END:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
        z, pw, lu, left = graph(cr, t, ga); im.alpha_composite(to_img(surf))
        marks(im, t, z, pw, lu, left, ga)
        d = ImageDraw.Draw(im)
        d.text((GX0 + 18, 520), 'times a week', font=FH(46), fill=INK + (int(200 * ga),))
        d.text((GX0 + 18, GY1 + 24), 'weeks', font=FH(46), fill=INK + (int(200 * ga),)); d.line((GX0 + 150, GY1 + 52, GX0 + 220, GY1 + 52), fill=INK + (int(200 * ga),), width=4); d.line((GX0 + 205, GY1 + 40, GX0 + 222, GY1 + 52, GX0 + 205, GY1 + 64), fill=INK + (int(200 * ga),), width=4)
        sabri_on_graph(im, art, t, z, pw, lu, left)
    # sticky notes: reading, training, running
    if T_ACT - .1 <= t < T_HILL + .6:
        for kind, at in ACTS:
            if t < at: continue
            u = ease((t - at) / .25); out = ease((t - T_HILL) / .5) if t > T_HILL else 0
            cx, cy, ang = NOTE_AT[kind]
            put_rot(im, NOTES[kind], cx, cy - out * 900, ang * (1 + (1 - u)), 1.25 - .25 * u, 1 - out)
    # little pieces: sticky-note stairs
    if T_SMALL <= t < T_END:
        n = sum(1 for a in PIECE_AT if t >= a)
        for k in range(n):
            u = ease((t - PIECE_AT[k]) / .25)
            cx = 230 + k * 190; cy = 1330 - k * 150
            put_rot(im, PIECE_NOTES[k], cx, cy - (1 - u) * 120, (-4, 3, -2, 4)[k], 1.2 - .2 * u, u)
        # Sabri sticker hops up the stairs
        if n == 0: x, y = 160, 1400
        else:
            u = t - PIECE_AT[n - 1]; j = ease((u - .3) / .5)
            x1, y1 = 230 + (n - 1) * 190, 1330 - (n - 1) * 150 - 120
            x0, y0 = (130, 1400) if n == 1 else (230 + (n - 2) * 190, 1330 - (n - 2) * 150 - 120)
            x = x0 + (x1 - x0) * j; y = y0 + (y1 - y0) * j - math.sin(j * math.pi) * 90
        put_rot(im, art.stk, x, y - 40, 0, .34)
    if t >= T_END: end_card(im, t)
    polaroid(im, art, t, i)
    tape(im, 150, 40, 220, -6, TH['tapes'][0]); tape(im, W - 160, 44, 200, 5, TH['tapes'][1])
    subtitle(im, t)
    return im.convert('RGB')


# ---------- sound: the same narrator, with paper sounds ----------
def audio(out):
    sr = 48000; n = int(LEN * sr); rng = np.random.default_rng(5)
    def load_s(name):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(name), '-t', str(LEN), '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'], capture_output=True).stdout
        a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768; return np.pad(a, (0, max(0, n - len(a))))[:n]
    snd = HERE / 'assets/sound'
    bed = load_s(snd / 'rain.m4a') * .3 + load_s(snd / 'fireplace.m4a') * .45 + load_s(snd / 'brown.m4a') * .25
    bed *= .02 / max(1e-6, np.sqrt((bed ** 2).mean())); fx = np.zeros(n); vo = np.zeros(n)
    def put(buf, at, sig):
        s = int(at * sr); e = min(n, s + len(sig)); buf[s:e] += sig[:e - s]
    def scratch(L):                                     # a pencil line
        m = int(L * sr); x = rng.standard_normal(m); x = np.convolve(x, [1, -.9], 'same')
        return x * (.5 + .5 * np.abs(np.sin(np.arange(m) / sr * 2 * np.pi * 7))) * np.sin(np.linspace(0, np.pi, m)) * .25
    def slap():                                         # a sticky note
        m = int(.14 * sr); t_ = np.arange(m) / sr
        return (rng.standard_normal(m) * np.exp(-t_ * 60) * .6 + np.sin(2 * np.pi * 140 * t_) * np.exp(-t_ * 30)) * .7
    def whoosh(L):
        m = int(L * sr); x = np.convolve(rng.standard_normal(m), np.ones(40) / 40, 'same'); return x * np.sin(np.linspace(0, np.pi, m)) ** 2 * 3
    def chime(f):
        t_ = np.arange(int(1.2 * sr)) / sr; return sum(np.sin(2 * np.pi * f * k * t_) * np.exp(-t_ * (3 + k)) / k for k in (1, 2, 3)) * .4
    for i in range(len(LINES)): put(vo, T[i], load_s(M.VOICE / f'{i + 1:02d}.wav')[:int(DUR[i] * sr) + 10])
    vo *= .16 / max(1e-6, np.sqrt((vo[np.abs(vo) > .01] ** 2).mean()))
    for k in range(HOPS - 1): put(fx, T_PLAY + k * HOP + .3, scratch(.5))
    put(fx, T_ZOOM, whoosh(1.6)); put(fx, T_ZOOM + .6, scratch(1.8))
    put(fx, T[5], scratch(1.4)); put(fx, T[5] + 1.8, chime(784))
    for kind, a in ACTS: put(fx, a, slap())
    put(fx, T_HILL, whoosh(.8)); put(fx, T_LOOK, chime(988))
    for a in PIECE_AT: put(fx, a, slap())
    put(fx, T_SMALL, whoosh(.9)); put(fx, T_END + .3, scratch(.9)); put(fx, END(17) + .2, chime(659)); put(fx, END(17) + .45, chime(988))
    mix = bed + fx * .09 + vo
    fade = np.ones(n); a, b = int(.2 * sr), int(1.8 * sr); fade[:a] = np.linspace(0, 1, a); fade[-b:] = np.linspace(1, 0, b)
    mix = np.clip(mix * fade, -1, 1)
    with wave.open(str(out), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mix * 32767).astype(np.int16).tobytes())


THEME = 'notebook'


def use_theme(name):
    global THEME, TH, PAPER, GRID, INK, TERRA, SAGE
    THEME = name; TH = THEMES[name]
    PAPER, GRID, INK, TERRA, SAGE = TH['paper'], TH['gridc'], TH['ink'], TH['accent'], TH['hill']


def main(out, stills=None, theme='notebook'):
    use_theme(theme)
    art = Art()
    if stills:
        for t in stills: frame(art, t, int(t * FPS)).save(f'{out}_{t:.1f}.jpg', quality=88)
        return
    tmp = Path(tempfile.mkdtemp()); audio(tmp / 'a.wav')
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-i', str(tmp / 'a.wav'), '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p',
                            '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(int(LEN * FPS)): enc.stdin.write(frame(art, i / FPS, i).tobytes())
    enc.stdin.close(); enc.wait()


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--theme', default='notebook'); ap.add_argument('--stills')
    a = ap.parse_args()
    main(a.out, [float(x) for x in a.stills.split(',')] if a.stills else None, a.theme)
