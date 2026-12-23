"""Daftari's own minimal wallpapers, drawn in code (seamless tiles, no photos, no one else's art).

    python studio/make_wallpapers.py            # writes studio/looks/<name>/background.png + look.json

Four patterns on warm paper colours, in the channel's soft palette (sage, rose, dusty blue, honey):
  sprig-paper   tiny sage sprigs and rose buds, scattered in a half-drop
  notebook-bloom  a faint notebook grid with a little flower on some crossings (a nod to the app)
  ticking-buds  thin ticking stripes with small buds between them
  dot-garden    flat, simple tulips, daisies and dots, like a children's book
"""
import json, math, random, subprocess, sys
from pathlib import Path
import cairocffi as cairo
from PIL import Image

HERE = Path(__file__).resolve().parent
T = 600                                  # tile size in pixels

def rgb(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
PAPER, CREAM = rgb('#F6EFE2'), rgb('#FBF6EC')
SAGE, SAGE2 = rgb('#8FA785'), rgb('#B7C6AC')
ROSE, ROSE2 = rgb('#C9828F'), rgb('#E6B9BF')
BLUE, HONEY, INK = rgb('#8BA2C0'), rgb('#D9AE5E'), rgb('#6E5A4C')


def tile(draw, bg):
    """Draw once, then again shifted by one tile in every direction, so the edges join perfectly."""
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, T, T); c = cairo.Context(s)
    c.set_source_rgb(*bg); c.paint()
    for dx in (-T, 0, T):
        for dy in (-T, 0, T):
            c.save(); c.translate(dx, dy); draw(c); c.restore()
    return Image.frombuffer('RGBA', (T, T), bytes(s.get_data()), 'raw', 'BGRA', 0, 1).convert('RGB')


def leaf(c, x, y, ang, ln, w, col):
    c.save(); c.translate(x, y); c.rotate(ang)
    c.move_to(0, 0); c.curve_to(ln * .3, -w, ln * .7, -w, ln, 0); c.curve_to(ln * .7, w, ln * .3, w, 0, 0)
    c.set_source_rgb(*col); c.fill(); c.restore()


def sprig(c, x, y, ang, sz, stem=SAGE, lf=SAGE2, bud=ROSE):
    c.save(); c.translate(x, y); c.rotate(ang)
    c.set_source_rgb(*stem); c.set_line_width(2.2); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(0, 0); c.curve_to(sz * .1, -sz * .4, -sz * .08, -sz * .7, 0, -sz); c.stroke()
    for k, sgn in enumerate((-1, 1, -1, 1)):
        t = .25 + k * .17; leaf(c, sgn * 1.5, -sz * t, -math.pi / 2 + sgn * 0.9, sz * .3, sz * .09, lf)
    c.set_source_rgb(*bud); c.arc(0, -sz - 4, sz * .07, 0, 2 * math.pi); c.fill()
    c.restore()


def daisy(c, x, y, r, petal, centre):
    for k in range(6):
        a = k * math.pi / 3
        c.save(); c.translate(x + math.cos(a) * r * .55, y + math.sin(a) * r * .55); c.rotate(a)
        c.scale(1, .55); c.arc(0, 0, r * .5, 0, 2 * math.pi); c.restore(); c.set_source_rgb(*petal); c.fill()
    c.set_source_rgb(*centre); c.arc(x, y, r * .3, 0, 2 * math.pi); c.fill()


def tulip(c, x, y, sz, col):
    c.set_source_rgb(*SAGE); c.set_line_width(3); c.move_to(x, y); c.line_to(x, y - sz); c.stroke()
    leaf(c, x, y - sz * .3, -math.pi / 2 - .7, sz * .45, sz * .12, SAGE2)
    c.move_to(x - sz * .22, y - sz * 1.05); c.line_to(x - sz * .22, y - sz * 1.32); c.line_to(x - sz * .08, y - sz * 1.2)
    c.line_to(x, y - sz * 1.36); c.line_to(x + sz * .08, y - sz * 1.2); c.line_to(x + sz * .22, y - sz * 1.32)
    c.line_to(x + sz * .22, y - sz * 1.05); c.curve_to(x + sz * .22, y - sz * .9, x - sz * .22, y - sz * .9, x - sz * .22, y - sz * 1.05)
    c.set_source_rgb(*col); c.fill()


