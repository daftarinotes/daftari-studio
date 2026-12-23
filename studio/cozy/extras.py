"""Small optional things for the Cozy corner.

    logs        a woven basket of firewood on the floor by the fireplace (drawn in code)
    lamprose    a stained-glass table lamp with roses, on the side table (from Soaad's photo)
    lamppetal   a cream petal-shade stained-glass lamp (from Soaad's photo)
    lamptulip   an amber stained-glass lamp with a tulip pattern (from Soaad's photo)

Corner looks pick them with _x<name> (more than one is fine, e.g. _xlogs_xlamppetal).
The lamps are cut out of Soaad's photos in assets/cozy/lamps/; their shades glow softly.
(23 Dec: the wreath, framed picture, drawn lamp and curtains were taken out at Soaad's request.)"""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ON = set()
HERE = Path(__file__).resolve().parent.parent
INK = (0x2A, 0x1F, 0x1B, 255)


def window_extras(L, cx, my, x0, x1, top, bot):
    """Nothing on the window for now."""
    return


def _basket():
    rnd = random.Random(8); w, h = 420, 360; im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(7):                                     # logs, ends towards us
        x = 70 + k * 44 + rnd.uniform(-6, 6); y = 120 + (k % 2) * 30 + rnd.uniform(-8, 8); r = rnd.uniform(34, 42)
        d.rounded_rectangle((x - r, y - 90, x + r, y + 40), 18, fill=(0x6A, 0x44, 0x2A, 255), outline=INK, width=3)
        d.ellipse((x - r, y - 108, x + r, y - 70), fill=(0xD8, 0xB0, 0x7A, 255), outline=INK, width=3)
        d.ellipse((x - r * .45, y - 98, x + r * .45, y - 80), outline=(0xA8, 0x7A, 0x48, 255), width=3)
    d.rounded_rectangle((30, 160, w - 30, h - 10), 30, fill=(0xB8, 0x8A, 0x50, 255), outline=INK, width=5)
    for y in range(180, h - 20, 26):                       # the weave
        for x in range(46, w - 46, 40):
            d.arc((x + (y // 26 % 2) * 20, y - 8, x + 36 + (y // 26 % 2) * 20, y + 14), 200, 340, fill=(0x8E, 0x62, 0x34, 255), width=5)
    d.rounded_rectangle((20, 150, w - 20, 182), 14, fill=(0xC8, 0x98, 0x5C, 255), outline=INK, width=4)
    return im


def room_extras(im, P, warp, s=None):
    """Things in the room itself, placed with the camera P and bent into place with warp."""
    if 'logs' in ON:                                       # standing on the floor in the corner, facing us at an angle
        b = _basket(); u, v, wd, ht = .55, .6, .98, .86
        sh = Image.new('L', im.size, 0); x0, y0 = P(u - .05, v + .1, 0); x1, y1 = P(u + wd + .05, v + .1, 0)
        ImageDraw.Draw(sh).ellipse((x0, y0 - 16, x1, y1 + 16), fill=90)
        im.alpha_composite(Image.merge('RGBA', (*[Image.new('L', im.size, 10)] * 3, sh.filter(ImageFilter.GaussianBlur(12)))))
        warp(im, b, [P(u, v + .1, ht), P(u + wd, v + .1, ht), P(u + wd, v + .1, 0), P(u, v + .1, 0)])


LAMPS = {'lamprose': 'rose', 'lamppetal': 'petal', 'lamptulip': 'tulip'}


def table_lamp(d_im, x, y):
    """The chosen stained-glass lamp standing on the side table (x = its centre, y = the table top, screen pixels).
    A soft warm glow spreads around the shade, the shade itself is lit a little, and there's a pool of light on the table."""
    from PIL import ImageChops, ImageEnhance
    name = next((LAMPS[k] for k in LAMPS if k in ON), None)
    if not name: return
    lp = Image.open(HERE / f'assets/cozy/lamps/{name}.png').convert('RGBA')
    h = 305; w = int(lp.width * h / lp.height); lp = lp.resize((w, h), Image.LANCZOS)
    shade_h = int(h * .46)                                  # the top part is the glass shade: make it glow from inside
    top = lp.crop((0, 0, w, shade_h)); lit = ImageEnhance.Brightness(top).enhance(1.25); lit.putalpha(top.getchannel('A'))
    lp.paste(lit, (0, 0))
    W_, H_ = d_im.size; glow = Image.new('L', (W_ // 4, H_ // 4), 0); g = ImageDraw.Draw(glow)
    cx, cy = x / 4, (y - h + shade_h * .6) / 4
    g.ellipse((cx - 70, cy - 55, cx + 70, cy + 55), fill=150)
    g.ellipse((cx - 40, y / 4 - 6, cx + 40, y / 4 + 8), fill=120)          # light falling on the table top
    glow = glow.filter(ImageFilter.GaussianBlur(18)).resize((W_, H_), Image.BILINEAR)
    warm = Image.merge('RGB', [glow.point(lambda p, f=f: int(p * f)) for f in (1.0, .72, .42)])
    base = ImageChops.screen(d_im.convert('RGB'), warm).convert('RGBA'); d_im.paste(base, (0, 0))
    d_im.alpha_composite(lp, (int(x - w / 2), int(y - h + 6)))
