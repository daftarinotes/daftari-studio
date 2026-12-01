"""Make a new look from a background picture.

    python studio/make_look.py --look my-look [--name "My look"] [--crop 1.0]

Expects studio/looks/<look>/background.jpg (or .png). Picks matching colours
from the picture: soft pastel papers, a few deeper accent papers, dark ink
for light papers and cream ink for dark ones. Writes look.json next to it.
The colours are a starting point; they can be changed in look.json by hand.
"""
import argparse, colorsys, json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent


def hx(rgb):
    return '#%02x%02x%02x' % tuple(int(max(0, min(255, round(c)))) for c in rgb)


def hls(rgb):
    return colorsys.rgb_to_hls(*(c / 255 for c in rgb))


def from_hls(h, l, s):
    return tuple(c * 255 for c in colorsys.hls_to_rgb(h, max(0, min(1, l)), max(0, min(1, s))))


def kmeans(px, k, iters=25, seed=3):
    rng = np.random.default_rng(seed)
    c = px[rng.choice(len(px), k, replace=False)]
    for _ in range(iters):
        d = ((px[:, None, :] - c[None]) ** 2).sum(-1)
        lab = d.argmin(1)
        for j in range(k):
            if (lab == j).any():
                c[j] = px[lab == j].mean(0)
    counts = np.bincount(lab, minlength=k)
    order = counts.argsort()[::-1]
    return c[order], counts[order] / counts.sum()


def palette(img):
    im = img.convert('RGB').copy()
    im.thumbnail((220, 220))
    px = np.asarray(im, dtype=float).reshape(-1, 3)
    cols, share = kmeans(px, 10)
    hues = []
    for c, w in zip(cols, share):
        h, l, s = hls(c)
        hues.append((h, l, s, w))
    # the colourful ones first (enough colour and enough of the picture)
    vivid = sorted([x for x in hues if x[2] > .12], key=lambda x: -(x[2] * .6 + x[3]))
    if len(vivid) < 3:
        vivid = sorted(hues, key=lambda x: -x[3])
    # a warm cream that leans toward the picture's main colour
    h0 = hues[0][0]
    creams = [from_hls(h0, .955, .45), from_hls(h0, .925, .35)]
    pastels = []
    for h, l, s, w in vivid[:5]:
        pastels.append(from_hls(h, .82, min(.75, max(.35, s * 1.1))))
    while len(pastels) < 5:
        h = (pastels and hls(pastels[-1])[0] or h0) + .17
        pastels.append(from_hls(h % 1, .84, .5))
    deep = []
    for h, l, s, w in vivid[:4]:
        deep.append(from_hls(h, .38, min(.7, max(.35, s * 1.2))))
    while len(deep) < 4:
        deep.append(from_hls((h0 + .5 * len(deep)) % 1, .36, .45))
    darkest = min(hues, key=lambda x: x[1])
    ink = from_hls(darkest[0], .2, min(.45, darkest[2] + .1))
    papers = [creams[0]] + pastels[:5] + [creams[1]] + [from_hls(h0, .97, .5)] + deep[:4]
    return {
        'papers': [hx(c) for c in papers],
        'ink_on_light': [hx(ink), hx(deep[0]), hx(deep[1]), hx(ink), hx(deep[2])],
        'ink_on_dark': [hx(creams[0]), hx(creams[1]), hx(from_hls(.12, .92, .7))],
        'strip_ink': hx(ink),
        'dot_colors': [hx(c) for c in pastels[:5]] + [hx(creams[1])],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--look', required=True)
    ap.add_argument('--name', default='')
    ap.add_argument('--crop', type=float, default=None)
    a = ap.parse_args()
    d = HERE / 'looks' / a.look
    bg = next((d / n for n in ('background.jpg', 'background.png', 'background.jpeg', 'background.webp')
               if (d / n).exists()), None)
    if not bg:
        raise SystemExit(f'no background picture in {d}')
    crop = a.crop
    if crop is None:
        f = d / 'crop.txt'
        crop = float(f.read_text().strip()) if f.exists() else 1.0
    a.crop = crop
    look = {'name': a.name or a.look.replace('-', ' ').capitalize(), 'background': bg.name,
            'crop': a.crop, **palette(Image.open(bg)), 'hog_speed': 0.8}
    (d / 'look.json').write_text(json.dumps(look, indent=2))
    print(json.dumps(look, indent=2))


if __name__ == '__main__':
    main()