def sprig_paper(c):
    r = random.Random(3)
    for (x, y) in [(75, 120), (375, 120), (225, 420), (525, 420)]:          # half-drop grid
        sprig(c, x + r.uniform(-12, 12), y + r.uniform(-12, 12), r.uniform(-.5, .5), 86,
              bud=r.choice([ROSE, ROSE, HONEY, BLUE]))
    for (x, y) in [(225, 170), (525, 170), (75, 470), (375, 470), (150, 300), (450, 300), (300, 30), (0, 30)]:
        c.set_source_rgb(*r.choice([ROSE2, SAGE2, ROSE2])); c.arc(x, y, 4, 0, 2 * math.pi); c.fill()


def notebook_bloom(c):
    c.set_line_width(1.4)
    for i in range(0, T, 50):                                               # faint grid, like a notebook page
        c.set_source_rgba(*BLUE, .28); c.move_to(i + .5, 0); c.line_to(i + .5, T); c.stroke()
        c.move_to(0, i + .5); c.line_to(T, i + .5); c.stroke()
    r = random.Random(7)
    for (gx, gy, col) in [(2, 2, ROSE), (8, 4, HONEY), (5, 8, BLUE), (10, 10, ROSE), (1, 7, SAGE), (7, 1, SAGE)]:
        daisy(c, gx * 50, gy * 50, 20, col if col != SAGE else ROSE2, HONEY if col != HONEY else ROSE)
    for (gx, gy) in [(4, 5), (11, 6), (3, 11), (9, 8)]:
        c.set_source_rgb(*SAGE); c.arc(gx * 50, gy * 50, 4, 0, 2 * math.pi); c.fill()


def ticking_buds(c):
    for x0 in range(0, T, 100):
        c.set_source_rgba(*SAGE, .55); c.rectangle(x0 + 8, 0, 3, T); c.fill(); c.rectangle(x0 + 16, 0, 1.4, T); c.fill()
    r = random.Random(11)
    for i, x0 in enumerate(range(0, T, 100)):
        for j, y0 in enumerate(range(0, T, 150)):
            y = y0 + (75 if i % 2 else 0) + 40
            sprig(c, x0 + 62, y + 34, r.uniform(-.25, .25), 46, bud=[ROSE, HONEY, BLUE][(i + j) % 3])


def dot_garden(c):
    r = random.Random(5)
    for (x, y, col) in [(90, 200, ROSE), (390, 200, BLUE), (240, 500, HONEY), (540, 500, ROSE)]:
        tulip(c, x, y, 90, col)
    for (x, y, col) in [(240, 140, BLUE), (540, 140, HONEY), (90, 440, BLUE), (390, 440, ROSE)]:
        daisy(c, x, y, 22, CREAM, col)
    for k in range(14):
        c.set_source_rgb(*r.choice([ROSE2, SAGE2, HONEY])); c.arc(r.uniform(0, T), r.uniform(0, T), r.uniform(3, 5), 0, 2 * math.pi); c.fill()


WALLS = {
    'sprig-paper': ('Sprig paper', sprig_paper, PAPER, 540),
    'notebook-bloom': ('Notebook bloom', notebook_bloom, CREAM, 480),
    'ticking-buds': ('Ticking buds', ticking_buds, PAPER, 540),
    'dot-garden': ('Dot garden', dot_garden, rgb('#F3EBDC'), 600),
}

if __name__ == '__main__':
    for key, (name, fn, bg, th) in WALLS.items():
        d = HERE / 'looks' / key; d.mkdir(parents=True, exist_ok=True)
        tile(fn, bg).save(d / 'background.png')
        subprocess.run([sys.executable, str(HERE / 'make_look.py'), '--look', key, '--name', name, '--crop', '1.0'], check=True, capture_output=True)
        j = json.loads((d / 'look.json').read_text())
        j.update(tile='repeat', tile_h=th, room_scale=.5, room_light=.82)
        (d / 'look.json').write_text(json.dumps(j, indent=2)); print(key)
