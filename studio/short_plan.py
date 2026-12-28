"""A vertical Short (1080x1920): "plan your first week of 2027". A planner page fills in line by line
with ticks while Sabri studies in Soaad's R1 room (morning light, sprig wallpaper) below.
Run: python studio/short_plan.py out.mp4"""
import sys, math, subprocess, tempfile, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
import render_pieces as rp, photocabin as pc, simple as sp

W, H, FPS = 1080, 1920, 24
INK, RED, SOFT, PAPER = (92, 52, 34), (184, 92, 84), (130, 100, 80), (253, 250, 243)
ROWS = [('Study slot', 'every day 18:00 – 20:00, at my desk'),
        ('Top 3 a day', '1. chapter 4   2. 20 flashcards   3. past paper'),
        ('Sunday review', "go over the week, list what I still don't get"),
        ('Mistake book', 'every wrong answer + why'),
        ('No zero days', 'at least 15 minutes, even on busy days')]
T_HEAD, T_ROW0, T_ROW, T_SAVE, T_END, LEN = 1.6, 3.4, 4.4, 26.2, 31.0, 36.0
PX, PY, PW, PH = 70, 240, 940, 900          # the planner page


def f(b, s): return sp.font(sp.FONT_NUM if b else sp.FONT_TXT, s)


def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def plate(tmp):
    """The room for the bottom: R1 in morning light, without Sabri (she is laid over from her clip)."""
    pc.load_room('r1'); pc.ROOM['wall'] = 'sprig-paper'; pc.build('sprig-paper', False, tmp, True)
    room = Image.open(tmp / 'room_focus.png').convert('RGBA')
    room = ImageEnhance.Brightness(room).enhance(1.08)
    beam = Image.new('RGBA', room.size, (0, 0, 0, 0)); d = ImageDraw.Draw(beam)
    for a, b in ((300, 560), (640, 820), (940, 1060)):
        d.polygon([(a, 0), (b, 0), (b + 520, 1080), (a + 520, 1080)], fill=(255, 236, 190, 34))
    room.alpha_composite(beam.filter(ImageFilter.GaussianBlur(30)))
    bg = Image.new('RGB', (W, H), (246, 240, 230))
    cut = room.crop((0, 180, 1080, 1080)).convert('RGB'); bg.paste(cut, (0, H - 900))
    sh = Image.new('RGBA', (W, 60), (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle((0, 0, W, 60), fill=(246, 240, 230, 255))
    fade = Image.linear_gradient('L').resize((W, 60)).point(lambda v: 255 - v); sh.putalpha(fade)
    bg = bg.convert('RGBA'); bg.alpha_composite(sh, (0, H - 900)); bg.convert('RGB').save(tmp / 'plate.png')
    x, y = pc.hp('focus'); return x, y - 180 + (H - 900), pc.CLIPS['focus']


def page(t):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    a = ease(t / .6)
    d.text((W / 2, 150 - 30 * (1 - a)), 'plan your first week of 2027', font=f(True, 62), fill=INK + (int(255 * a),), anchor='mm')
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((PX + 12, PY + 16, PX + PW + 12, PY + PH + 16), 26, fill=(40, 25, 15, 90))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10))); d = ImageDraw.Draw(im)
    d.rounded_rectangle((PX, PY, PX + PW, PY + PH), 26, fill=PAPER + (255,), outline=(150, 120, 96, 255), width=4)
    for i in range(8):
        d.ellipse((PX - 14, PY + 60 + i * 92, PX + 14, PY + 88 + i * 92), fill=(150, 130, 110, 255))
    head = 'MY WEEK  ·  Jan 4 – 10'
    k = int(len(head) * ease((t - T_HEAD) / .9))
    d.text((PX + 60, PY + 70), head[:k], font=f(True, 48), fill=INK, anchor='lm')
    if t > T_HEAD + .6:
        d.line((PX + 60, PY + 118, PX + 60 + (PW - 120) * ease((t - T_HEAD - .6) / .5), PY + 118), fill=RED, width=4)
    y = PY + 185
    for i, (title, sub) in enumerate(ROWS):
        t0 = T_ROW0 + i * T_ROW
        if t >= t0:
            d.rounded_rectangle((PX + 60, y - 24, PX + 108, y + 24), 8, outline=INK, width=4)
            w = ease((t - t0) / 1.1)                      # the words appear left to right, like writing
            txt = Image.new('RGBA', (PW - 160, 110), (0, 0, 0, 0)); td = ImageDraw.Draw(txt)
            td.text((0, 22), title, font=f(True, 46), fill=INK, anchor='lm'); td.text((0, 74), sub, font=f(False, 31), fill=SOFT, anchor='lm')
            m = Image.new('L', txt.size, 0); ImageDraw.Draw(m).rectangle((0, 0, int(txt.width * w), txt.height), fill=255)
            txt.putalpha(Image.composite(txt.getchannel('A'), m, m)); im.alpha_composite(txt, (PX + 135, y - 30))
            c = ease((t - t0 - 1.6) / .35)               # then the tick
            if c > 0:
                p0, p1, p2 = (PX + 69, y), (PX + 82, y + 14), (PX + 104, y - 18)
                if c < .45:
                    q = c / .45; d.line([p0, (p0[0] + (p1[0] - p0[0]) * q, p0[1] + (p1[1] - p0[1]) * q)], fill=RED, width=8)
                else:
                    q = (c - .45) / .55; d.line([p0, p1, (p1[0] + (p2[0] - p1[0]) * q, p1[1] + (p2[1] - p1[1]) * q)], fill=RED, width=8, joint='curve')
        y += 128
    if t > T_SAVE:
        a = ease((t - T_SAVE) / .6)
        d.rounded_rectangle((PX + 60, PY + PH - 92, PX + PW - 60, PY + PH - 30), 30, fill=(184, 92, 84, int(255 * a)))
        d.text((W / 2, PY + PH - 61), 'save this for Jan 4  ·  which one will you start?', font=f(False, 32), fill=(255, 246, 236, int(255 * a)), anchor='mm')
    if t > T_END:                                         # the last seconds: a card over everything
        a = ease((t - T_END) / .7)
        ov = Image.new('RGBA', (W, H), (246, 240, 230, int(235 * a))); od = ImageDraw.Draw(ov)
        od.text((W / 2, 760), 'study with me', font=f(False, 54), fill=INK + (int(255 * a),), anchor='mm')
        od.text((W / 2, 860), '3 hours · rain + fireplace', font=f(True, 64), fill=INK + (int(255 * a),), anchor='mm')
        od.rounded_rectangle((W / 2 - 330, 960, W / 2 + 330, 1070), 55, fill=(92, 52, 34, int(255 * a)))
        od.text((W / 2, 1015), 'watch it on my channel', font=f(False, 40), fill=(255, 240, 220, int(255 * a)), anchor='mm')
        od.text((W / 2, 1180), 'Daftari Notes  ·  my handwriting notebook app', font=f(False, 32), fill=SOFT + (int(255 * a),), anchor='mm')
        im.alpha_composite(ov)
    return im


