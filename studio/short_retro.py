"""Retro game version of the 2027 study reset Short (1080x1920, vertical).
A handheld console: NEW GAME 2027, press START, then Sabri studies in the game room while five
study power-ups pop up one by one. Each is collected with the A button and drops into the inventory.
Ends with 2027 UNLOCKED fireworks. Run: python studio/short_retro.py out.mp4 [stills]"""
import sys, math, random, subprocess, tempfile, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import gameroom as g

W, H, FPS = 1080, 1920, 24
HERE = Path(__file__).resolve().parent
MONO = g.MONO
def F(s): return ImageFont.truetype(MONO, s)

LCDG = [(15, 56, 15), (48, 98, 48), (139, 172, 15), (155, 188, 15)]
WARM = [(40, 24, 20), (226, 120, 60), (255, 236, 170), (255, 205, 80)]   # the floating icon, in colour
GOLD, BLUE, INK = g.GOLD, g.BLUE, g.INK
CREAM, CREAM2, MAROON = (236, 226, 204), (214, 200, 174), (126, 46, 60)
ICONS = {
'clock':["....DDDDDD......","..DDBBBBBBDD....",".DBBBBDBBBBBD...",".DBBBBDBBBBBD...","DBBBBBDBBBBBBD..","DBBBBBDBBBBBBD..","DBBBBBDDDDBBBD..","DBBBBBBBBBBBBD..","DBBBBBBBBBBBBD..",".DBBBBBBBBBBD...",".DBBBBBBBBBBD...","..DDBBBBBBDD....","....DDDDDD......","................","................","................"],
'save':["DDDDDDDDDDDDDD..","DMMBBBBBBBBMMD..","DMMBBBBBBBBMMD..","DMMBBBBBBBBMMD..","DMMBBBBBBBBMMD..","DMMMMMMMMMMMMD..","DMMMMMMMMMMMMD..","DMMDDDDDDDDMMD..","DMMDLLLLLLDMMD..","DMMDLLDDLLDMMD..","DMMDLLDDLLDMMD..","DMMDLLLLLLDMMD..","DDDDDDDDDDDDDD..","................","................","................"],
'book':["..DDDDDDDDDDD...","..DMMMMMMMMMMD..","..DMBBBBBBBBMD..","..DMBDDDDDDBMD..","..DMBBBBBBBBMD..","..DMBDDDDDBBMD..","..DMBBBBBBBBMD..","..DMBDDDDBBBMD..","..DMBBBBBBBBMD..","..DMBBBBBBBBMD..","..DMMMMMMMMMMD..","..DLLLLLLLLLLD..","..DDDDDDDDDDDD..","................","................","................"],
'page':["..DDDDDDDDD.....","..DBBBBBBBDD....","..DBBBBBBBDBD...","..DBBBBBBBDDDD..","..DBBBBBBBBBBD..","..DBBBBBBBBBBD..","..DBBBBBBBBBBD..","..DBBBBBBBBDBD..","..DBBBBBBBDLDD..","..DBBBBBBDLDBD..","..DBBBBBDLDBBD..","..DBBBBBDDBBBD..","..DDDDDDDDDDDD..","................","................","................"],
'star':["......DD........","......DD........",".....DBBD.......",".....DBBD.......","DDDDDBBBBDDDDD..",".DBBBBBBBBBBD...","..DBBBBBBBBD....","...DBBBBBBD.....","...DBBBDBBBD....","..DBBBD.DBBBD...","..DBBD...DBBD...","..DDD.....DDD...","................","................","................","................"],
'flame':["......D.........",".....DLD........",".....DLLD.......","....DLLLD.......","...DLLBLLD..D...","...DLBBBLLDDLD..","..DLLBBBBLLLLD..","..DLBBBBBBLLLD..","..DLBBBBBBBLLD..","..DLLBBBBBBLD...","...DLLBBBBLLD...","....DDLLLLDD....","......DDDD......","................","................","................"]}

