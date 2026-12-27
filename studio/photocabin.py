"""The photo cabin style: the cozy cabin made from photo cutouts. We look in
from outside through a wide wooden window in a plank wall, on a rainy or snowy
night. Inside, the room is made of photos (wall, wood floor, a small framed
painting, a tall bookshelf, a fringed floor lamp, a red rug). Only the hedgehog
is drawn and moves: at her desk in her shawl during focus, and on her own sofa
(recoloured deep olive) with her tea in the breaks.

Look names: photo-<wall>-<rain|snow|clear>  (clear: a calm night, no rain or snow)
  add _on_<bg> for "window only": the plank wall is gone and just the window
  sits on <bg> (a colour from palettes.json or a plaid/photo look folder),
  in the same place and size as the full scene, with the timer small in the
  bottom-right corner (calmer for the eyes). Example: photo-calm-fall-rain_on_navy
  add _all after the background to let the rain or snow fall over the whole screen,
  the background too, not just the window. Example: photo-calm-fall-snow_on_navy_all
  <wall> is a colour from simple/palettes.json (painted as a muted, matte
  wall) or a plaid look folder (used as wallpaper).
  add _nook (knit pennants), _nookp (patchwork fabric garland) or _nookn (no garland) at the very end for the reading nook
  (and _hearth, _hearthp, _hearthn for the fireplace room, _shelves for walls full of shelves of knick-knacks,
  _shelves2 for a second set of knick-knacks with nothing on the floor and the kilim pillows on the right)
  decor (Soaad, 23 Dec): wood panelling on the lower wall, a garland across the top of each pane, and a
  big pile of kilim pillows on the floor on the right instead of the lamp and bookshelf.
  Example: photo-green-plaid-snow_on_pine_all_nook
  or _hearth (knit) / _hearthp (patchwork) for the fireplace room: just the garland and a brick fireplace
  with a fire on the right (no panelling, no pillows).

The photos are in assets/photocabin (cut out once from Soaad's pictures).
"""
import colorsys, json, math, os, random, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

import render_pieces as rp
import simple as sp
import cabin

HERE = Path(__file__).resolve().parent
A = HERE / 'assets/photocabin'
W, H, FPS, LOOP = 1920, 1080, rp.FPS, 8
FL = 770                                    # where the wall meets the floor
WIN = (230, 60, 1450, 1000)                 # the window frame on screen
HOG_AT = (330, 330)
HOGPOS = {}                                 # a room from a Canva layout puts her where Soaad placed her
ROOM = {}                                   # that layout (look room-<name>), empty for the cabin


def hp(kind):
    return HOGPOS.get('break' if kind == 'hello' else kind, HOG_AT)
CLIPS = {
    # clip, crop (w, h, x, y), size on screen
    'focus': (HERE / 'assets/hog/side-shawl-night.webm', (540, 720, 420, 100), (390, 520)),
    'break': (HERE / 'assets/hog/break-olive.webm', (712, 833, 184, 87), (441, 516)),
    'hello': (HERE / 'assets/hog/hello-olive.webm', (712, 833, 184, 87), (441, 516)),
}
WELCOME_LEN = 10.0
GLOW = '#F4C46E'
P = cabin.P
yy, xx = np.mgrid[0:H, 0:W]


# ---------- small helpers ----------
def tile_planks(path, w, h):
    """Repeat a plank photo side by side (mirroring every other copy) so the planks keep a real size."""
    src = Image.open(path).convert('RGB'); s = h / src.height
    src = src.resize((max(1, int(src.width * s)), h), Image.LANCZOS)
    out = Image.new('RGB', (w, h)); x, flip = 0, False
    while x < w:
        out.paste(ImageOps.mirror(src) if flip else src, (x, 0)); x += src.width; flip = not flip
    return out


def warm(im, col, amt):
    a = np.asarray(im.convert('RGB')).astype(float); a = a * (1 - amt) + a * np.array(col) / 255 * amt
    return Image.fromarray(a.clip(0, 255).astype('uint8'))


def add_light(im, cx, cy, r, col, amt):
    a = np.asarray(im.convert('RGB')).astype(float)
    g = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)))[..., None]
    return Image.fromarray((a + g * amt * np.array(col) / 255).clip(0, 255).astype('uint8'))


def vignette(im, amt):
    a = np.asarray(im.convert('RGB')).astype(float)
    v = np.clip(((xx - W / 2) / (W * .6)) ** 2 + ((yy - H / 2) / (H * .6)) ** 2, 0, 1)[..., None]
    return Image.fromarray((a * (1 - v * amt)).clip(0, 255).astype('uint8'))


def shadow_of(img, blur, alpha):
    sh = Image.new('RGBA', img.size, (10, 5, 0, 0))
    sh.putalpha(img.getchannel('A').filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * alpha)))
    return sh


def put(room, name, x, y, h=None, w=None, top=False, bright=.85, shadow=.45):
    img = Image.open(A / name).convert('RGBA'); s = (h / img.height) if h else (w / img.width)
    img = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.LANCZOS)
    rgb = warm(ImageEnhance.Brightness(img.convert('RGB')).enhance(bright), (255, 200, 140), .2).convert('RGBA')
    rgb.putalpha(img.getchannel('A'))
    px, py = int(x - img.width / 2), int(y if top else y - img.height)
    if shadow:
        room.alpha_composite(shadow_of(img, 12, shadow), (px + 12, py + 10))
    room.alpha_composite(rgb, (px, py))


