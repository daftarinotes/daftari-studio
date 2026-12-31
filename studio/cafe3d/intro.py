"""A game-show style opening: two study spots side by side, a gold selector hops between them (tick, tick...),
slows down, lands on one (ding!), and the picked spot zooms up to full screen and the study session begins.
python intro.py <frames_dir> <out.mp4> <events.json> [pick] [other]
The last intro frame is loop frame 143 of the picked angle, so the study video carries on without a jump."""
import json, math, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
frames, out, evout = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
pick = sys.argv[4] if len(sys.argv) > 4 else 'photo'; other = sys.argv[5] if len(sys.argv) > 5 else 'far'
FONTS = Path(__file__).resolve().parent.parent / 'assets/fonts'
def font(s, n='ZenKakuGothicNew-Bold.ttf'): return ImageFont.truetype(str(FONTS / n), s)
W, H, FPS, LOOPN = 1920, 1080, 24, 144
LABEL = {'photo': "Sabri's corner", 'far': 'the whole café', 'portrait': 'up close with Sabri'}
CREAM, GOLD = (246, 236, 218), (236, 192, 104)
# the order the selector visits: starts fast, slows down, ends on the picked spot (left panel = A)
order = [pick, other]; t = .35; dt = .13; hops = []
while dt < .75: hops.append(t); t += dt; dt *= 1.17
if len(hops) % 2 == 0: hops.append(t); t += dt          # odd number of hops so it lands on A
LAND = t; ZOOM0, ZOOM1 = LAND + .9, LAND + 2.4; T = ZOOM1 + .05
NI = round(T * FPS)
def at_loop(name, i): return Image.open(frames / f'{name}_{(i - NI) % LOOPN:04d}.jpg').convert('RGB')
PW, PH = 860, 484; PA, PB = (70, 300), (990, 300)
bg0 = at_loop(other, 0).resize((W, H)).filter(ImageFilter.GaussianBlur(28))
bg0 = Image.blend(bg0, Image.new('RGB', (W, H), (24, 14, 8)), .55)
ss = lambda x: 0 if x <= 0 else 1 if x >= 1 else x * x * (3 - 2 * x)
tmp = Path(tempfile.mkdtemp()); events = []
for k, h in enumerate(hops): events.append({'t': h, 'kind': 'tick'})
events.append({'t': LAND, 'kind': 'ding'})
for i in range(NI):
    tt = i / FPS; im = bg0.copy(); d = ImageDraw.Draw(im, 'RGBA')
    sel = pick if sum(1 for h in hops if h <= tt) % 2 == 1 else other
    if tt < hops[0]: sel = None
    z = ss((tt - ZOOM0) / (ZOOM1 - ZOOM0))
    a = at_loop(pick, i); b = at_loop(other, i)
    # title
    ta = int(255 * (1 - z))
    if ta > 0:
        d.text((W // 2, 150), 'Pick your study spot', font=font(78), fill=(*CREAM, ta), anchor='mm')
        d.text((W // 2, 225), 'where will you study for the next hour?', font=font(40, 'ZenKakuGothicNew-Medium.ttf'), fill=(*GOLD, ta), anchor='mm')
    # panel B (fades away during the zoom)
    if z < 1:
        bi = b.resize((PW, PH)); 
        if tt > LAND: bi = Image.blend(bi, Image.new('RGB', (PW, PH), (20, 12, 8)), min(.55, (tt - LAND) * 1.2))
        mask = Image.new('L', (PW, PH), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, PW - 1, PH - 1), 26, fill=int(255 * (1 - z)))
        im.paste(bi, PB, mask); d = ImageDraw.Draw(im, 'RGBA')
        d.text((PB[0] + PW // 2, PB[1] + PH + 60), f'B   {LABEL.get(other, other)}', font=font(48), fill=(*CREAM, ta), anchor='mm')
        d.text((PA[0] + PW // 2, PA[1] + PH + 60), f'A   {LABEL.get(pick, pick)}', font=font(48), fill=(*CREAM, ta), anchor='mm')
    # panel A grows to full screen
    x0 = PA[0] * (1 - z); y0 = PA[1] * (1 - z); w = PW + (W - PW) * z; h = PH + (H - PH) * z
    ai = a.resize((round(w), round(h))); r = int(26 * (1 - z))
    mask = Image.new('L', ai.size, 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, ai.width - 1, ai.height - 1), r, fill=255)
    im.paste(ai, (round(x0), round(y0)), mask); d = ImageDraw.Draw(im, 'RGBA')
    # the gold selector
    if sel and z < .02:
        px, py = PA if sel == pick else PB
        glow = 0
        if tt >= LAND: glow = .5 + .5 * math.sin((tt - LAND) * 14)
        wdt = 10 + int(6 * glow)
        d.rounded_rectangle((px - 14, py - 14, px + PW + 13, py + PH + 13), 34, outline=(*GOLD, 255), width=wdt)
        if tt >= LAND:
            s = 1 + .25 * max(0, 1 - (tt - LAND) * 3)
            f = font(int(50 * s)); cx, cy = px + PW // 2, py + 52
            d.rounded_rectangle((cx - 120 * s, cy - 38 * s, cx + 120 * s, cy + 38 * s), int(36 * s), fill=(30, 18, 10, 215))
            d.text((cx, cy), 'picked!', font=f, fill=(*GOLD, 255), anchor='mm')
    im.save(tmp / f'i{i:04d}.jpg', quality=92)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', str(tmp / 'i%04d.jpg'), '-c:v', 'libx264', '-crf', '18', '-maxrate', '3M', '-bufsize', '6M',
                '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS), str(out)], check=True)
evout.write_text(json.dumps({'length': NI / FPS, 'events': events}))
print('intro', round(NI / FPS, 2), 's,', len(hops), 'hops')