def icon(name, scale, pal=LCDG):
    col = {'D': pal[0], 'M': pal[1], 'L': pal[2], 'B': pal[3]}
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    for y, r in enumerate(ICONS[name]):
        for x, c in enumerate(r):
            if c in col: im.putpixel((x, y), col[c] + (255,))
    return im.resize((16 * scale, 16 * scale), Image.NEAREST)


HABITS = [('clock', 'A FIXED STUDY SLOT', 'same time, same place, every day'),
          ('star', 'TOP 3 A DAY', 'only three tasks. finish them first'),
          ('save', 'SUNDAY SAVE POINT', 'review the whole week on sunday'),
          ('book', 'MISTAKE BOOK', 'write every wrong answer + why'),
          ('flame', 'NO ZERO DAYS', 'even 15 minutes counts')]
T0, STEP = 2.2, 3.6
TEND = T0 + 5 * STEP
LEN = TEND + 4.6

# ---------- the console ----------
SX, SY, SW, SH = 90, 200, 900, 614              # the game screen
IX, IY, IW, IH = 150, 900, 780, 170             # the inventory LCD
DPAD = (250, 1390); BTN_A = (860, 1320); BTN_B = (690, 1430); SEL = (430, 1640); STA = (650, 1640)
SLOT, GAP = 120, 28


def slot_xy(i):
    x0 = IX + (IW - (5 * SLOT + 4 * GAP)) / 2
    return int(x0 + i * (SLOT + GAP)), IY + 40


