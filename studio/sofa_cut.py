"""Lift the hedgehog off the desk in Soaad's app frames and sit her in the 3D armchair."""
import sys
from PIL import Image, ImageDraw, ImageFilter
BUD = '/home/claude/daftari-notes/assets/buddy/'
KEEP = [(100, 0), (275, 0), (275, 228), (245, 228), (213, 212), (205, 188), (175, 178), (140, 171), (100, 166)]
CUP = [(144, 148), (174, 148), (174, 176), (144, 176)]

def cutout(name, s):
    im = Image.open(BUD + name + '.png').convert('RGBA')
    m = Image.new('L', im.size, 0); d = ImageDraw.Draw(m); d.polygon(KEEP, fill=255); d.polygon(CUP, fill=0)
    m = m.filter(ImageFilter.GaussianBlur(.6))
    a = Image.composite(im.getchannel('A'), Image.new('L', im.size, 0), m); im.putalpha(a)
    im = im.crop(im.getbbox()) if False else im
    return im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)

def scene(name, out, s=2.6, ox=0, oy=0):
    chair = Image.open('/tmp/fcv/L_chair.png'); front = Image.open('/tmp/fcv/L_front.png')
    hog = cutout(name, s)
    canvas = Image.new('RGBA', chair.size, (0, 0, 0, 0)); canvas.alpha_composite(chair)
    x = round(380 - 175 * s + ox); y = round(360 - 60 * s + oy)
    canvas.alpha_composite(hog, (x, y)); canvas.alpha_composite(front)
    canvas.save(out)
    return canvas

if __name__ == '__main__':
    s, ox, oy = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
    c = scene('write2', '/tmp/sofa/test.png', s, ox, oy)
    bg = Image.new('RGBA', c.size, (150, 150, 150, 255)); bg.alpha_composite(c); bg.convert('RGB').resize((540, 540)).save('/tmp/sofa/test.jpg')