def audio(tmp, out):
    sr = 48000; n = int(LEN * sr)
    def load(name, gain):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(rp.HERE / 'assets/sound' / name), '-t', str(LEN), '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'],
                             capture_output=True).stdout
        a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768; a = np.pad(a, (0, max(0, n - len(a))))[:n]
        return a * gain
    mix = load('rain.m4a', .22) + load('fireplace.m4a', .18) + load('brown.m4a', .08)
    rng = np.random.default_rng(1)
    def tick(at):                                         # a soft pencil tick: two short scratches
        for k, (d0, L) in enumerate(((0, .05), (.09, .08))):
            s = int((at + d0) * sr); m = int(L * sr); env = np.sin(np.linspace(0, np.pi, m)) ** 2
            nz = rng.normal(0, 1, m); nz = np.convolve(nz, np.ones(6) / 6, 'same')
            mix[s:s + m] += nz * env * .16
    for i in range(len(ROWS)):
        tick(T_ROW0 + i * T_ROW + 1.6)
    s = int(T_END * sr); m = int(2.5 * sr); tt = np.arange(m) / sr
    mix[s:s + m] += (np.sin(2 * np.pi * 880 * tt) + .5 * np.sin(2 * np.pi * 1320 * tt)) * np.exp(-tt * 2.2) * .08
    fade = np.ones(n); fi = int(.8 * sr); fo = int(2.5 * sr); fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
    mix = np.clip(mix * fade, -1, 1)
    with wave.open(str(out), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mix * 32767).astype(np.int16).tobytes())


def main(out):
    tmp = Path(tempfile.mkdtemp()); hx, hy, (clip, (cw, ch, cx, cy), (sw, sh)) = plate(tmp)
    fr = tmp / 'p'; fr.mkdir(); last = None
    for i in range(int(LEN * FPS)):
        im = page(i / FPS); key = im.tobytes()
        if key == last:
            (fr / f'{i:05d}.png').hardlink_to(fr / f'{i - 1:05d}.png')
        else:
            im.save(fr / f'{i:05d}.png', compress_level=1); last = key
    audio(tmp, tmp / 'a.wav')
    rp.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', str(FPS), '-i', str(tmp / 'plate.png'),
            '-stream_loop', '-1', '-c:v', 'libvpx-vp9', '-i', str(clip),
            '-framerate', str(FPS), '-i', str(fr / '%05d.png'), '-i', str(tmp / 'a.wav'),
            '-filter_complex', f'[1:v]setpts=(PTS-STARTPTS)/{rp.STUDY_SPEED},fps={FPS},crop={cw}:{ch}:{cx}:{cy},scale={sw}:{sh}:flags=lanczos[h];'
                               f'[0:v][h]overlay={hx}:{hy}[a];[a][2:v]overlay,format=yuv420p[v]',
            '-map', '[v]', '-map', '3:a', '-t', str(LEN), '-r', str(FPS), '-c:v', 'libx264', '-preset', 'medium', '-crf', '19',
            '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', out])


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'short_plan.mp4')
