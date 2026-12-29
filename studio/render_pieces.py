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
import argparse, json, math, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

HERE = Path(__file__).resolve().parent
W, H, FPS = 1920, 1080, 24
# One set of encoder settings for every piece, so they can be joined.
ENC = ['-r', str(FPS), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-g', '48',
       '-maxrate', '3M', '-bufsize', '6M',   # keeps a 3 h video near 4 GB (YouTube re-encodes to about this anyway)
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


def wallpaper(src, tile_h, mode):
    """Cover 1920x1080 with a wallpaper picture, one copy tile_h tall.
    repeat: the picture is a seamless tile, so it is just repeated.
    mirror: every other copy sideways is flipped (flip-flop) so the sides meet without a seam,
    and the rows overlap a little with a soft blend so the top and bottom meet gently too."""
    import numpy as np
    s = tile_h / src.height
    t = src.resize((max(1, round(src.width * s)), max(1, round(tile_h))), Image.LANCZOS)
    tw, th = t.size
    if mode == 'repeat':
        bg = Image.new('RGB', (W, H))
        for y in range(0, H, th):
            for x in range(0, W, tw):
                bg.paste(t, (x, y))
        return bg
    row = Image.new('RGB', (W + 2 * tw, th)); x, flip = 0, False
    while x < row.width:
        row.paste(ImageOps.mirror(t) if flip else t, (x, 0)); x += tw; flip = not flip
    ov = max(8, th // 12)                                  # the soft overlap between rows
    a = np.asarray(row).astype(np.float32); out = np.zeros((H + th, W, 3), np.float32)
    ramp = np.linspace(0, 1, ov, dtype=np.float32)[:, None, None]
    y, k = 0, 0
    while y < H:
        r = a[:, (k % 2) * (tw // 2):(k % 2) * (tw // 2) + W]             # shift each row half a copy so the joins don't line up
        if y == 0:
            out[:th] = r
        else:
            out[y:y + ov] = out[y:y + ov] * (1 - ramp) + r[:ov] * ramp
            out[y + ov:y + th] = r[ov:]
        y += th - ov; k += 1
    return Image.fromarray(out[:H, :W].clip(0, 255).astype('uint8'))


def make_background(look, path, scale=1.0):
    """Fill 1920x1080: take a horizontal band of the photo (look.crop of
    its height), scale it to 1080 tall, and repeat it sideways with every
    other copy mirrored, so the plaid continues without a seam.
    Wallpaper looks (look.tile = repeat or mirror) are tiled instead, one copy look.tile_h
    tall (times scale: the room walls use a smaller scale, as if seen from further away)."""
    src = Image.open(look['dir'] / look['background']).convert('RGB')
    if look.get('tile'):
        wallpaper(src, float(look.get('tile_h', H)) * scale, look['tile']).save(path)
        return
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


def hog_clip(kind, night=False):
    """The hedgehog clip for focus or break. A break clip (hedgehog resting
    with tea) is used if studio/assets/hog/break.webm exists; otherwise the
    break shows the studying hedgehog too."""
    d = HERE / 'assets/hog'
    if night:
        n = d / ('break-night.webm' if kind == 'break' else 'hedgehog-night.webm')
        if n.exists():
            return n
    if kind == 'break' and (d / 'break.webm').exists():
        return d / 'break.webm'
    return d / 'hedgehog-transparent.webm'


def clip_seconds(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


# The hedgehog studies slowly and steadily: slow, smooth motion catches the eye
# less than quick motion. 0.625 of the clip's pace makes her 40 s clip a 64 s
# loop, a whole number of the 8 s rain and fire loops. (Soaad, 16 Dec 2026.)
STUDY_SPEED = 0.625
STUDY_LOOP = 64


def hog_loop(look, bg, out, kind='focus'):
    """One pass of the hedgehog clip on the background (it loops)."""
    speed = STUDY_SPEED if kind == 'focus' else float(look.get('hog_speed', 0.8))
    clip = hog_clip(kind, look.get('night'))
    n = round(clip_seconds(clip) / speed, 2)
    run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', str(FPS), '-i', bg,
         '-c:v', 'libvpx-vp9', '-i', str(clip),
         '-filter_complex',
         f'[1:v]setpts=(PTS-STARTPTS)/{speed},fps={FPS},scale={HOG_SIZE}:{HOG_SIZE}:flags=lanczos,'
         f'trim=duration={n},setpts=PTS-STARTPTS[h];[0:v]trim=duration={n}[b];'
         f'[b][h]overlay={HOG_AT[0]}:{HOG_AT[1]}:format=auto,format=yuv420p',
         '-t', str(n), '-r', str(FPS), '-c:v', 'libx264', '-preset', 'slow', '-crf', '15',
         '-g', '1200', '-keyint_min', '1200', out])


def hog_still(look, bg, kind, at=3.0):
    """Background + one frame of the hedgehog, as a picture."""
    tmp = Path(tempfile.mkdtemp()) / 'h.png'
    run(['ffmpeg', '-v', 'error', '-y', '-c:v', 'libvpx-vp9', '-ss', str(at), '-i', str(hog_clip(kind, look.get('night'))),
         '-frames:v', '1', str(tmp)])
    im = Image.open(bg).convert('RGBA')
    h = Image.open(tmp).convert('RGBA').resize((HOG_SIZE, HOG_SIZE), Image.LANCZOS)
    im.alpha_composite(h, HOG_AT)
    return im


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


def end_layer(br, path, top="that's the session"):
    p = br.page('timer.html')
    p.evaluate("t=>layer(t,'you did it!','see you next session',4242,90)", top)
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


# ---------- progress for the studio page ----------
# The build writes progress/progress.json; the workflow copies it to the
# previews branch every minute or so, and the page shows a bar.
PROG = {'path': os.environ.get('PROGRESS_FILE'), 'done': 0}


def progress(stage, pct):
    if not PROG['path']:
        return
    Path(PROG['path']).parent.mkdir(parents=True, exist_ok=True)
    Path(PROG['path']).write_text(json.dumps({'stage': stage, 'pct': round(pct, 1), 'at': int(time.time())}))


INTRO_SRC = {}


def _count(frames, loop=None, out=None, full=True):
    """Count the timer pictures as they are made (one per second of video).
    The first picture of the first focus piece is kept for the scene intro."""
    first = out is not None and Path(out).name in ('focus.mp4', 'focus_1.mp4') and not INTRO_SRC
    for fr in frames:
        if first:
            INTRO_SRC.update(loop=loop, layer=fr.copy(), full=full); first = False
        PROG['done'] += 1
        total = int(os.environ.get('PROGRESS_TOTAL', 0))   # set by main (the styles import this file again)
        if total and PROG['done'] % 30 == 0:
            progress('Making the video', 3 + 85 * min(1, PROG['done'] / total))
        yield fr


def timer_piece(loop, frames, seconds, out):
    """Hedgehog loop + timer frames (1 per second) -> one piece."""
    frames = _count(frames, loop, out, False)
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


def timer_piece_full(loop, frames, seconds, out):
    """Like timer_piece, but the per-second pictures cover the whole frame."""
    frames = _count(frames, loop, out, True)
    proc = subprocess.Popen(
        ['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-i', loop,
         '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', '1', '-i', '-',
         '-filter_complex', f'[1:v]fps={FPS}[c];[0:v][c]overlay=0:0:format=auto:eof_action=pass,format=yuv420p',
         '-t', str(seconds), *ENC, out], stdin=subprocess.PIPE)
    try:
        for fr in frames:
            proc.stdin.write(fr.tobytes())
    except BrokenPipeError:
        pass
    proc.stdin.close()
    if proc.wait():
        raise SystemExit(f'ffmpeg failed for {out}')


# ---------- openings ----------
# card: the classic title card. scene: open straight on the moving scene with the
# timer ready, and "study with me" fading in and out on top. welcome: the hedgehog
# waves from her sofa and says hi in a bubble (Photo cabin; other styles use scene).
SCENE_LEN = 6.5


def title_layer(sub):
    from PIL import ImageDraw, ImageFont
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f1 = ImageFont.truetype(str(HERE / 'assets/fonts/ZenKakuGothicNew-Bold.ttf'), 84)
    f2 = ImageFont.truetype(str(HERE / 'assets/fonts/ZenKakuGothicNew-Bold.ttf'), 38)
    w = max(d.textlength('study with me', font=f1), d.textlength(sub, font=f2)) + 140
    box = (W / 2 - w / 2, 800, W / 2 + w / 2, 1020)
    d.rounded_rectangle(box, 40, fill=(22, 15, 12, 165))
    d.text((W / 2, 880), 'study with me', font=f1, fill=(255, 246, 232, 255), anchor='mm')
    d.text((W / 2, 965), sub, font=f2, fill=(244, 218, 170, 255), anchor='mm')
    return im


def scene_intro(sub, out, tmp):
    """6.5 s of the moving scene (no timer yet) with the title fading in and out on top."""
    src = INTRO_SRC or getattr(sys.modules.get('render_pieces'), 'INTRO_SRC', {})
    if not src:
        return False
    tmp = Path(tmp); title_layer(sub).save(tmp / 'title.png')
    run(['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-i', src['loop'],
         '-loop', '1', '-framerate', str(FPS), '-i', str(tmp / 'title.png'),
         '-filter_complex',
         f'[1:v]format=rgba,fade=in:st=0.3:d=0.8:alpha=1,fade=out:st=5.3:d=0.9:alpha=1[t];[0:v][t]overlay=format=auto,format=yuv420p',
         '-t', str(SCENE_LEN), *ENC, str(out)])
    return True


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


def stills(look, a, out, tmp, br, bg):
    """Quick preview: one picture of each piece, to approve before the
    full-length build."""
    def paste_layer(im, layer):
        c = layer.crop((CROP[2], CROP[3], CROP[2] + CROP[0], CROP[3] + CROP[1]))
        im.alpha_composite(c, PASTE)
        return im

    def cut(mode, t, name):
        p = br.page('introoutro.html', f'?m={mode}')
        p.evaluate('t=>draw(t)', t)
        p.screenshot(path=str(tmp / 'c.png'), omit_background=True)
        p.close()
        im = Image.open(bg).convert('RGBA')
        im.alpha_composite(Image.open(tmp / 'c.png').convert('RGBA'))
        im.convert('RGB').save(out / name, quality=88)

    cut('intro', 3.5, 'intro.jpg')
    for kind, mins, label, seed, sticker in (
            ('focus', a.focus, look.get('focus_label', 'focus time'), 7000, 'star'),
            ('break', a.brk, look.get('break_label', 'break time'), 9000, 'tea')):
        d = tmp / kind; d.mkdir()
        timer_layers(br, d, mins, label, seed)
        frames = timer_frames(look, d, mins, sticker)
        for _ in range(20):
            fr = next(frames)
        paste_layer(hog_still(look, bg, kind), fr).convert('RGB').save(out / f'{kind}.jpg', quality=88)
    end_layer(br, tmp / 'end.png', a.end_top)
    paste_layer(hog_still(look, bg, 'focus'), Image.open(tmp / 'end.png').convert('RGBA')).convert('RGB').save(out / 'end.jpg', quality=88)
    cut('outro', 15, 'outro.jpg')


def session_line(a):
    total = a.rounds * (a.focus + a.brk) - (a.brk if a.no_last_break else 0)
    length = {60: '1 hour', 90: '1.5 hours', 120: '2 hours', 150: '2.5 hours', 180: '3 hours', 210: '3.5 hours', 240: '4 hours'}.get(total, '')
    return length, (length + '  ·  ' if length else '') + f'pomodoro {a.focus} / {a.brk}'


def opening(a, out):
    """Swap the title card for the chosen opening. Returns the intro length."""
    a.intro_done = 'card'
    if getattr(a, 'intro_len', None):           # the style made its own (the welcome)
        a.intro_done = 'welcome'; return a.intro_len
    if a.intro == 'card':
        return 6.5
    sub = session_line(a)[1]
    if a.stills:
        if (out / 'focus.jpg').exists():
            im = Image.open(out / 'focus.jpg').convert('RGBA'); im.alpha_composite(title_layer(sub))
            im.convert('RGB').save(out / 'intro.jpg', quality=88)
        a.intro_done = 'scene'; return SCENE_LEN
    if scene_intro(sub, out / 'intro.mp4', tempfile.mkdtemp()):
        (out / 'intro.json').unlink(missing_ok=True)      # no paper pops without the paper card
        a.intro_done = 'scene'; return SCENE_LEN
    return 6.5


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--look', required=True)
    ap.add_argument('--focus', type=int, default=25)
    ap.add_argument('--break', dest='brk', type=int, default=5)
    ap.add_argument('--out', required=True)
    ap.add_argument('--only', default='', help='comma list: intro,focus,break,end,outro')
    ap.add_argument('--stills', action='store_true', help='only one picture per piece (quick preview)')
    ap.add_argument('--rounds', type=int, default=0, help='used only for the wording (1 hour, 2 hours)')
    ap.add_argument('--no-last-break', action='store_true')
    ap.add_argument('--intro', default='card', choices=['card', 'scene', 'welcome'], help='how the video opens')
    a = ap.parse_args()
    if not a.stills:
        # seconds of timer video to make: one focus piece (or one per round for the
        # calm progress screen) and one break piece
        per_round = a.look.startswith('calm-') and '_d' in a.look.split('-', 1)[1]
        os.environ['PROGRESS_TOTAL'] = str(((a.rounds if per_round else 1) * a.focus + a.brk) * 60)
        progress('Getting the scene ready', 1)
    # "_shawl<name>" anywhere in a look name: the hedgehog's shawl in another colour (make_shawls.py)
    import re as _re
    m = _re.search(r'_shawl([a-z]+)', a.look)
    if m:
        os.environ['DS_SHAWL'] = m.group(1); a.look = a.look.replace(m.group(0), '')
    # "-night" at the end of a look name: the hedgehog with the lamp on
    a.night = a.look.endswith('-night')
    # but "simple-corner-night" / "fire-corner-night" is the night colour with the lamp off
    if a.night and a.look.startswith(('simple-', 'fire-')) and a.look.count('-') < 3:
        a.night = False
    if a.night:
        a.look = a.look[:-len('-night')]
    if a.look.startswith('game-'):     # the game room: Sabri's 90s room on an old handheld console (gameroom.py)
        import gameroom
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        gameroom.render(a, out)
        return
    if a.look == 'cottagegame':        # the cottage on the oat console, NEW GAME 2027 (cottagegame.py)
        import cottagegame
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        cottagegame.render(a, out)
        return
    if a.look.startswith('greenhouse'):  # the greenhouse: plants grow over the whole video (greenhouse.py)
        import greenhouse
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        greenhouse.render(a, out)
        return
    if a.look.startswith('rings-'):    # Space Rings: the water ring toss toy (rings.py)
        import rings
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        rings.render(a, out)
        return
    if a.look.startswith('space-'):    # the space room: Sabri in a pixel spaceship on a navy handheld console (spaceship.py)
        import spaceship
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        spaceship.render(a, out)
        return
    if a.look.startswith('day-'):      # the full study day: its own pieces, order and sounds
        import fullday
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        fullday.render(a, out)
        return
    if a.look.startswith(('simple-', 'fire-', 'cabin-', 'calm-', 'photo-', 'corner-', 'room-', 'bookshop')):
        import simple
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        if a.look.startswith('cabin-'):
            import cabin
            cabin.render(a, out)
        elif a.look == 'bookshop':
            import bookshop
            bookshop.render(a, out)
        elif a.look.startswith(('photo-', 'room-')):
            import photocabin
            photocabin.render(a, out)
        elif a.look.startswith('corner-'):
            import corner
            corner.render(a, out)
        elif a.look.startswith('calm-'):
            import calm
            calm.render(a, out)
        else:
            simple.render(a, out)
        intro_len = opening(a, out)
        if not a.stills:
            (out / 'pieces.json').write_text(json.dumps(
                {'look': a.look, 'focus': a.focus, 'break': a.brk, 'intro_mode': a.intro_done,
                 'durations': {'intro': intro_len, 'focus': a.focus * 60, 'break': a.brk * 60, 'end': 5, 'outro': 15}}, indent=2))
        print('done:', out)
        return
    look = load_look(a.look)
    look['night'] = a.night
    total = a.rounds * (a.focus + a.brk) - (a.brk if a.no_last_break else 0)
    hours = {60: ('1 hour', "that's the hour"), 90: ('1.5 hours', "that's an hour and a half"), 120: ('2 hours', "that's two hours"),
             150: ('2.5 hours', "that's two and a half hours"), 210: ('3.5 hours', "that's three and a half hours"),
             180: ('3 hours', "that's three hours"), 240: ('4 hours', "that's four hours")}
    length, a.end_top = hours.get(total, ('', "that's the session"))
    look.setdefault('intro_line', (length + '  ·  ' if length else '') + f'pomodoro {a.focus} / {a.brk}  ·  no music')
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    want = set(a.only.split(',')) if a.only else {'intro', 'focus', 'break', 'end', 'outro'}
    tmp = Path(tempfile.mkdtemp())
    bg = str(tmp / 'bg.png')
    make_background(look, bg)
    shutil.copy(bg, out / 'background.png')
    br = Browser(look)
    if a.stills:
        try:
            stills(look, a, out, tmp, br, bg)
        finally:
            br.close()
        opening(a, out)
        (out / 'background.png').unlink()
        print('done:', out)
        return
    try:
        if 'intro' in want:
            cutout_piece(br, 'intro', bg, 6.5, tmp / 'intro', str(out / 'intro.mp4'), out / 'intro.json')
        if 'outro' in want:
            cutout_piece(br, 'outro', bg, 22, tmp / 'outro', str(out / 'outro.mp4'), out / 'outro.json')
        if want & {'focus', 'break', 'end'}:
            loop = str(tmp / 'loop.mp4')
            hog_loop(look, bg, loop)
            bloop = loop
            if 'break' in want and hog_clip('break', look.get('night')) != hog_clip('focus', look.get('night')):
                bloop = str(tmp / 'loop_break.mp4')
                hog_loop(look, bg, bloop, 'break')
            if 'focus' in want:
                d = tmp / 'focus'; d.mkdir()
                timer_layers(br, d, a.focus, look.get('focus_label', 'focus time'), 7000)
                timer_piece(loop, timer_frames(look, d, a.focus, 'star'), a.focus * 60, str(out / 'focus.mp4'))
            if 'break' in want:
                d = tmp / 'break'; d.mkdir()
                timer_layers(br, d, a.brk, look.get('break_label', 'break time'), 9000)
                timer_piece(bloop, timer_frames(look, d, a.brk, 'tea'), a.brk * 60, str(out / 'break.mp4'))
            if 'end' in want:
                end_layer(br, tmp / 'end.png', a.end_top)
                still_piece(loop, tmp / 'end.png', 5, str(out / 'end.mp4'))
    finally:
        br.close()
    intro_len = opening(a, out)
    (out / 'pieces.json').write_text(json.dumps(
        {'look': a.look, 'focus': a.focus, 'break': a.brk, 'intro_mode': a.intro_done,
         'durations': {'intro': intro_len, 'focus': a.focus * 60, 'break': a.brk * 60, 'end': 5, 'outro': 22}}, indent=2))
    shutil.rmtree(tmp, ignore_errors=True)
    print('done:', out)


if __name__ == '__main__':
    main()
