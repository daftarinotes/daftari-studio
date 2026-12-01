"""Render the reusable pieces for one look.

    python studio/render_pieces.py --look pastel-plaid --focus 25 --break 5 --out pieces/

Makes, in --out:
    intro.mp4    6.5 s   the "study with me" cutouts
    focus.mp4    N min   hedgehog + paper timer counting the focus minutes
    break.mp4    M min   the same with "break time" and a hopping tea mug
    end.mp4      5 s     "that's the hour, you did it!"
    outro.mp4    22 s    "thanks for studying with me"
    intro.json / outro.json   when each paper piece lands (for the pops)

Every piece uses the same video settings, so join.py can glue them
together without re-encoding. Pieces have no sound; join.py adds one
continuous ambience track with the bells and pops in the right places.
"""
import argparse, json, math, os, shutil, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

HERE = Path(__file__).resolve().parent
W, H, FPS = 1920, 1080, 24
# One set of encoder settings for every piece, so they can be joined.
ENC = ['-r', str(FPS), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-g', '48',
       '-pix_fmt', 'yuv420p', '-video_track_timescale', '24000', '-an', '-movflags', '+faststart']
# Where the timer sits: crop of the full frame, pasted at the right.
CROP, PASTE = (840, 660, 540, 240), (960, 183)
HOG_SIZE, HOG_AT = 785, (193, 134)


def run(cmd, **kw):
    print('+', ' '.join(str(c) for c in cmd)[:300], flush=True)
    return subprocess.run(cmd, check=True, **kw)


def load_look(name):
    d = HERE / 'looks' / name
    look = json.loads((d / 'look.json').read_text())
    look['dir'] = d
    return look


def make_background(look, path):
    """Fill 1920x1080: take a horizontal band of the photo (look.crop of
    its height), scale it to 1080 tall, and repeat it sideways with every
    other copy mirrored, so the plaid continues without a seam."""
    src = Image.open(look['dir'] / look['background']).convert('RGB')
    w, h = src.size
    bh = max(1, round(h * float(look.get('crop', 1.0))))
    y0 = (h - bh) // 2
    band = src.crop((0, y0, w, y0 + bh))
    s = H / bh
    band = band.resize((max(1, round(w * s)), H), Image.LANCZOS)
    bg = Image.new('RGB', (W, H))
    x, flip = 0, False
    while x < W:
        bg.paste(ImageOps.mirror(band) if flip else band, (x, 0))
        x += band.width
        flip = not flip
    bg = bg.filter(ImageFilter.UnsharpMask(radius=1.8, percent=45, threshold=2))
    bg.save(path)


def hog_loop(look, bg, out):
    """50 seconds of the hedgehog studying on the background (it loops)."""
    speed = float(look.get('hog_speed', 0.8))
    run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', str(FPS), '-i', bg,
         '-c:v', 'libvpx-vp9', '-i', str(HERE / 'assets/hog/hedgehog-transparent.webm'),
         '-filter_complex',
         f'[1:v]setpts=(PTS-STARTPTS)/{speed},fps={FPS},scale={HOG_SIZE}:{HOG_SIZE}:flags=lanczos,'
         f'trim=duration=50,setpts=PTS-STARTPTS[h];[0:v]trim=duration=50[b];'
         f'[b][h]overlay={HOG_AT[0]}:{HOG_AT[1]}:format=auto,format=yuv420p',
         '-t', '50', '-r', str(FPS), '-c:v', 'libx264', '-preset', 'slow', '-crf', '15',
         '-g', '1200', '-keyint_min', '1200', out])


class Browser:
    """Draws the paper cutouts in a headless browser (Playwright)."""

    def __init__(self, look):
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        self.b = self.pw.chromium.launch()
        keep = {k: look[k] for k in ('papers', 'ink_on_light', 'ink_on_dark', 'strip_ink') if k in look}
        keep['intro_line'] = look.get('intro_line', '')
        self.hash = '#' + json.dumps(keep).replace('#', '%23')

    def page(self, name, query=''):
        p = self.b.new_page(viewport={'width': W, 'height': H})
        p.goto((HERE / 'web' / name).as_uri() + query + self.hash)
        p.wait_for_timeout(1200)
        return p

    def close(self):
        self.b.close()
        self.pw.stop()


