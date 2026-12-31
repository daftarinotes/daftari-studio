"""Picture "filters" for the café looks, done after the 3D render.
sitcom: like a 90s TV show on an old set: soft picture, lifted blacks, warm tungsten cast, a little colour bleed, tape grain.
disney: like an animated film: glowing highlights (bloom), warm light and cool shadows, richer colour, a soft vignette.
cozy: the warm vignette we already use."""
import sys, numpy as np
from PIL import Image, ImageFilter, ImageDraw
def vignette(im, k=.5, col=(30, 16, 8)):
    w, h = im.size; v = Image.new('L', (w, h), 0); ImageDraw.Draw(v).ellipse((-w * .15, -h * .2, w * 1.15, h * 1.25), fill=255)
    v = v.filter(ImageFilter.GaussianBlur(w / 12)); return Image.composite(im, Image.blend(im, Image.new('RGB', (w, h), col), k), v)
def bloom(im, thr=.72, rad=.025, amt=.55):
    a = np.asarray(im).astype(np.float32) / 255; L = a.max(2, keepdims=True)
    hi = Image.fromarray((np.clip((L - thr) / (1 - thr), 0, 1) * a * 255).astype(np.uint8))
    g = np.asarray(hi.filter(ImageFilter.GaussianBlur(im.width * rad))).astype(np.float32) / 255
    g2 = np.asarray(hi.filter(ImageFilter.GaussianBlur(im.width * rad * 3))).astype(np.float32) / 255
    return np.clip(1 - (1 - a) * (1 - amt * (g + .6 * g2)), 0, 1)
def sitcom(im):
    w, h = im.size; a = np.asarray(im.filter(ImageFilter.GaussianBlur(w / 1100))).astype(np.float32) / 255
    a = .04 + a * .92                                             # lifted blacks, softer whites (TV video range)
    a = a * np.array([1.06, 1.0, .86])                            # warm tungsten studio light
    lum = a.mean(2, keepdims=True); a = lum + (a - lum) * .95     # slightly faded colour
    r = np.roll(a[..., 0], 2, 1); b = np.roll(a[..., 2], -2, 1); a = np.dstack([r, a[..., 1], b])  # a little colour bleed
    a = 1 - (1 - a) * (1 - bloom(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), .8, .01, .3) * .35)
    rng = np.random.default_rng(7); a += rng.normal(0, .022, (h, w, 1))   # tape grain
    a[::2] *= .985                                                # faint scan lines
    return vignette(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), .25, (20, 14, 10))
def disney(im):
    a = bloom(im, .7, .02, .6)
    lum = a.mean(2, keepdims=True)
    a = a + (1 - lum) * np.array([-.03, .0, .05]) * (lum < .5) + lum * np.array([.04, .015, -.03])   # cool shadows, warm highlights
    lum = a.mean(2, keepdims=True); a = lum + (a - lum) * 1.18    # richer colour
    return vignette(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), .4, (25, 15, 30))
def cozy(im):
    return vignette(im, .55)

def romcom(im):
    """a 90s romcom on 35mm film: warm and golden, a soft glow around every light (like a mist filter),
    creamy highlights, gently lifted warm shadows, slightly softer greens, and fine film grain."""
    w, h = im.size
    a = np.asarray(im).astype(np.float32) / 255
    # halation: a wide soft glow from the bright parts, tinted warm, like a Pro-Mist filter on the lens
    L = a.max(2, keepdims=True); hi = np.clip((L - .55) / .45, 0, 1) * a
    hiI = Image.fromarray((hi * 255).astype(np.uint8))
    g = np.asarray(hiI.filter(ImageFilter.GaussianBlur(w * .012))).astype(np.float32) / 255
    g2 = np.asarray(hiI.filter(ImageFilter.GaussianBlur(w * .04))).astype(np.float32) / 255
    glow = (g * .7 + g2 * .6) * np.array([1.0, .78, .55])
    a = 1 - (1 - a) * (1 - glow * .7)
    a = a * .9 + np.asarray(im.filter(ImageFilter.GaussianBlur(w * .006))).astype(np.float32) / 255 * .1   # a touch of diffusion
    lum = a.mean(2, keepdims=True)
    a = a + (1 - lum) ** 3 * np.array([.06, .035, .0])          # shadows lifted toward warm brown, never black
    a = a * np.array([1.05, 1.0, .88])                           # golden tungsten warmth
    hsv_green = (a[..., 1] > a[..., 0]) & (a[..., 1] > a[..., 2])
    lum = a.mean(2, keepdims=True); sat = np.where(hsv_green[..., None], .8, 1.05)
    a = lum + (a - lum) * sat                                    # greens a little softer, skin and reds a little richer
    a = 1 - np.exp(-a * 1.15) * 1.0; a = a / (1 - np.exp(-1.15))  # soft film shoulder: highlights roll off creamy
    rng = np.random.default_rng(3)
    grain = np.asarray(Image.fromarray((rng.normal(128, 40, (h // 2, w // 2))).clip(0, 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)).astype(np.float32) / 255 - .5
    a = a + grain[..., None] * .05 * (1 - np.abs(lum - .5))       # film grain, strongest in the mid tones
    return vignette(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), .35, (40, 22, 10))

if __name__ == '__main__':
    src, look, out = sys.argv[1:4]
    globals()[look](Image.open(src).convert('RGB')).save(out, quality=92)
