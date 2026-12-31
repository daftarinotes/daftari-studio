from PIL import Image, ImageFilter, ImageDraw, ImageEnhance, ImageOps
import sys
hog0 = Image.open('/tmp/cafe/hog/desk.png').convert('RGBA').crop((435, 123, 955, 770))
def warm(bg):
    """a soft warm vignette and a little glow, so the 3D looks cozier"""
    w, h = bg.size; v = Image.new('L', (w, h), 0); ImageDraw.Draw(v).ellipse((-w * .15, -h * .2, w * 1.15, h * 1.25), fill=255)
    v = v.filter(ImageFilter.GaussianBlur(160)); dark = Image.new('RGBA', (w, h), (30, 16, 8, 255))
    out = Image.composite(bg, Image.blend(bg, dark, .55), v)
    glow = out.filter(ImageFilter.GaussianBlur(24)); out = Image.blend(out, Image.composite(glow, out, glow.convert('L').point(lambda x: 255 if x > 170 else 0)), .25)
    return out
def comp(bgp, floor, head, flip, out):
    bg = Image.open(bgp).convert('RGBA')
    H = int((floor[1] - head[1]) * 1.02); hog = hog0.resize((int(hog0.width * H / hog0.height), H), Image.LANCZOS)
    hog = ImageEnhance.Brightness(hog).enhance(.95)
    if flip: hog = ImageOps.mirror(hog)
    x = floor[0] - hog.width // 2; y = floor[1] - H + 8
    e = Image.new('RGBA', (hog.width + 160, 140), (20, 10, 5, 0)); ImageDraw.Draw(e).ellipse((80, 50, hog.width + 80, 90), fill=(20, 10, 5, 120))
    bg.alpha_composite(e.filter(ImageFilter.GaussianBlur(16)), (x - 80, floor[1] - 70)); bg.alpha_composite(hog, (x, y))
    warm(bg).convert('RGB').save(out, quality=92)
comp('/tmp/cafe/final_focus.png', (875, 912), (873, 422), False, '/tmp/cafe/comp_focus.jpg')
comp('/tmp/cafe/final_close.png', (1075, 920), (1079, 398), True, '/tmp/cafe/comp_close.jpg')
