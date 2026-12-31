"""Three thumbnail options for the café study video (1280x720)."""
import sys; sys.path.insert(0, '/tmp/cafe'); import filters
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
F = '/home/claude/daftari-studio/studio/assets/fonts/'
def font(n, s): return ImageFont.truetype(F + n, s)
W, H = 1280, 720
hero = filters.cozy(Image.open('/tmp/cafe/t_hero.png').convert('RGB'))
far = filters.cozy(Image.open('/tmp/cafe/t_far.png').convert('RGB'))
CREAM, GOLD, DARK = (246, 236, 218), (232, 190, 110), (40, 26, 18)
def fit(im, w, h, fx=.5, fy=.5):
    s = max(w / im.width, h / im.height); im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = round((im.width - w) * fx); y = round((im.height - h) * fy); return im.crop((x, y, x + w, y + h))
def shadow_text(d, xy, t, f, fill, anchor='mm', sh=3):
    d.text((xy[0] + sh, xy[1] + sh), t, font=f, fill=(0, 0, 0, 140), anchor=anchor); d.text(xy, t, font=f, fill=fill, anchor=anchor)

# A: words on the left, the café through a big window on the right (the layout that works best on the channel)
a = Image.new('RGB', (W, H)); g = np.zeros((H, 420, 3), np.uint8)
rng = np.random.default_rng(2)
for y in range(H):
    band = (y // 90) % 2
    g[y] = np.array([62, 40, 26]) + (8 if band else 0) + rng.integers(-4, 5, 3)
grain = (np.sin(np.linspace(0, 60, 420))[None, :, None] * 5 + rng.normal(0, 3, (H, 420, 1))).astype(np.int16)
a.paste(Image.fromarray(np.clip(g.astype(np.int16) + grain, 0, 255).astype(np.uint8)), (0, 0))
win = fit(hero, 790, 600, .5, .45)
fr = Image.new('RGB', (850, 680), (31, 58, 44)); fr.paste(win, (30, 50)); d = ImageDraw.Draw(fr)
d.rectangle((0, 0, 849, 40), fill=(31, 58, 44)); d.text((425, 22), 'Daftari Café', font=font('Caladea-Bold.ttf', 30), fill=GOLD, anchor='mm')
d.rectangle((0, 0, 849, 679), outline=(20, 36, 28), width=6)
a.paste(fr, (410, 20)); d = ImageDraw.Draw(a, 'RGBA')
zb = 'ZenKakuGothicNew-Bold.ttf'
shadow_text(d, (210, 225), '1 hour', font(zb, 92), CREAM)
shadow_text(d, (210, 335), 'cozy café', font(zb, 64), GOLD)
shadow_text(d, (210, 430), 'study with me', font(zb, 40), CREAM)
shadow_text(d, (210, 485), 'café sounds', font(zb, 40), CREAM)
d.rounded_rectangle((100, 545, 320, 605), 30, outline=GOLD, width=3); d.text((210, 575), 'deep focus', font=font(zb, 30), fill=GOLD, anchor='mm')
a.save('/home/claude/out/cafe-study-thumb-a.jpg', quality=93)

# B: the whole café, full screen, with a box like the bookshop thumbnail
b = fit(far, W, H, .5, .45); d = ImageDraw.Draw(b, 'RGBA')
d.rounded_rectangle((40, 560, 700, 700), 26, fill=(28, 44, 34, 225))
d.text((370, 610), '1 HOUR', font=font('Caladea-Bold.ttf', 62), fill=GOLD, anchor='mm')
d.text((370, 668), 'study in a cozy café', font=font('Caladea-Bold.ttf', 36), fill=CREAM, anchor='mm')
b.save('/home/claude/out/cafe-study-thumb-b.jpg', quality=93)

# C: Sabri big, the café soft behind, words on a warm shade on the left
c = fit(hero, W, H, .62, .5); sh = np.zeros((H, W), np.float32); x = np.linspace(1, 0, W)
sh[:] = np.clip((x - .45) / .55, 0, 1) ** 1.2 * .8
dark = Image.new('RGB', (W, H), (28, 16, 10)); c = Image.composite(dark, c, Image.fromarray((sh * 255).astype(np.uint8)))
d = ImageDraw.Draw(c, 'RGBA')
shadow_text(d, (40, 230), 'study with me', font(zb, 48), CREAM, 'lm')
shadow_text(d, (36, 320), '1 HOUR', font(zb, 110), GOLD, 'lm')
shadow_text(d, (40, 420), 'in a cozy café', font(zb, 48), CREAM, 'lm')
c.save('/home/claude/out/cafe-study-thumb-c.jpg', quality=93)