def mute(hexc):
    r, g, b = [int(hexc.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    h, l, s = colorsys.rgb_to_hls(r, g, b); l = min(max(l, .28), .62) * .9; s *= .55
    return tuple(int(v * 255) for v in colorsys.hls_to_rgb(h, l, s))


def wall_img(wall):
    pals = json.loads((HERE / 'simple/palettes.json').read_text())
    if wall in pals:
        return Image.new('RGB', (W, H), mute(pals[wall]['bg']))
    if (HERE / 'looks' / wall / 'look.json').exists():
        t = Path(tempfile.mkdtemp()) / 'p.png'; lk = rp.load_look(wall)
        if lk.get('tile'):                       # wallpaper: tiled at room size, a little softer light than plaid
            rp.make_background(lk, str(t), float(lk.get('room_scale', .5)))
            return ImageEnhance.Brightness(Image.open(t).convert('RGB')).enhance(float(lk.get('room_light', .72)))
        rp.make_background(lk, str(t))
        p = Image.open(t).convert('RGB').resize((W // 2, H // 2), Image.LANCZOS)   # fabric seen from a distance
        room = Image.new('RGB', (W, H))
        for ty in range(0, H, p.height):
            for tx in range(0, W, p.width):
                room.paste(p, (tx, ty))
        return ImageEnhance.Brightness(room).enhance(.72)
    raise SystemExit(f'unknown wall {wall}: a colour from palettes.json or a plaid look folder')


# ---------- window only: just the window on a colour or a plaid/photo ----------
WCROP = (230, 60, 1220, 940)                 # the window frame, cut out of the full scene (x, y, w, h)
# Same place and size as in the full scene (Soaad, 16 Dec: calmer for the eyes than the big window on the right).
FX, FY, FW, FH = WCROP
FRAME = {'bg': None, 'all': False}
DECOR = {'kind': ''}   # '' (classic), nook / nookp (reading nook), hearth / hearthp / hearthn (fireplace); p = patchwork garland, n = no garland   # all: the rain/snow falls over the whole screen                         # path of the background picture when the window-only option is on


def frame_bg(name, out):
    """The background around the window: the colour (with a soft glow behind the window) or the
    plaid/photo (a little darker so the window stands out), plus a soft shadow under the window."""
    pals = json.loads((HERE / 'simple/palettes.json').read_text())
    if name in pals:
        base = sp.rgba(pals[name]['bg'])[:3]
        bg = Image.new('RGB', (W, H), base)
        h, l, sat = colorsys.rgb_to_hls(*[v / 255 for v in base])
        glow = tuple(int(v * 255) for v in colorsys.hls_to_rgb(h, min(1, l + .1 if l < .5 else l - .08), sat))
        m = Image.new('L', (W // 4, H // 4), 0)
        ImageDraw.Draw(m).ellipse(((FX - 160) // 4, (FY - 80) // 4, (FX + FW + 160) // 4, (FY + FH + 80) // 4), fill=190)
        m = m.filter(ImageFilter.GaussianBlur(40)).resize((W, H), Image.BILINEAR)
        bg = Image.composite(Image.new('RGB', (W, H), glow), bg, m)
    elif (HERE / 'looks' / name / 'look.json').exists():
        t = Path(tempfile.mkdtemp()) / 'p.png'; rp.make_background(rp.load_look(name), str(t))
        bg = ImageEnhance.Brightness(Image.open(t).convert('RGB')).enhance(.8)
    else:
        raise SystemExit(f'unknown background {name}: a colour from palettes.json or a plaid/photo look folder')
    bg = bg.convert('RGBA')
    sh = Image.new('L', (W // 2, H // 2), 0)
    ImageDraw.Draw(sh).rectangle(((FX + 14) // 2, (FY + 24) // 2, (FX + FW + 14) // 2, (FY + FH + 24) // 2), fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(14)).resize((W, H), Image.BILINEAR)
    bg.alpha_composite(Image.merge('RGBA', (*[Image.new('L', (W, H), 8)] * 3, sh)))
    bg.convert('RGB').save(out)


def framed_filter(src, bg_input, out_label=''):
    """ffmpeg filter text: cut the window out of [src] and put it on the background input."""
    x, y, w, h = WCROP
    return (f'[{src}]crop={w}:{h}:{x}:{y},scale={FW}:{FH}:flags=lanczos[win];'
            f'[{bg_input}:v][win]overlay={FX}:{FY}' + (f'[{out_label}]' if out_label else ''))


def frame_still(im):
    if not FRAME['bg']:
        return im
    x, y, w, h = WCROP
    out = Image.open(FRAME['bg']).convert('RGBA')
    out.alpha_composite(im.crop((x, y, x + w, y + h)).resize((FW, FH), Image.LANCZOS), (FX, FY))
    return out


# ---------- the layers ----------
D = HERE / 'assets/decor'


def put_decor(room, name, x, y, w, top=False, bright=.85, shadow=.45):
    img = Image.open(D / (name + '.png')).convert('RGBA'); s = w / img.width
    img = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.LANCZOS)
    rgb = warm(ImageEnhance.Brightness(img.convert('RGB')).enhance(bright), (255, 200, 140), .2).convert('RGBA')
    rgb.putalpha(img.getchannel('A'))
    px, py = int(x - img.width / 2), int(y if top else y - img.height)
    if shadow:
        room.alpha_composite(shadow_of(img, 12, shadow), (px + 12, py + 10))
    room.alpha_composite(rgb, (px, py))


def nook_layer(wall, kind):
    """The reading nook: panelling on the lower wall, a garland over each pane, kilim pillows on the right."""
    room = wall_img(wall).convert('RGBA')
    nook = DECOR['kind'].startswith('nook')
    t = Image.open(D / 'wainscot.png').convert('RGBA'); top = 560; h = FL - top
    t = ImageEnhance.Brightness(t.resize((int(t.width * h / t.height), h), Image.LANCZOS)).enhance(1.05)
    for x in range(0, W, t.width if nook else W + 1):
        if not nook: break
        room.alpha_composite(t, (x, top))
    if nook:
        room.alpha_composite(Image.new('RGBA', (W, 8), (25, 14, 8, 160)), (0, top - 4))
    fl = tile_planks(A / 'floor.jpg', H, W).rotate(90, expand=True).resize((W, 900))
    fl = ImageEnhance.Brightness(fl).enhance(.62)
    fl = fl.transform((W, H - FL), Image.QUAD, (300, 0, -500, 900, W + 500, 900, W - 300, 0), Image.BICUBIC)
    room.paste(fl, (0, FL)); room.alpha_composite(Image.new('RGBA', (W, 16), (30, 18, 10, 255)), (0, FL - 10))
    g, gw, gy = ('bunting_knit', 550, 92) if not DECOR['kind'].endswith('p') else ('bunting_1w', 525, 132)
    if not DECOR['kind'].endswith('n'):                     # n = no garland
        put_decor(room, g, 555, gy, gw, top=True, shadow=.25)
        put_decor(room, g, 1128, gy, gw, top=True, shadow=.25)
    put(room, 'rug.png', 560, 910, w=640, shadow=0)
    if nook:
        put_decor(room, 'pillows_kilim', 1125, 905, 430, bright=1.08, shadow=.5)
    else:
        put_decor(room, 'fireplace_brick', 1120, 790, 390)
        room = add_light(room, 1120, 690, 180, (255, 150, 70), 38).convert('RGBA')
    if kind == 'focus':
        room = add_light(room, HOG_AT[0] + 83, HOG_AT[1] + 175, 110, (255, 200, 130), 26)
    return room


K = A / 'knick'                               # knick-knacks cut from Soaad's photos (26 Dec)
# the wall shelves: (left x, right x, shelf y) and what stands on each, left to right as (cutout, height)
SHELVES = [
    (318, 792, 205, [('teapots_07', 58), ('clocks_03', 66), ('cups_12', 36), ('teapots_02', 62), ('decor_08', 46), ('teapots_21', 58)]),
    (318, 792, 330, [('vintage1_01', 78), ('cups_03', 38), ('teapots_00', 66), ('lamps_03', 92), ('clocks_09', 52)]),
    (888, 1372, 205, [('teapots_10', 58), ('teapots_13', 64), ('clocks_05', 58), ('teapots_15', 54), ('cups_02', 36), ('teapots_27', 52)]),
    (888, 1372, 335, [('vintage1_06', 76), ('decor_12', 92), ('teapots_23', 64), ('cups_15', 66)]),
    (888, 1372, 465, [('vintage1_04', 68), ('decor_00', 88), ('teapots_25', 66), ('cups_00', 38), ('lamps_09', 98)]),
    (888, 1372, 595, [('vintage1_02', 54), ('decor_03', 78), ('teapots_20', 62), ('teapots_18', 58), ('clocks_11', 70)]),
]


def knick(room, name, x, y, h, shadow=.4, top=False):
    img = Image.open(K / (name + '.png')).convert('RGBA'); s = h / img.height
    img = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.LANCZOS)
    rgb = warm(ImageEnhance.Brightness(ImageEnhance.Color(img.convert('RGB')).enhance(.82)).enhance(.82), (255, 200, 140), .22).convert('RGBA')
    rgb.putalpha(img.getchannel('A'))
    px, py = int(x - img.width / 2), int(y if top else y - img.height)
    if shadow:
        room.alpha_composite(shadow_of(img, 6, shadow), (px + 6, py + 4))
    room.alpha_composite(rgb, (px, py))
    return img.width


def shelf_board(x0, x1):
    """an oak wall shelf cut from the floor photo, with a dark underside and two brackets"""
    wood = Image.open(A / 'floor.jpg').convert('RGB')
    board = ImageEnhance.Brightness(wood.crop((0, 0, x1 - x0, 20)).resize((x1 - x0, 18))).enhance(.85).convert('RGBA')
    d = ImageDraw.Draw(board); d.rectangle((0, 13, x1 - x0, 18), fill=(40, 24, 14, 255)); d.line((0, 0, x1 - x0, 0), fill=(150, 110, 70, 255), width=2)
    return board


K2 = A / 'knick2'                             # a second set, cut again with cleaner edges (27 Dec)
SHELVES2 = [
    (318, 792, 205, [('clocks_08', 64), ('cups_04', 40), ('teapots_06', 56), ('decor_04', 70), ('teapots_31', 52)]),
    (318, 792, 330, [('vintage1_03', 72), ('cups_14', 44), ('lamps_06', 100), ('clocks_15', 66), ('cups_01', 44)]),
    (888, 1372, 205, [('clocks_01', 66), ('teapots_17', 60), ('cups_06', 42), ('teapots_26', 58), ('decor_02', 72)]),
    (888, 1372, 335, [('decor_06', 98), ('teapots_08', 62), ('clocks_12', 74), ('cups_09', 46)]),
    (888, 1372, 465, [('decor_11', 92), ('teapots_12', 68), ('clocks_13', 64), ('cups_16', 38), ('lamps_02', 98)]),
    (888, 1372, 595, [('clocks_04', 66), ('decor_10', 78), ('teapots_16', 72), ('clocks_14', 64), ('decor_07', 112)]),
]
GLOWS = {'lamps_06', 'lamps_02', 'decor_07', 'lamps_03', 'lamps_09'}     # these give off a soft warm light


def shelves_layer(wall, kind):
    """Soaad, 26 Dec: the classic cabin, but the walls are full of shelves of teapots, clocks and other knick-knacks."""
    room = wall_img(wall).convert('RGBA')
    fl = tile_planks(A / 'floor.jpg', H, W).rotate(90, expand=True).resize((W, 900))
    fl = ImageEnhance.Brightness(fl).enhance(.62)
    fl = fl.transform((W, H - FL), Image.QUAD, (300, 0, -500, 900, W + 500, 900, W - 300, 0), Image.BICUBIC)
    room.paste(fl, (0, FL)); room.alpha_composite(Image.new('RGBA', (W, 16), (30, 18, 10, 255)), (0, FL - 10))
    second = DECOR['kind'] == 'shelves2'
    global K
    K = K2 if second else A / 'knick'
    glows = []
    for x0, x1, y, items in (SHELVES2 if second else SHELVES):
        if second: items = [(n, min(int(h * 1.18), 114)) for n, h in items]      # a little bigger, the shelves feel full
        b = shelf_board(x0, x1)
        room.alpha_composite(shadow_of(b, 10, .45), (x0 + 6, y + 8)); room.alpha_composite(b, (x0, y))
        for bx in (x0 + 40, x1 - 40):
            room.alpha_composite(Image.new('RGBA', (10, 30), (45, 28, 16, 255)), (bx - 5, y + 16))
        widths = []
        for name, h in items:                     # spread the pieces evenly along the shelf
            im = Image.open(K / (name + '.png')); widths.append(im.width * h / im.height)
        gap = max(4, ((x1 - x0 - 30) - sum(widths)) / (len(items) + 1)); x = x0 + 15 + gap
        for (name, h), w in zip(items, widths):
            knick(room, name, x + w / 2, y + 2, h)
            if name in GLOWS: glows.append((x + w / 2, y - h * .55))
            x += w + gap
    put(room, 'rug.png', 560, 910, w=640, shadow=0)
    if second:                                    # Soaad: nothing on the floor, just the kilim pillow pile on the right
        put_decor(room, 'pillows_kilim', 1125, 905, 430, bright=1.08, shadow=.5)
        for lx, ly in glows:
            room = add_light(room, int(lx), int(ly), 75, (255, 190, 120), 18).convert('RGBA')
        room = add_light(room, 1130, 330, 220, (255, 200, 130), 14).convert('RGBA')
        if kind == 'focus':
            room = add_light(room, HOG_AT[0] + 83, HOG_AT[1] + 175, 110, (255, 200, 130), 26)
        return room
    knick(room, 'vintage1_07', 1250, 812, 210)
    knick(room, 'teapots_22', 955, 800, 62); knick(room, 'lamps_04', 1085, 802, 104)
    for lx, ly, r in ((622, 285, 70), (1310, 420, 80), (1085, 720, 60)):      # oil lamps and lanterns glow softly
        room = add_light(room, lx, ly, r, (255, 190, 120), 16).convert('RGBA')
    room = add_light(room, 1130, 330, 220, (255, 200, 130), 14).convert('RGBA')
    if kind == 'focus':
        room = add_light(room, HOG_AT[0] + 83, HOG_AT[1] + 175, 110, (255, 200, 130), 26)
    return room


def layout_layer(kind):
    """Soaad's own room, laid out in Canva (assets/rooms/<name>/layout.json): every piece where she put it, full screen."""
    room = wall_img(ROOM['wall']).convert('RGBA'); d = ROOM['dir']
    for it in ROOM['items']:
        if it.get('hog'):
            continue
        img = Image.open(d / it['file']).convert('RGBA')
        w, h = max(1, round(it['width'])), max(1, round(it['height']))
        img = img.resize((w, h), Image.LANCZOS)
        if it.get('flip'):
            img = ImageOps.mirror(img)
        x, y = it['left'], it['top']
        if it.get('rotation'):                      # Canva turns clockwise about the middle
            r = img.rotate(-it['rotation'], expand=True, resample=Image.BICUBIC)
            x += (w - r.width) / 2; y += (h - r.height) / 2; img = r
        if it['file'] not in ('wood-floor.png', 'rug.png'):
            room.alpha_composite(shadow_of(img, 8, .35), (round(x) + 6, round(y) + 5))
        room.alpha_composite(img, (round(x), round(y)))
    for gx, gy in ROOM.get('glows', []):
        room = add_light(room, gx, gy, 90, (255, 200, 130), 20).convert('RGBA')
    if kind == 'focus':
        (x, y), (sw, sh) = hp('focus'), CLIPS['focus'][2]
        room = add_light(room, x + sw * .21, y + sh * .34, 110 * sw / 390, (255, 200, 130), 26).convert('RGBA')
    return room


def room_layer(wall, kind):
    """The room behind the glass, without the hedgehog."""
    if ROOM:
        return layout_layer(kind)
    if DECOR['kind'] in ('shelves', 'shelves2'):
        return shelves_layer(wall, kind)
    if DECOR['kind']:
        return nook_layer(wall, kind)
    room = wall_img(wall).convert('RGBA')
    fl = tile_planks(A / 'floor.jpg', H, W).rotate(90, expand=True).resize((W, 900))
    fl = ImageEnhance.Brightness(fl).enhance(.62)
    fl = fl.transform((W, H - FL), Image.QUAD, (300, 0, -500, 900, W + 500, 900, W - 300, 0), Image.BICUBIC)
    room.paste(fl, (0, FL)); room.alpha_composite(Image.new('RGBA', (W, 16), (30, 18, 10, 255)), (0, FL - 10))
    put(room, 'frame.png', 470, 190, w=150, top=True, shadow=.35)
    put(room, 'books.png', 1230, 800, h=600)
    put(room, 'lamp.png', 990, 800, h=600)
    put(room, 'rug.png', 560, 910, w=640, shadow=0)
    room = add_light(room, 990, 270, 160, (255, 200, 130), 22)          # the floor lamp
    if kind == 'focus':
        room = add_light(room, HOG_AT[0] + 83, HOG_AT[1] + 175, 110, (255, 200, 130), 26)   # her desk lamp
    return room


def front_layer(snow, clear=False):
    """The outside: plank wall, the window frame, glass and drops. See-through where the glass is."""
    if ROOM:
        return Image.new('RGBA', (W, H), (0, 0, 0, 0))      # a full-screen room has no window in front
    wall = tile_planks(A / 'wood_outside.jpg', H, W).rotate(90, expand=True)
    wall = warm(ImageEnhance.Brightness(wall).enhance(.55), (140, 160, 210), .35)
    wall = add_light(wall, 840, 1040, 520, (255, 160, 80), 60).convert('RGBA')
    win = Image.open(A / 'window.png').convert('RGBA')
    from scipy import ndimage
    filled = ndimage.binary_erosion(ndimage.binary_fill_holes(np.asarray(win.getchannel('A')) > 40), iterations=12)
    hole = Image.new('L', (W, H), 255); hole.paste(Image.fromarray(np.where(filled, 0, 255).astype('uint8')), (WIN[0], WIN[1]))
    wall.putalpha(hole)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gl = ImageDraw.Draw(out)
    gl.polygon([(700, 60), (860, 60), (420, 1000), (260, 1000)], fill=(255, 255, 255, 12))
    gl.polygon([(1100, 60), (1160, 60), (800, 1000), (740, 1000)], fill=(255, 255, 255, 9))
    random.seed(5); d = ImageDraw.Draw(out)
    if snow:
        for _ in range(0 if clear else 90):
            x = random.randint(WIN[0] + 40, WIN[2] - 40); y = random.randint(WIN[1] + 40, WIN[3] - 40); r = random.randint(2, 5)
            d.ellipse((x - r - 2, y - r - 2, x + r + 2, y + r + 2), fill=(245, 248, 255, 120))
    elif not clear:
        # Rain on glass: clear drops (dark rim, small glint, a little longer than wide) and a few wet trails,
        # so they read as water and not as snow.
        drops = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(drops)
        for _ in range(14):
            x = random.randint(WIN[0] + 60, WIN[2] - 60); y0 = random.randint(WIN[1] + 60, WIN[1] + 500)
            y1 = y0 + random.randint(120, 380); pts = [(x + 3 * math.sin(k / 9) + k * .03, y0 + k) for k in range(0, y1 - y0, 4)]
            dd.line(pts, fill=(150, 170, 200, 38), width=3); x, y = pts[-1]
            dd.ellipse((x - 4, y - 5, x + 4, y + 6), fill=(170, 190, 215, 40), outline=(20, 28, 45, 70))
        for _ in range(110):
            x = random.randint(WIN[0] + 40, WIN[2] - 40); y = random.randint(WIN[1] + 40, WIN[3] - 40)
            r = random.choice((2, 2, 3, 3, 4, 5)); h = int(r * 1.3)
            dd.ellipse((x - r, y - h, x + r, y + h), fill=(150, 170, 200, 26), outline=(15, 22, 38, 75))
            dd.arc((x - r + 1, y - h + 1, x + r - 1, y + h - 1), 200, 260, fill=(255, 255, 255, 110), width=1)
        out.alpha_composite(drops.filter(ImageFilter.GaussianBlur(.5)))
    out.alpha_composite(wall)
    winrgb = ImageEnhance.Brightness(win.convert('RGB')).enhance(.8).convert('RGBA'); winrgb.putalpha(win.getchannel('A'))
    out.alpha_composite(shadow_of(win, 10, .6), (WIN[0] + 8, WIN[1] + 14)); out.alpha_composite(winrgb, (WIN[0], WIN[1]))
    return out


def weather_frames(snow, folder, clear=False):
    """One 8 s loop of rain or snow over the whole picture (moves a whole screen per loop, so it repeats cleanly)."""
    folder.mkdir(exist_ok=True); random.seed(3); n = LOOP * FPS
    if clear:
        empty = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        for i in range(n):
            empty.save(folder / f'f{i:05d}.png')
        return
    if snow:
        flakes = [(random.uniform(0, W), random.uniform(0, H), random.choice((2, 3, 3, 4, 5)), random.randint(1, 2),
                   random.uniform(0, 6.28), random.randint(120, 230)) for _ in range(420)]
    else:
        drops = [(random.uniform(0, W), random.uniform(0, H), random.randint(30, 90), random.choice((2, 3, 4)),
                  random.randint(35, 85), random.choice((1, 2))) for _ in range(420)]
    for i in range(n):
        t = i / n; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        if snow:
            for x, y, r, k, ph, al in flakes:
                yy_ = (y + t * k * H) % (H + 20) - 10; x_ = x + 18 * math.sin(2 * math.pi * t * k + ph)
                d.ellipse((x_ - r, yy_ - r, x_ + r, yy_ + r), fill=(250, 250, 255, al))
            im = im.filter(ImageFilter.GaussianBlur(.8))
        else:
            for x, y, L, k, al, w in drops:
                yy_ = (y + t * k * (H + 100)) % (H + 100) - 100; x_ = x - yy_ * .06
                d.line((x_, yy_, x_ - 5, yy_ + L), fill=(210, 222, 240, al), width=w)
        im.save(folder / f'f{i:05d}.png')


def grain():
    n = np.random.default_rng(2).normal(0, 1, (H, W))
    arr = np.zeros((H, W, 4), np.uint8); arr[..., :3] = np.where(n[..., None] > 0, 255, 0); arr[..., 3] = np.clip(np.abs(n) * 8, 0, 20).astype(np.uint8)
    return Image.fromarray(arr, 'RGBA')


FIRE_BOX = (1000, 540, 1250, 752)            # where the flames are in the fireplace room


def fire_frames(tmp):
    """The fireplace photo's flames, made to flicker gently: only the flames move (they stretch, sway a
    little and get brighter and dimmer); the fireplace, logs and bricks stay perfectly still. 8 s loop."""
    import cv2
    folder = tmp / 'fire'; folder.mkdir(exist_ok=True)
    room = np.array(Image.open(tmp / 'room_focus.png').convert('RGB'))
    x0, y0, x1, y1 = FIRE_BOX; patch = room[y0:y1, x0:x1].astype(np.float32)
    r, g, b = patch[..., 0], patch[..., 1], patch[..., 2]
    m = ((r > 215) & (g > 130) & (r - b > 90)).astype(np.uint8) * 255           # only the bright flames, never the red bricks
    inside = np.zeros_like(m); inside[25:, 20:-20] = 255                            # stay inside the fireplace opening
    m = cv2.dilate(m & inside, np.ones((5, 5), np.uint8))
    back = cv2.inpaint(patch.astype(np.uint8), m, 9, cv2.INPAINT_TELEA).astype(np.float32)   # the firebox behind the flames
    soft = cv2.GaussianBlur(m, (9, 9), 0).astype(np.float32) / 255
    ph, pw = patch.shape[:2]; yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float32)
    n = LOOP * FPS; tau = 2 * math.pi / LOOP
    for i in range(n):
        t = i / FPS
        st = 1 + .045 * math.sin(tau * 3 * t) + .025 * math.sin(tau * 7 * t + 1.3)          # flames grow and settle
        up = (ph - 1 - yy) / ph
        dx = (1.6 * np.sin(yy / 14 + tau * 5 * t) + .8 * np.sin(yy / 6 - tau * 9 * t)) * up
        mx = xx - dx; my = (ph - 1) - (ph - 1 - yy) / st
        fl = cv2.remap(patch, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        fm = cv2.remap(soft, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        bright = 1 + .07 * math.sin(tau * 4 * t + .4) + .04 * math.sin(tau * 11 * t)
        out = back * (1 - fm[..., None]) + np.clip(fl * bright, 0, 255) * fm[..., None]
        alpha = np.maximum(soft, fm)                     # only where flames are or were: everything else is the still photo
        layer = np.dstack([out, alpha * 255])
        Image.fromarray(np.clip(layer, 0, 255).astype(np.uint8), 'RGBA').save(folder / f'f{i:05d}.png')


def fire_input(tmp):
    """Extra ffmpeg input for the flicker (or nothing when the room has no fireplace)."""
    return ['-stream_loop', '-1', '-framerate', str(FPS), '-i', str(tmp / 'fire/f%05d.png')] if DECOR['kind'].startswith('hearth') else []


def fire_over(idx):
    """Put the flicker layer (input idx) on the room (input 0), giving [r0]."""
    if DECOR['kind'].startswith('hearth'):
        return f'[0:v][{idx}:v]overlay={FIRE_BOX[0]}:{FIRE_BOX[1]}[r0];'
    return '[0:v]null[r0];'


def build(wall, snow, tmp, clear=False):
    for kind in ('focus', 'break'):
        r = room_layer(wall, kind); vignette(r, .3 if ROOM else .42).save(tmp / f'room_{kind}.png')
    front_layer(snow, clear).save(tmp / 'front.png'); grain().save(tmp / 'grain.png'); weather_frames(snow, tmp / 'weather', clear)
    if DECOR['kind'].startswith('hearth'):
        fire_frames(tmp)


def base_loop(tmp, kind, out, seconds=None):
    """The moving scene for focus or break: 200 s is a whole number of the 50 s hedgehog loop and the 8 s weather loop."""
    clip, (cw, ch, cx, cy), (sw, sh) = CLIPS[kind]
    speed = rp.STUDY_SPEED if kind == 'focus' else 0.8      # she studies slowly; the sofa keeps its pace
    seconds = seconds or (rp.STUDY_LOOP * 3 if kind == 'focus' else 200)
    rp.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', str(FPS), '-i', str(tmp / f'room_{kind}.png'),
            '-stream_loop', '-1', '-c:v', 'libvpx-vp9', '-i', str(clip),
            '-loop', '1', '-framerate', str(FPS), '-i', str(tmp / 'front.png'),
            '-stream_loop', '-1', '-framerate', str(FPS), '-i', str(tmp / 'weather/f%05d.png'),
            '-loop', '1', '-framerate', str(FPS), '-i', str(tmp / 'grain.png'),
            *(['-loop', '1', '-framerate', str(FPS), '-i', FRAME['bg']] if FRAME['bg'] else []),
            *fire_input(tmp),
            '-filter_complex',
            fire_over(6 if FRAME['bg'] else 5) +
            f'[1:v]setpts=(PTS-STARTPTS)/{speed},fps={FPS},crop={cw}:{ch}:{cx}:{cy},scale={sw}:{sh}:flags=lanczos[h];'
            f'[r0][h]overlay={hp(kind)[0]}:{hp(kind)[1]}[a];[a][2:v]overlay[b];'
            + (f'[b][4:v]overlay[g];' + framed_filter('g', 5, 'fr') + ';[fr][3:v]overlay'      # weather on top of everything
               if FRAME['all'] else
               '[b][3:v]overlay[c];[c][4:v]overlay' + ('[g];' + framed_filter('g', 5) if FRAME['bg'] else ''))
            + ',format=yuv420p',
            '-t', str(seconds), '-r', str(FPS), '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-g', '2400', out])


def still(tmp, kind, at):
    clip, (cw, ch, cx, cy), size = CLIPS[kind]; f = tmp / f'hog_{kind}.png'
    rp.run(['ffmpeg', '-v', 'error', '-y', '-c:v', 'libvpx-vp9', '-i', str(clip), '-ss', str(at), '-frames:v', '1', str(f)])
    im = Image.open(tmp / f"room_{'break' if kind == 'hello' else kind}.png").convert('RGBA')
    hog = Image.open(f).convert('RGBA').crop((cx, cy, cx + cw, cy + ch)).resize(size, Image.LANCZOS)
    at = hp(kind); im.alpha_composite(shadow_of(hog, 14, .45), (at[0] + 18, at[1] + 16)); im.alpha_composite(hog, at)
    im.alpha_composite(Image.open(tmp / 'front.png'))
    if not FRAME['all']: im.alpha_composite(Image.open(tmp / 'weather/f00031.png'))
    im.alpha_composite(Image.open(tmp / 'grain.png'))
    im = frame_still(im)
    if FRAME['all']: im.alpha_composite(Image.open(tmp / 'weather/f00031.png'))
    return im


# ---------- the welcome opening: she waves from her sofa and says hi ----------
BUBBLE = (600, 150, 1290, 370)


def bubble(lines, shown, alpha=1.0):
    """A cream speech bubble next to her head, with the letters typed so far."""
    from PIL import ImageFont
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = BUBBLE
    d.rounded_rectangle(BUBBLE, 44, fill=(255, 249, 238, 245), outline=(120, 84, 60, 255), width=4)
    d.polygon([(x0 + 70, y1 - 6), (x0 + 130, y1 - 6), (x0 - 10, y1 + 70)], fill=(255, 249, 238, 245))
    d.line([(x0 + 70, y1 - 2), (x0 - 10, y1 + 70), (x0 + 130, y1 - 2)], fill=(120, 84, 60, 255), width=4)
    f1 = ImageFont.truetype(str(HERE / 'assets/fonts/ZenKakuGothicNew-Bold.ttf'), 60)
    f2 = ImageFont.truetype(str(HERE / 'assets/fonts/ZenKakuGothicNew-Bold.ttf'), 42)
    d.text((x0 + 48, y0 + 36), lines[0][:shown[0]], font=f1, fill=(74, 46, 32, 255))
    d.text((x0 + 48, y0 + 128), lines[1][:shown[1]], font=f2, fill=(120, 84, 60, 255))
    if alpha < 1:
        im.putalpha(im.getchannel('A').point(lambda v: int(v * alpha)))
    return im


def welcome(a, tmp, out, length):
    import voice
    lines = ['hey, welcome in!', f"let's study for {length} together" if length else "let's study together!"]
    audio, typing = voice.make(lines, WELCOME_LEN)
    import scipy.io.wavfile as wf
    wf.write(str(out / 'intro_voice.wav'), voice.SR, audio)
    # the bubble, 12 pictures a second
    bd = tmp / 'bubble'; bd.mkdir(exist_ok=True); n = int(WELCOME_LEN * 12)
    for i in range(n):
        t = i / 12; shown = [0, 0]
        for (tt, li, k) in typing:
            if tt <= t:
                shown[li] = max(shown[li], k)
        if t < .8:
            alpha = 0
        else:
            alpha = min(1, (t - .8) / .3) * min(1, max(0, (9.0 - t) / .6))
        bubble(lines, shown, alpha).save(bd / f'b{i:05d}.png') if alpha > 0 else Image.new('RGBA', (W, H)).save(bd / f'b{i:05d}.png')
    return lines


def welcome_piece(tmp, out, first_focus):
    clip, (cw, ch, cx, cy), (sw, sh) = CLIPS['hello']
    rp.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', str(FPS), '-i', str(tmp / 'room_break.png'),
            '-c:v', 'libvpx-vp9', '-i', str(clip),
            '-loop', '1', '-framerate', str(FPS), '-i', str(tmp / 'front.png'),
            '-stream_loop', '-1', '-framerate', str(FPS), '-i', str(tmp / 'weather/f%05d.png'),
            '-loop', '1', '-framerate', str(FPS), '-i', str(tmp / 'grain.png'),
            '-framerate', '12', '-i', str(tmp / 'bubble/b%05d.png'),
            '-loop', '1', '-framerate', str(FPS), '-i', str(first_focus),
            *(['-loop', '1', '-framerate', str(FPS), '-i', FRAME['bg']] if FRAME['bg'] else []),
            *fire_input(tmp),
            '-filter_complex',
            fire_over(8 if FRAME['bg'] else 7) +
            f'[1:v]fps={FPS},crop={cw}:{ch}:{cx}:{cy},scale={sw}:{sh}:flags=lanczos[h];'
            f'[r0][h]overlay={hp("hello")[0]}:{hp("hello")[1]}:eof_action=repeat[a];[a][2:v]overlay[b];'
            + ('[b][4:v]overlay[d];' if FRAME['all'] else '[b][3:v]overlay[c];[c][4:v]overlay[d];') +
            f'[5:v]fps={FPS}[bb];[d][bb]overlay=eof_action=pass[e0];'
            + (framed_filter('e0', 7, 'e1') + ';[e1][3:v]overlay[e];' if FRAME['all'] else
               framed_filter('e0', 7, 'e') + ';' if FRAME['bg'] else '[e0]null[e];') +
            f'[6:v]format=rgba,fade=in:st={WELCOME_LEN - 0.7}:d=0.7:alpha=1[f];[e][f]overlay=format=auto,format=yuv420p',
            '-t', str(WELCOME_LEN), *rp.ENC, str(out)])


def hog_box(clip, crop, at=0.0):
    """Where her drawing sits inside one frame of a clip (after the usual crop): the see-through box around her."""
    cw, ch, cx, cy = crop; f = Path(tempfile.mkdtemp()) / 'h.png'
    rp.run(['ffmpeg', '-v', 'error', '-y', '-c:v', 'libvpx-vp9', '-i', str(clip), '-ss', str(at), '-frames:v', '1', str(f)])
    im = Image.open(f).convert('RGBA').crop((cx, cy, cx + cw, cy + ch))
    return im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()


def load_room(name):
    """Read a Canva room layout and work out where (and how big) Sabri goes for focus and break."""
    d = HERE / 'assets/rooms' / name
    ROOM.update(json.loads((d / 'layout.json').read_text())); ROOM['dir'] = d
    if ROOM.get('timer'):                     # the round timer goes where Soaad put it in Canva
        cabin.RING = tuple(ROOM['timer'])
    hog = next(i for i in ROOM['items'] if i.get('hog'))
    clip, crop, size = CLIPS['focus']; bb = hog_box(clip, crop)
    s = hog['width'] / (bb[2] - bb[0])
    CLIPS['focus'] = (clip, crop, (round(crop[0] * s), round(crop[1] * s)))
    HOGPOS['focus'] = (round(hog['left'] - bb[0] * s), round(hog['top'] - bb[1] * s))
    # on the sofa in the breaks: same spot, standing on the same floor line, scaled like in the cabin
    sb = s * (441 / 712) / (390 / 540)
    for kind in ('break', 'hello'):
        clip, crop, _ = CLIPS[kind]; bb = hog_box(clip, crop)
        CLIPS[kind] = (clip, crop, (round(crop[0] * sb), round(crop[1] * sb)))
    clip, crop, _ = CLIPS['break']; bb = hog_box(clip, crop)
    cx = hog['left'] + hog['width'] / 2; bottom = hog['top'] + hog['height']
    HOGPOS['break'] = (round(cx - (bb[0] + bb[2]) / 2 * sb), round(bottom - bb[3] * sb))


def render(a, out):
    sh = os.environ.get('DS_SHAWL')
    if sh and (HERE / f'assets/hog/side-shawl-night-{sh}.webm').exists():
        CLIPS['focus'] = (HERE / f'assets/hog/side-shawl-night-{sh}.webm',) + CLIPS['focus'][1:]
    look = a.look
    if look.startswith('room-'):
        name, _, wall = look[5:].partition('-')       # room-r1 or room-r1-<wall> to try another wallpaper
        load_room(name); ROOM['wall'] = wall or ROOM['wall']; look = 'photo-' + ROOM['wall'] + '-clear'
    for k in ('nookp', 'nookn', 'nook', 'hearthp', 'hearthn', 'hearth', 'shelves2', 'shelves'):
        if look.endswith('_' + k):
            DECOR['kind'] = k; look = look[:-len(k) - 1]; break
    look, _, on = look.partition('_on_')
    try:
        _, rest = look.split('-', 1); wall, weather = rest.rsplit('-', 1)
    except ValueError:
        raise SystemExit('photo cabin looks: photo-<wall>-<rain|snow|clear>')
    if weather not in ('rain', 'snow', 'clear'):
        raise SystemExit('photo cabin weather: rain, snow or clear')
    snow = weather == 'snow'; tmp = Path(tempfile.mkdtemp())
    build(wall, snow, tmp, weather == 'clear')
    if on.endswith('_all'):
        on = on[:-4]; FRAME['all'] = bool(on)
    if on:      # window only: the plank wall becomes a colour or a plaid/photo; the timer stays in its corner
        frame_bg(on, tmp / 'frame_bg.png'); FRAME['bg'] = str(tmp / 'frame_bg.png')
    total = a.rounds * (a.focus + a.brk) - (a.brk if a.no_last_break else 0)
    length = {60: '1 hour', 90: '1.5 hours', 120: '2 hours', 150: '2.5 hours', 180: '3 hours', 210: '3.5 hours', 240: '4 hours'}.get(total, '')
    intro_lines = [(470, 96, 'study with me', 'ink', sp.FONT_TXT),
                   (590, 38, (length + '  ·  ' if length else '') + f'pomodoro {a.focus} / {a.brk}  ·  cozy cabin', 'soft', sp.FONT_TXT)]
    plain = str(tmp / 'plain.png'); Image.new('RGB', (W, H), sp.rgba(P['bg'])[:3]).save(plain)
    want = set(a.only.split(',')) if a.only else {'intro', 'focus', 'break', 'end', 'outro'}
    if a.stills:
        def save(im, n): im.convert('RGB').save(out / n, quality=88)
        p = Image.open(plain).convert('RGBA'); sp.card(P, intro_lines, tmp / 'i.png'); p.alpha_composite(Image.open(tmp / 'i.png')); save(p, 'intro.jpg')
        f = still(tmp, 'focus', 10); b = still(tmp, 'break', 6)
        im = f.copy(); im.alpha_composite(cabin.timer(.62, sp.mmss(a.focus * 37), 'focus', GLOW)); save(im, 'focus.jpg')
        im = b.copy(); im.alpha_composite(cabin.timer(.4, sp.mmss(a.brk * 24), 'break', GLOW)); save(im, 'break.jpg')
        im = f.copy(); im.alpha_composite(cabin.timer(1, 'done!', 'you did it', GLOW, True)); save(im, 'end.jpg')
        save(sp.outro_still(None, P, tmp, False), 'outro.jpg')
        if getattr(a, 'intro', 'card') == 'welcome':
            lines = welcome(a, tmp, out, length)
            w = still(tmp, 'hello', 2.0); w.alpha_composite(bubble(lines, [len(lines[0]), len(lines[1])]))
            save(w, 'intro.jpg'); (out / 'intro_voice.wav').unlink(missing_ok=True); a.intro_len = WELCOME_LEN
        return
    loops = {}
    for kind in ('focus', 'break'):
        if want & ({'focus', 'end'} if kind == 'focus' else {'break'}):
            rp.progress(f'Making the moving {kind} scene', 3 if kind == 'focus' else 12)
            loops[kind] = str(tmp / f'loop_{kind}.mp4'); base_loop(tmp, kind, loops[kind])
    if 'intro' in want and getattr(a, 'intro', 'card') != 'welcome':
        sp.card(P, intro_lines, tmp / 'i.png'); sp.fade_piece(plain, tmp / 'i.png', 6.5, str(out / 'intro.mp4'))
    if 'focus' in want:
        rp.progress('Adding the timer to the focus part', 22)
        rp.timer_piece_full(loops['focus'], cabin.frames(a.focus, 'focus', GLOW), a.focus * 60, str(out / 'focus.mp4'))
    if 'break' in want:
        rp.progress('Adding the timer to the break part', 70)
        rp.timer_piece_full(loops['break'], cabin.frames(a.brk, 'break', GLOW), a.brk * 60, str(out / 'break.mp4'))
    rp.progress('Making the opening and the ending', 85)
    if 'intro' in want and getattr(a, 'intro', 'card') == 'welcome':
        first = tmp / 'first_focus.png'
        rp.run(['ffmpeg', '-v', 'error', '-y', '-i', str(out / 'focus.mp4'), '-frames:v', '1', str(first)])
        welcome(a, tmp, out, length); welcome_piece(tmp, str(out / 'intro.mp4'), first); a.intro_len = WELCOME_LEN
    if 'end' in want:
        cabin.timer(1, 'done!', 'you did it', GLOW).save(tmp / 'end.png')
        rp.run(['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-i', loops['focus'], '-loop', '1', '-i', str(tmp / 'end.png'),
                '-filter_complex', '[0:v][1:v]overlay=format=auto,format=yuv420p', '-t', '5', *rp.ENC, str(out / 'end.mp4')])
    if 'outro' in want:
        OL = dict(ring=(960, 380, 380)); obg = str(tmp / 'obg.png'); sp.base_png(OL, P, obg)
        ol = str(tmp / 'loop_outro.mp4'); sp.hog_loop({'hog_speed': .8, 'night': True}, OL, obg, 'break', ol)
        sp.outro_card(P, OL, tmp / 'o.png'); sp.fade_piece(ol, tmp / 'o.png', 15, str(out / 'outro.mp4'), loop=True)
