"""A monstera leaf texture (with its splits and holes) for the café plants."""
import math
from PIL import Image, ImageDraw, ImageFilter
def monstera(w=800, h=900):
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, top, bot = w / 2, 40, h - 60
    pts = []
    for i in range(181):
        a = math.radians(i * 2)
        r = 1 - .15 * math.cos(a) ** 2
        pts.append((cx + math.sin(a) * w * .46 * r, (top + bot) / 2 - math.cos(a) * (bot - top) / 2 * (1 - .1 * math.sin(a) ** 4)))
    d.polygon(pts, fill=(44, 96, 52, 255))
    # the deep cuts from the edge towards the midrib
    for side in (-1, 1):
        for k in range(6):
            y0 = top + 120 + k * 115
            d.polygon([(cx + side * w * .5, y0 - 18), (cx + side * w * .5, y0 + 18), (cx + side * 70, y0 + 34 + k * 4), (cx + side * 62, y0 + 24 + k * 4)], fill=(0, 0, 0, 0))
        for k in range(4):
            y = top + 170 + k * 140; x = cx + side * 120
            d.ellipse((x - 14, y - 26, x + 14, y + 26), fill=(0, 0, 0, 0))
    d.line((cx, top + 20, cx, bot), fill=(110, 150, 80, 255), width=10)
    for k in range(7):
        y = top + 90 + k * 110
        for side in (-1, 1): d.line((cx, y + 30, cx + side * w * .42, y - 30), fill=(70, 120, 66, 255), width=4)
    shade = Image.linear_gradient('L').resize((w, h)).point(lambda v: 200 + v // 5)
    rgb = Image.composite(im, Image.new('RGBA', (w, h), (20, 50, 26, 255)), shade)
    rgb.putalpha(im.getchannel('A'))
    return rgb.filter(ImageFilter.GaussianBlur(.6))
if __name__ == '__main__':
    monstera().save('tex/monstera.png')