def timer_layers(br, out_dir, minutes, top, seed):
    """One transparent picture per minute value: top line, big number, 'minutes left'."""
    p = br.page('timer.html')
    for n in range(minutes, 0, -1):
        p.evaluate('([a,b,c,s])=>layer(a,b,c,s,230)',
                   [top, str(n), 'minute left' if n == 1 else 'minutes left', seed + n * 29])
        p.screenshot(path=str(out_dir / f'{n}.png'), omit_background=True)
    p.close()


def end_layer(br, path):
    p = br.page('timer.html')
    p.evaluate("()=>layer(\"that's the hour\",'you did it!','see you next session',4242,90)")
    p.screenshot(path=str(path), omit_background=True)
    p.close()


def shadow(im, off=(3, 5), blur=3, alpha=120):
    a = im.getchannel('A')
    sh = Image.new('RGBA', (im.width + 20, im.height + 20), (0, 0, 0, 0))
    s = Image.new('RGBA', im.size, (40, 25, 40, 0))
    s.putalpha(a.point(lambda v: v * alpha // 255))
    sh.alpha_composite(s, (10 + off[0], 10 + off[1]))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    sh.alpha_composite(im, (10, 10))
    return sh


def hex_rgb(c):
    c = c.lstrip('#')
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def timer_frames(look, layer_dir, minutes, sticker):
    """Yields one RGBA frame per second: the minute layer, a dotted line,
    and a sticker that steps along it once a second."""
    x0, x1, y = 690, 1230, 835
    dots = [hex_rgb(c) for c in look.get('dot_colors', ['#f6f0e2'])]
    line = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    rng = np.random.default_rng(7)
    for k in range(13):
        cx = x0 + k * (x1 - x0) / 12
        s = 12 if k % 3 else 18
        pc = Image.new('RGBA', (s + 8, s + 8), (0, 0, 0, 0))
        d = ImageDraw.Draw(pc)
        d.rounded_rectangle((1, 1, s + 6, s + 6), radius=4, fill=(255, 250, 243, 255))
        d.rounded_rectangle((3, 3, s + 4, s + 4), radius=3, fill=dots[k % len(dots)] + (255,))
        pc = shadow(pc.rotate(rng.uniform(-20, 20), expand=True, resample=Image.BICUBIC), off=(2, 3), blur=2)
        line.alpha_composite(pc, (int(cx - pc.width / 2), int(y - pc.height / 2)))
    if sticker == 'star':
        im = Image.open(HERE / 'assets/stickers/st_star.png').convert('RGBA').resize((74, 74), Image.LANCZOS)
        steps = [shadow(im.rotate(-s * 12, expand=True, resample=Image.BICUBIC)) for s in range(60)]
    else:
        im = Image.open(HERE / 'assets/stickers/st_tea.png').convert('RGBA').resize((80, 80), Image.LANCZOS)
        two = [shadow(im.rotate(a, expand=True, resample=Image.BICUBIC)) for a in (-6, 6)]
        steps = [two[s % 2] for s in range(60)]
    for m in range(minutes):
        base = Image.open(layer_dir / f'{minutes - m}.png').convert('RGBA')
        base.alpha_composite(line)
        for s in range(60):
            fr = base.copy()
            st = steps[s]
            cx = x0 + s * (x1 - x0) / 59
            fr.alpha_composite(st, (int(cx - st.width / 2), int(y - 40 - st.height / 2 + (-6 if s % 2 else 0))))
            yield fr


def timer_piece(loop, frames, seconds, out):
    """Hedgehog loop + timer frames (1 per second) -> one piece."""
    proc = subprocess.Popen(
        ['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-i', loop,
         '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', '1', '-i', '-',
         '-filter_complex',
         f'[1:v]fps={FPS},crop={CROP[0]}:{CROP[1]}:{CROP[2]}:{CROP[3]}[c];'
         f'[0:v][c]overlay={PASTE[0]}:{PASTE[1]}:format=auto:eof_action=pass,format=yuv420p',
         '-t', str(seconds), *ENC, out], stdin=subprocess.PIPE)
    try:
        for fr in frames:
            proc.stdin.write(fr.tobytes())
    except BrokenPipeError:
        pass
    proc.stdin.close()
    if proc.wait():
        raise SystemExit(f'ffmpeg failed for {out}')


def still_piece(loop, layer, seconds, out):
    run(['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-i', loop, '-loop', '1', '-i', str(layer),
         '-filter_complex',
         f'[1:v]format=rgba,crop={CROP[0]}:{CROP[1]}:{CROP[2]}:{CROP[3]}[c];'
         f'[0:v][c]overlay={PASTE[0]}:{PASTE[1]}:format=auto,format=yuv420p',
         '-t', str(seconds), *ENC, out])


def cutout_piece(br, mode, bg, seconds, frames_dir, out, json_out):
    """The intro or outro: paper pieces drawn at 12 steps a second on the background."""
    p = br.page('introoutro.html', f'?m={mode}')
    frames_dir.mkdir(parents=True, exist_ok=True)
    n = round(seconds * 12)
    for i in range(n):
        p.evaluate('t=>draw(t)', i / 12)
        p.screenshot(path=str(frames_dir / f'f{i:04d}.png'), omit_background=True)
    json_out.write_text(json.dumps(p.evaluate('()=>TINS()')))
    p.close()
    run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', str(FPS), '-i', bg,
         '-framerate', '12', '-i', str(frames_dir / 'f%04d.png'),
         '-filter_complex', f'[1:v]fps={FPS}[f];[0:v][f]overlay=format=auto:shortest=1,format=yuv420p',
         '-t', str(seconds), *ENC, out])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--look', required=True)
    ap.add_argument('--focus', type=int, default=25)
    ap.add_argument('--break', dest='brk', type=int, default=5)
    ap.add_argument('--out', required=True)
    ap.add_argument('--only', default='', help='comma list: intro,focus,break,end,outro')
    a = ap.parse_args()
    look = load_look(a.look)
    look.setdefault('intro_line', f'pomodoro {a.focus} / {a.brk}  ·  no music')
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    want = set(a.only.split(',')) if a.only else {'intro', 'focus', 'break', 'end', 'outro'}
    tmp = Path(tempfile.mkdtemp())
    bg = str(tmp / 'bg.png')
    make_background(look, bg)
    shutil.copy(bg, out / 'background.png')
    br = Browser(look)
    try:
        if 'intro' in want:
            cutout_piece(br, 'intro', bg, 6.5, tmp / 'intro', str(out / 'intro.mp4'), out / 'intro.json')
        if 'outro' in want:
            cutout_piece(br, 'outro', bg, 22, tmp / 'outro', str(out / 'outro.mp4'), out / 'outro.json')
        if want & {'focus', 'break', 'end'}:
            loop = str(tmp / 'loop50.mp4')
            hog_loop(look, bg, loop)
            if 'focus' in want:
                d = tmp / 'focus'; d.mkdir()
                timer_layers(br, d, a.focus, look.get('focus_label', 'focus time'), 7000)
                timer_piece(loop, timer_frames(look, d, a.focus, 'star'), a.focus * 60, str(out / 'focus.mp4'))
            if 'break' in want:
                d = tmp / 'break'; d.mkdir()
                timer_layers(br, d, a.brk, look.get('break_label', 'break time'), 9000)
                timer_piece(loop, timer_frames(look, d, a.brk, 'tea'), a.brk * 60, str(out / 'break.mp4'))
            if 'end' in want:
                end_layer(br, tmp / 'end.png')
                still_piece(loop, tmp / 'end.png', 5, str(out / 'end.mp4'))
    finally:
        br.close()
    (out / 'pieces.json').write_text(json.dumps(
        {'look': a.look, 'focus': a.focus, 'break': a.brk,
         'durations': {'intro': 6.5, 'focus': a.focus * 60, 'break': a.brk * 60, 'end': 5, 'outro': 22}}, indent=2))
    shutil.rmtree(tmp, ignore_errors=True)
    print('done:', out)


if __name__ == '__main__':
    main()