def body():
    im = Image.new('RGB', (W, H), (246, 236, 220)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((46, 66, 1046, 1886), 70, fill=(190, 176, 150))              # shadow side
    d.rounded_rectangle((34, 50, 1034, 1870), 70, fill=CREAM)
    d.rounded_rectangle((60, 150, 1020, 860), 34, fill=(70, 66, 74))                  # screen bezel
    d.text((540, 108), 'STUDY WITH SABRI', font=F(40), fill=MAROON, anchor='mm')
    d.line((90, 108, 330, 108), fill=MAROON, width=4); d.line((750, 108, 990, 108), fill=MAROON, width=4)
    d.ellipse((76, 168, 96, 188), fill=(200, 40, 40))                                 # power light
    d.text((540, 838), 'DAFTARI NOTES', font=F(24), fill=(200, 196, 204), anchor='mm')
    d.rounded_rectangle((IX - 20, IY - 20, IX + IW + 20, IY + IH + 20), 24, fill=(70, 66, 74))
    d.rectangle((IX, IY, IX + IW, IY + IH), fill=LCDG[3])
    d.text((540, IY + IH + 52), 'INVENTORY', font=F(26), fill=MAROON, anchor='mm')
    # d-pad
    cx, cy = DPAD
    for dx, dy in ((0, 0),):
        d.rounded_rectangle((cx - 150, cy - 50, cx + 150, cy + 50), 16, fill=(60, 64, 76))
        d.rounded_rectangle((cx - 50, cy - 150, cx + 50, cy + 150), 16, fill=(60, 64, 76))
    d.ellipse((cx - 26, cy - 26, cx + 26, cy + 26), fill=(78, 82, 96))
    for a in range(4):
        ang = a * math.pi / 2; px, py = cx + math.cos(ang) * 110, cy + math.sin(ang) * 110
        pts = [(px + math.cos(ang) * 22, py + math.sin(ang) * 22), (px + math.cos(ang + 2.2) * 18, py + math.sin(ang + 2.2) * 18), (px + math.cos(ang - 2.2) * 18, py + math.sin(ang - 2.2) * 18)]
        d.polygon(pts, fill=(96, 100, 116))
    # A/B pad
    d.rounded_rectangle((620, 1270, 940, 1480), 100, fill=CREAM2)
    for (x, y), lab in ((BTN_A, 'A'), (BTN_B, 'B')):
        d.text((x + 70, y + 78), lab, font=F(34), fill=MAROON, anchor='mm')
    for (x, y), lab in ((SEL, 'SELECT'), (STA, 'START')):
        d.text((x, y + 56), lab, font=F(24), fill=MAROON, anchor='mm')
    for k in range(6):                                                                # speaker
        x = 760 + k * 36; d.line((x, 1700, x + 90, 1610), fill=CREAM2, width=12)
    return im


def buttons(d, pressA=0., pressStart=0.):
    for (x, y), p in ((BTN_A, pressA), (BTN_B, 0)):
        r = 62; o = int(8 * (1 - p))
        d.ellipse((x - r, y - r + 10, x + r, y + r + 10), fill=(90, 20, 36))
        d.ellipse((x - r, y - r + 10 - o, x + r, y + r + 10 - o), fill=(176, 40, 70) if p < .5 else (150, 30, 58))
        d.ellipse((x - r + 18, y - r + 22 - o, x - r + 44, y - r + 40 - o), fill=(220, 120, 140))
    for (x, y), p in ((SEL, 0), (STA, pressStart)):
        o = int(5 * (1 - p))
        d.rounded_rectangle((x - 70, y - 20 + 6, x + 70, y + 20 + 6), 20, fill=(40, 42, 50))
        d.rounded_rectangle((x - 70, y - 20 + 6 - o, x + 70, y + 20 + 6 - o), 20, fill=(84, 88, 102))


def press(t, at, dur=.28):
    u = (t - at) / dur
    return math.sin(u * math.pi) if 0 <= u <= 1 else 0.


# ---------- what's on the screen ----------
def newgame(t):
    im = Image.new('RGB', (SW, SH), INK); d = ImageDraw.Draw(im)
    d.text((SW / 2, 110), '- NEW GAME -', font=F(36), fill=BLUE, anchor='mm')
    d.text((SW / 2, 220), 'PLAYER: YOU', font=F(62), fill=GOLD, anchor='mm')
    d.text((SW / 2, 310), 'YEAR: 2027', font=F(62), fill=GOLD, anchor='mm')
    if int(t * 3) % 2 == 0 or t > 1.2:
        d.rectangle((SW / 2 - 200, 390, SW / 2 + 200, 456), outline=GOLD, width=4, fill=GOLD if t > 1.2 else INK)
        d.text((SW / 2, 423), 'PRESS START', font=F(36), fill=INK if t > 1.2 else GOLD, anchor='mm')
    d.text((SW / 2, 530), '5 study power-ups', font=F(30), fill=(200, 200, 200), anchor='mm')
    return im


def fireworks(t):
    im = Image.new('RGB', (SW, SH), INK); d = ImageDraw.Draw(im)
    cols = [(255, 214, 90), (120, 230, 255), (255, 120, 150), (160, 255, 140)]
    for j, (cx, cy, r, c, st) in enumerate([(180, 150, 110, 0, 0), (SW - 190, 140, 120, 1, .4), (SW / 2, 95, 80, 2, .8),
                                            (230, 330, 70, 3, 1.3), (SW - 220, 320, 75, 2, 1.7)]):
        u = (t - st) % 2.4 / 1.2
        if u > 1: continue
        for a in range(0, 360, 20):
            for k in (.45, .7, .95):
                rr = r * k * (1 - (1 - u) ** 2)
                x = cx + math.cos(math.radians(a)) * rr; y = cy + math.sin(math.radians(a)) * rr + u * u * 18
                sz = 8 if k < .9 else 6
                cc = tuple(int(v * (1 - u * .6)) for v in cols[c])
                d.rectangle((x - sz / 2, y - sz / 2, x + sz / 2, y + sz / 2), fill=cc)
    d.text((SW / 2, 420), '2027 UNLOCKED', font=F(80), fill=GOLD, anchor='mm')
    d.text((SW / 2, 490), 'save this for Jan 1  ·  which one first?', font=F(28), fill=(220, 220, 220), anchor='mm')
    d.text((SW / 2, 545), '3 hour study with me on my channel', font=F(26), fill=BLUE, anchor='mm')
    return im


def room_overlay(im, t):
    """The power-up floating in the room, and the dialog box at the bottom of the screen."""
    d = ImageDraw.Draw(im)
    k = int((t - T0) // STEP); lt = (t - T0) - k * STEP
    if k > 4: return
    name, title, sub = HABITS[k]
    if lt < .62:                                                    # the item bobs above Sabri until it is collected
        s = 9 if lt > .12 else 5
        ico = icon(name, s, WARM)
        x = SW / 2 + 140 - ico.width / 2; y = 150 + math.sin(lt * 9) * 6 - ico.height / 2
        if lt > .62: y -= (lt - .62) * 500; ico.putalpha(ico.getchannel('A').point(lambda v: int(v * max(0, 1 - (lt - .62) / .28))))
        # pixel sparkle
        for a in range(0, 360, 45):
            rr = 80 + (lt * 40) % 20
            px, py = SW / 2 + 140 + math.cos(math.radians(a + lt * 90)) * rr, 150 + math.sin(math.radians(a + lt * 90)) * rr
            d.rectangle((px - 4, py - 4, px + 4, py + 4), fill=GOLD)
        im.paste(ico, (int(x), int(y)), ico)
    if lt > .62:                                                    # dialog box
        a = min(1, (lt - .62) / .15)
        bx0, by0, bx1, by1 = 30, SH - 170, SW - 30, SH - 24
        box = Image.new('RGBA', (SW, SH), (0, 0, 0, 0)); bd = ImageDraw.Draw(box)
        bd.rectangle((bx0, by0, bx1, by1), fill=(12, 14, 20, int(235 * a)), outline=(255, 255, 255, int(255 * a)), width=5)
        bd.rectangle((bx0 + 8, by0 + 8, bx1 - 8, by1 - 8), outline=(120, 120, 140, int(255 * a)), width=2)
        n = int(max(0, lt - .7) * 40)                               # typed, like a game
        bd.text((bx0 + 30, by0 + 44), ('POWER-UP ' + str(k + 1) + ': ' + title)[:n], font=F(38), fill=GOLD + (int(255 * a),), anchor='lm')
        n2 = int(max(0, lt - 1.3) * 45)
        bd.text((bx0 + 30, by0 + 104), sub[:n2], font=F(30), fill=(230, 230, 230, int(255 * a)), anchor='lm')
        if lt > 2.2 and int(lt * 3) % 2 == 0:
            bd.polygon([(bx1 - 50, by1 - 36), (bx1 - 30, by1 - 36), (bx1 - 40, by1 - 24)], fill=(255, 255, 255, int(255 * a)))
        im.paste(Image.alpha_composite(im.convert('RGBA'), box).convert('RGB'))


def inventory(base, t):
    d = ImageDraw.Draw(base)
    got = sum(1 for k in range(5) if t >= T0 + k * STEP + .9)
    for i in range(5):
        x, y = slot_xy(i)
        d.rectangle((x, y, x + SLOT, y + SLOT - 30), outline=LCDG[0], width=5, fill=LCDG[2] if i < got else LCDG[3])
        if i < got:
            ico = icon(HABITS[i][0], 5); base.paste(ico, (x + (SLOT - ico.width) // 2, y + 5), ico)
    d.text((IX + IW - 16, IY + IH - 14), f'{got}/5', font=F(26), fill=LCDG[0], anchor='rs')
    # the icon dropping from the screen into its slot
    for k in range(5):
        u = (t - (T0 + k * STEP + .62)) / .3
        if 0 <= u <= 1:
            x1, y1 = slot_xy(k); x0, y0 = SX + SW / 2 + 140, SY + 120
            ico = icon(HABITS[k][0], 7, WARM)
            e = u * u
            x = x0 + (x1 + SLOT / 2 - x0) * e - ico.width / 2; y = y0 + (y1 + 40 - y0) * e - ico.height / 2
            base.paste(ico, (int(x), int(y)), ico)


# ---------- sound (soft chiptune) ----------
def audio(out):
    sr = 48000; n = int(LEN * sr)
    def load_s(name):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(HERE / 'assets/sound' / name), '-t', str(LEN), '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'], capture_output=True).stdout
        a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768; return np.pad(a, (0, max(0, n - len(a))))[:n]
    bed = load_s('rain.m4a') * .3 + load_s('fireplace.m4a') * .45 + load_s('brown.m4a') * .25
    bed *= .03 / max(1e-6, np.sqrt((bed ** 2).mean()))
    fx = np.zeros(n)
    def sq(f, L, g=1., decay=8):
        t_ = np.arange(int(L * sr)) / sr
        w = np.sign(np.sin(2 * np.pi * f * t_)) * .5 + np.sin(2 * np.pi * f * t_) * .5     # a rounded square, less harsh
        return w * np.exp(-t_ * decay) * g
    def put(at, sig):
        s = int(at * sr); e = min(n, s + len(sig)); fx[s:e] += sig[:e - s]
    put(1.2, sq(523, .12)); put(1.3, sq(784, .25))                                   # START
    for k in range(5):
        a = T0 + k * STEP
        put(a + .05, sq(660, .1, .5, 20))                                              # item pops up
        put(a + .62, sq(988, .08)); put(a + .7, sq(1319, .3))                          # coin
        for j in range(12):                                                             # dialog typing ticks
            put(a + .72 + j * .05, sq(1800, .015, .25, 60))
    for j, f in enumerate((523, 659, 784, 1047, 784, 1047)):                           # 2027 UNLOCKED jingle
        put(TEND + .3 + j * .13, sq(f, .3 if j < 5 else .6, .9, 6))
    mix = bed + fx * .05
    fade = np.ones(n); a, b = int(.4 * sr), int(1.8 * sr); fade[:a] = np.linspace(0, 1, a); fade[-b:] = np.linspace(1, 0, b)
    mix = np.clip(mix * fade, -1, 1)
    with wave.open(str(out), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mix * 32767).astype(np.int16).tobytes())


# ---------- frames ----------
def room_frames():
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-i', str(g.A / 'screen_loop.mp4'),
                          '-vf', f'fps={FPS},scale={SW}:{SH}:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(SW * SH * 3)
        if len(b) < SW * SH * 3: return
        yield Image.frombytes('RGB', (SW, SH), b)


def frame(t, base, room):
    im = base.copy(); d = ImageDraw.Draw(im)
    if t < 1.7:
        scr = newgame(t)
    elif t < TEND:
        scr = room.copy(); room_overlay(scr, t)
        if t < 2.0: scr = Image.blend(Image.new('RGB', (SW, SH), INK), scr, (t - 1.7) / .3)
    else:
        scr = fireworks(t - TEND)
        if t < TEND + .3: scr = Image.blend(room, scr, (t - TEND) / .3)
    scr = g.scanlines(scr, .95)
    im.paste(scr, (SX, SY))
    buttons(d, max(press(t, T0 + k * STEP + .5) for k in range(5)), press(t, 1.15))
    inventory(im, t)
    return im


def main(out, stills=None):
    base = body()
    rooms = room_frames()
    tmp = Path(tempfile.mkdtemp())
    if stills:
        rm = next(rooms)
        for t in stills: frame(t, base, rm).save(f'{out}_{t:.1f}.jpg', quality=88)
        return
    audio(tmp / 'a.wav')
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-i', str(tmp / 'a.wav'), '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p',
                            '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(int(LEN * FPS)):
        enc.stdin.write(frame(i / FPS, base, next(rooms)).tobytes())
    enc.stdin.close(); enc.wait()


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == 'stills':
        main(sys.argv[1], [0.6, 1.5, 3.0, 3.4, 4.6, 12.8, 20.5, 22.4])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else 'short_retro.mp4')
