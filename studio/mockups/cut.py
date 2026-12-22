"""Cut Soaad's decor photos out of their plain backgrounds (flood fill from the edges, soft edge)."""
import cv2, numpy as np
from PIL import Image

S = '/tmp/decor/src/'; O = '/tmp/decor/cut/'
ITEMS = {  # name: (file, crop box or None, tolerance, extra seed points)
    'chaise_yellow': ('2a3cf5ee', (0, 0, 736, 512), 22, []),
    'chaise_green': ('c90bede9', None, 18, []),
    'lamp_tiffany': ('a21d618e', None, 18, []),
    'curtain_damask': ('fcb48662', None, 14, []),
    'fireplace_carved': ('4eb32692', None, 16, []),
    'wainscot': ('be2f22e0', (0, 357, 735, 597), 0, None),
    'fireplace_brick': ('23487e9e', None, 16, []),
    'bookcase': ('d1f5bad4', None, 16, []),
    'pillows': ('ce44e999', None, 16, []),
    'valance': ('3e0d667f', None, 16, [(225, 300), (225, 200)]),
    'curtains_green': ('b725f44b', None, 26, [(380, 500), (380, 300), (720, 480)]),
    'bunting': ('c9b3fa18', None, 7, [(360, 120), (380, 330), (400, 430)]),
    'pillows_kilim': ('6f910041', None, 16, []),
}


def cut(name, f, box, tol, seeds):
    im = Image.open(S + f + '-image.jpg').convert('RGB')
    if box: im = im.crop(box)
    a = np.array(im)
    if seeds is None:                       # keep all (a wall strip)
        Image.fromarray(np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])).save(O + name + '.png'); return
    h, w = a.shape[:2]
    mask = np.zeros((h + 2, w + 2), np.uint8)
    flags = 4 | cv2.FLOODFILL_MASK_ONLY | cv2.FLOODFILL_FIXED_RANGE | (255 << 8)
    pts = [(x, 0) for x in range(0, w, 6)] + [(x, h - 1) for x in range(0, w, 6)] + [(0, y) for y in range(0, h, 6)] + [(w - 1, y) for y in range(0, h, 6)]
    pts += seeds
    for (x, y) in pts:
        if mask[y + 1, x + 1]: continue
        c = a[y, x].astype(int)
        if c.sum() < 560 and name != 'curtains_green': continue          # only start on the light background
        if name == 'curtains_green' and c.sum() < 700: continue
        cv2.floodFill(a.copy(), mask, (x, y), 0, (tol,) * 3, (tol,) * 3, flags)
    bgm = mask[1:-1, 1:-1] > 0
    if name in ('bunting', 'valance', 'chaise_green', 'chaise_yellow', 'lamp_tiffany', 'pillows', 'pillows_kilim'):
        bgm |= (a.min(-1) > 246)            # white gaps closed in by the item (between flags, under the chaise)
    alpha = np.where(bgm, 0, 255).astype(np.uint8)
    alpha = cv2.erode(alpha, np.ones((3, 3), np.uint8), 1)
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0)
    out = Image.fromarray(np.dstack([a, alpha]))
    out = out.crop(out.getchannel('A').getbbox())
    out.save(O + name + '.png')


for n, (f, box, tol, seeds) in ITEMS.items():
    cut(n, f, box, tol, seeds)

# contact sheet on a dark wall colour to check the edges
ims = [Image.open(O + n + '.png') for n in ITEMS]
sheet = Image.new('RGBA', (5 * 300, 3 * 300), (60, 70, 60, 255))
for i, im in enumerate(ims):
    im.thumbnail((280, 280)); sheet.alpha_composite(im, (i % 5 * 300 + 10, i // 5 * 300 + 10))
sheet.convert('RGB').save('/tmp/decor/cut_sheet.jpg')
