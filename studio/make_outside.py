"""Real pictures outside the Cozy corner window (instead of the drawn night).

    python studio/make_outside.py        # writes studio/assets/outside/<name>.png (1300 x 1000, the flat window)

Each view is built from Soaad's pictures in assets/outside/src: cut-outs get their white or checked background
removed, then they are layered over a soft winter sky and snowy ground. Used when the corner look has
_out<name> in it (scene.py OUTSIDE)."""
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageFilter, ImageEnhance

HERE = Path(__file__).resolve().parent
SRC, OUT = HERE / 'assets/outside/src', HERE / 'assets/outside'
W, H = 1300, 1000


def load(n): return Image.open(SRC / n).convert('RGB')


def cutout(n, tol=26):
    """Take away a white, grey or checked background that touches the picture's edges."""
    im = load(n); a = np.asarray(im).astype(np.int16)
    hsv = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2HSV)
    bgish = ((hsv[..., 1] < tol) & (hsv[..., 2] > 200)).astype(np.uint8)
    n_, lab = cv2.connectedComponents(bgish)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(edge))
    alpha = (~bg).astype(np.uint8) * 255
    alpha = cv2.morphologyEx(alpha, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    alpha = cv2.GaussianBlur(alpha, (5, 5), 0)
    out = im.convert('RGBA'); out.putalpha(Image.fromarray(alpha)); return out


def sky(top, bottom):
    g = np.linspace(0, 1, H)[:, None, None]
    c = np.array(top)[None, None] * (1 - g) + np.array(bottom)[None, None] * g
    return Image.fromarray(np.repeat(c, W, 1).astype(np.uint8)).convert('RGBA')


def ground(im, y, col=(236, 240, 246), wob=14, seed=1):
    rnd = np.random.default_rng(seed); xs = np.arange(0, W + 40, 40)
    ys = y + wob * np.sin(xs / 170 + seed) + rnd.uniform(-4, 4, len(xs))
    m = Image.new('L', (W, H), 0)
    from PIL import ImageDraw
    ImageDraw.Draw(m).polygon([(0, H)] + list(zip(xs, ys)) + [(W, H)], fill=255)
    im.paste(Image.new('RGBA', (W, H), col + (255,)), (0, 0), m.filter(ImageFilter.GaussianBlur(3)))
    return im


def fade(layer, left=0.0, bottom=0.0):
    """Soften a straight cut edge of a picture into the mist."""
    a = np.asarray(layer.getchannel('A')).astype(np.float32); h, w = a.shape
    if left: a *= np.clip(np.linspace(0, 1 / left, w), 0, 1)[None, :]
    if bottom: a *= np.clip(np.linspace(1 / bottom, 0, h), 0, 1)[:, None]
    layer = layer.copy(); layer.putalpha(Image.fromarray(a.astype(np.uint8))); return layer


def put(base, layer, cx, bottom, width, light=1.0, haze=0.0, haze_col=(225, 232, 242)):
    w = int(width); h = int(layer.height * w / layer.width); L = layer.resize((w, h), Image.LANCZOS)
    if light != 1: L = ImageEnhance.Brightness(L).enhance(light)
    if haze:
        rgb = Image.blend(L.convert('RGB'), Image.new('RGB', L.size, haze_col), haze); rgb.putalpha(L.getchannel('A')); L = rgb
    base.alpha_composite(L, (int(cx - w / 2), int(bottom - h)))


def cover(n, fy=.5):
    im = load(n); s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    y = int((im.height - H) * fy); x = (im.width - W) // 2
    return im.crop((x, y, x + W, y + H)).convert('RGBA')


VIEWS = {}
def view(f): VIEWS[f.__name__.replace('_', '-')] = f; return f


@view
def snowy_forest():          # her painted snowy pine forest, filling the window
    return cover('snowy-forest.jpg', .62)


@view
def peaks():                 # the mountain and forest panorama over a soft winter sky
    im = sky((200, 212, 226), (236, 240, 246))
    put(im, cutout('peaks-panorama.jpg', 18), W / 2, 900, 1500)
    return ground(im, 900, seed=2)


@view
def blue_peaks():            # painted blue mountains far away, a row of watercolour pines in front, snow
    im = sky((176, 192, 214), (232, 236, 244))
    put(im, cutout('blue-peaks.jpg'), W / 2 + 60, 620, 1500, haze=.25)
    im = ground(im, 600, col=(226, 232, 242), wob=10, seed=5)
    put(im, cutout('tree-row.jpg', 20), W / 2, 900, 1300)
    return ground(im, 690, seed=3)


@view
def watercolor_pines():      # the snowy watercolour pines on a hill, blue peaks behind
    im = sky((190, 204, 222), (238, 241, 247))
    put(im, cutout('blue-peaks.jpg'), W / 2 - 80, 560, 1100, haze=.45)
    put(im, cutout('watercolor-pines.jpg'), W / 2, 1000, 1350)
    return im


@view
def misty_forest():          # the misty green forest
    return cover('misty-forest.jpg', .45)


@view
def collage_mountain():      # her collage mountain, with the two painted trees close by
    im = sky((196, 206, 220), (234, 236, 240))
    put(im, fade(cutout('collage-mountain.jpg'), left=.22, bottom=.3), W / 2 + 330, 1000, 1150, haze=.15)
    im = ground(im, 800, col=(232, 234, 238), seed=4)
    put(im, cutout('two-trees.jpg'), 250, 1120, 560)
    return im


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    for name, f in VIEWS.items():
        f().convert('RGB').save(OUT / f'{name}.png'); print(name)
