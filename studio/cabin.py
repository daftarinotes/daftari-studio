"""The cozy cabin style: looking in from outside through a cabin window on a
rainy (or snowy) night. Inside, the hedgehog studies at her desk, seen from the
side, wrapped in a plaid shawl, with her lamp on. A big lamp glows, fairy lights
twinkle, the bookshelf is full, and the timer is a ring on the cabin wall.

Look names: cabin-rain, cabin-snow, cabin-clear (a calm night, no rain or snow).
"""
import base64, json, math, os, subprocess, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import render_pieces as rp
import simple as sp

HERE = Path(__file__).resolve().parent
W, H, FPS, LOOP = 1920, 1080, rp.FPS, 8
CLIP = HERE / 'assets/hog/side-shawl-night.webm'       # 1372x857 frames
HOG_CROP, HOG_SIZE, HOG_AT = (540, 720, 420, 100), (390, 520), (470, 436)
RING = (1690, 800, 300)
FAIRY = {'rain': ['#FFD27A', '#FF9E6B', '#FFE9B8'], 'snow': ['#FFD27A', '#FF6B6B', '#9FE0A0', '#FFE9B8']}
# palette for the intro, outro and timer text
P = {'bg': '#2A1D15', 'disc': '#3A2A1F', 'track': ['#FFFFFF', .2], 'acc': '#FFC978', 'ink': '#FFF4E2', 'soft': ['#FFF4E2', .8]}


def hexrgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def radial(cx, cy, r, color, alpha):
    y, x = np.mgrid[0:H, 0:W]; d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / r
    a = np.clip(1 - d, 0, 1) ** 2 * alpha
    arr = np.zeros((H, W, 4), np.uint8); arr[..., 0], arr[..., 1], arr[..., 2] = color; arr[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(arr, 'RGBA')


def scene_layers(pal, snow, tmp):
    """Render the room (back) and the wall with the window (front) once."""
    from playwright.sync_api import sync_playwright
    out = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
        p = b.new_page(viewport={'width': W, 'height': H})
        for layer in ('back', 'front'):
            p.goto((HERE / 'web/cozy3d.html').as_uri() + '?' + layer + '#' + json.dumps(dict(pal, snow=snow)).replace('#', '%23'))
            p.wait_for_timeout(700)
            u = p.evaluate('()=>{draw();return document.getElementById("view").toDataURL("image/png")}')
            path = tmp / f'{layer}.png'; path.write_bytes(base64.b64decode(u.split(',')[1])); out[layer] = path
            out['rect'] = p.evaluate('RECT')
        # rain or snow frames, one 8 s loop
        rd = tmp / 'rain'; rd.mkdir(exist_ok=True)
        p.goto((HERE / 'web/rain.html').as_uri() + '#' + json.dumps({'rect': out['rect'], 'snow': snow}))
        p.wait_for_timeout(300)
        for i in range(LOOP * FPS):
            u = p.evaluate(f'()=>{{draw({i / FPS});return document.getElementById("c").toDataURL("image/png")}}')
            (rd / f'f{i:05d}.png').write_bytes(base64.b64decode(u.split(',')[1]))
        out['rain'] = rd
        b.close()
    return out


def room_shade(R):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); w, h = R[2] - R[0], R[3] - R[1]
    y, x = np.mgrid[0:h, 0:w]; d = np.sqrt(((x - .15 * w) / w) ** 2 + ((y - .45 * h) / h) ** 2)
    a = np.clip((d - .35) * 1.1, 0, .55); arr = np.zeros((h, w, 4), np.uint8); arr[..., :3] = (40, 20, 10); arr[..., 3] = (a * 255).astype(np.uint8)
    im.paste(Image.fromarray(arr, 'RGBA'), (R[0], R[1])); return im


def glow_layer(glow):
    g = hexrgb(glow); im = radial(395, 500, 520, g, .55); im.alpha_composite(radial(395, 480, 190, (255, 240, 200), .55))
    for k, r in enumerate([240, 300, 360]):
        ring = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ring).ellipse((395 - r, 480 - r, 395 + r, 480 + r), outline=g + (40 - k * 10,), width=10)
        im.alpha_composite(ring.filter(ImageFilter.GaussianBlur(6)))
    return im


def fairy(R, t, colors):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(im)
    x0, x1, y0 = R[0] + 20, R[2] - 20, R[1] + 18; n = 22
    pts = [(x0 + (x1 - x0) * i / n, y0 + math.sin(i / n * math.pi * 3) ** 2 * 38 + 8) for i in range(n + 1)]
    g.line(pts, fill=(40, 30, 25, 200), width=2)
    gl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); gg = ImageDraw.Draw(gl)
    for i, (x, y) in enumerate(pts[1:-1]):
        c = hexrgb(colors[i % len(colors)]); tw = .55 + .45 * math.sin(2 * math.pi * (t / LOOP) * (1 + i % 3) + i * 1.7)
        gg.ellipse((x - 16, y - 6, x + 16, y + 26), fill=c + (int(110 * tw),)); g.ellipse((x - 6, y + 2, x + 6, y + 16), fill=c + (255,))
    return Image.alpha_composite(gl.filter(ImageFilter.GaussianBlur(9)), im)


def spill(R, glow):
    g = hexrgb(glow); w = R[2] - R[0] + 300; h = 260
    y, x = np.mgrid[0:h, 0:w]; a = np.clip(1 - y / h, 0, 1) ** 2 * .35 * np.clip(1 - np.abs(x - w / 2) / (w / 2), 0, 1) ** .5
    arr = np.zeros((h, w, 4), np.uint8); arr[..., :3] = g; arr[..., 3] = (a * 255).astype(np.uint8)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); im.paste(Image.fromarray(arr, 'RGBA'), (R[0] - 150, R[3] + 10)); return im


def grain():
    n = np.random.default_rng(1).normal(0, 1, (H, W))
    arr = np.zeros((H, W, 4), np.uint8); arr[..., :3] = np.where(n[..., None] > 0, 255, 0); arr[..., 3] = np.clip(np.abs(n) * 9, 0, 22).astype(np.uint8)
    return Image.fromarray(arr, 'RGBA')


def timer(frac, text, label, glow, done=False):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); cx, cy, d = RING
    g = ImageDraw.Draw(im); g.ellipse((cx - d / 2 + 16, cy - d / 2 + 16, cx + d / 2 - 16, cy + d / 2 - 16), fill=(14, 18, 26, 170))
    im.alpha_composite(sp.ring_img(d, frac, {'track': ['#FFFFFF', .2], 'acc': glow, 'bg': '#151B26'}), (cx - d // 2, cy - d // 2))
    g = ImageDraw.Draw(im)
    g.text((cx, cy - 8), text, font=sp.font(sp.FONT_NUM, 72 if len(text) <= 5 else 60), fill=(255, 244, 226, 255), anchor='mm')
    g.text((cx, cy + 52), label, font=sp.font(sp.FONT_TXT, 28), fill=(255, 244, 226, 210), anchor='mm')
    return im


def build_layers(snow, tmp):
    pal = json.loads((HERE / 'cabin/brown.json').read_text())
    L = scene_layers(pal, snow, tmp); R = L['rect']
    l0 = Image.new('RGBA', (W, H), (16, 22, 32, 255)); l0.alpha_composite(Image.open(L['back']).convert('RGBA'))
    l0.alpha_composite(room_shade(R)); l0.alpha_composite(glow_layer(pal['glow'])); l0.convert('RGB').save(tmp / 'L0.png')
    l2 = Image.open(L['front']).convert('RGBA'); l2.alpha_composite(spill(R, pal['glow'])); l2.save(tmp / 'L2.png')
    grain().save(tmp / 'grain.png')
    fd = tmp / 'fairy'; fd.mkdir(exist_ok=True)
    for i in range(LOOP * FPS):
        fairy(R, i / FPS, FAIRY['snow' if snow else 'rain']).save(fd / f'f{i:05d}.png')
    return pal, L


def base_loop(tmp, out, seconds=rp.STUDY_LOOP * 3):
    """The moving scene: 200 s is a whole number of the hedgehog's 50 s loop and the 8 s rain loop."""
    rp.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', str(FPS), '-i', str(tmp / 'L0.png'),
            '-stream_loop', '-1', '-c:v', 'libvpx-vp9', '-i', str(CLIP),
            '-stream_loop', '-1', '-framerate', str(FPS), '-i', str(tmp / 'fairy/f%05d.png'),
            '-loop', '1', '-framerate', str(FPS), '-i', str(tmp / 'L2.png'),
            '-stream_loop', '-1', '-framerate', str(FPS), '-i', str(tmp / 'rain/f%05d.png'),
            '-loop', '1', '-framerate', str(FPS), '-i', str(tmp / 'grain.png'),
            '-filter_complex',
            f'[1:v]setpts=(PTS-STARTPTS)/{rp.STUDY_SPEED},fps={FPS},crop={HOG_CROP[0]}:{HOG_CROP[1]}:{HOG_CROP[2]}:{HOG_CROP[3]},'
            f'scale={HOG_SIZE[0]}:{HOG_SIZE[1]}:flags=lanczos[h];[0:v][h]overlay={HOG_AT[0]}:{HOG_AT[1]}[a];'
            '[a][2:v]overlay[b];[b][3:v]overlay[c];[c][4:v]overlay[d];[d][5:v]overlay,format=yuv420p',
            '-t', str(seconds), '-r', str(FPS), '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-g', '2400', out])


def still(tmp, at=3.0):
    """One picture of the scene (for previews)."""
    f = tmp / 'hog.png'
    rp.run(['ffmpeg', '-v', 'error', '-y', '-c:v', 'libvpx-vp9', '-ss', str(at), '-i', str(CLIP), '-frames:v', '1', str(f)])
    im = Image.open(tmp / 'L0.png').convert('RGBA')
    c, s, a = HOG_CROP, HOG_SIZE, HOG_AT
    im.alpha_composite(Image.open(f).convert('RGBA').crop((c[2], c[3], c[2] + c[0], c[3] + c[1])).resize(s, Image.LANCZOS), a)
    im.alpha_composite(Image.open(tmp / 'fairy/f00031.png')); im.alpha_composite(Image.open(tmp / 'L2.png'))
    im.alpha_composite(Image.open(tmp / 'rain/f00031.png').convert('RGBA')); im.alpha_composite(Image.open(tmp / 'grain.png'))
    return im


def frames(minutes, label, glow):
    total = minutes * 60
    for s in range(total):
        left = total - s
        yield timer(left / total, sp.mmss(left), label, glow)


def render(a, out):
    global CLIP
    sh = __import__('os').environ.get('DS_SHAWL')
    if sh and (HERE / f'assets/hog/side-shawl-night-{sh}.webm').exists():
        CLIP = HERE / f'assets/hog/side-shawl-night-{sh}.webm'
    snow = a.look == 'cabin-snow'
    if a.look not in ('cabin-rain', 'cabin-snow', 'cabin-clear'):
        raise SystemExit('cabin looks: cabin-rain, cabin-snow, cabin-clear')
    tmp = Path(tempfile.mkdtemp())
    pal, L = build_layers(snow, tmp)
    if a.look == 'cabin-clear':      # same scene, nothing falling
        empty = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        for f in (tmp / 'rain').glob('f*.png'):
            empty.save(f)
    glow = pal['glow']
    total = a.rounds * (a.focus + a.brk) - (a.brk if a.no_last_break else 0)
    length = {60: '1 hour', 90: '1.5 hours', 120: '2 hours', 150: '2.5 hours', 180: '3 hours', 210: '3.5 hours', 240: '4 hours'}.get(total, '')
    intro_lines = [(470, 96, 'study with me', 'ink', sp.FONT_TXT),
                   (590, 38, (length + '  ·  ' if length else '') + f'pomodoro {a.focus} / {a.brk}  ·  cozy cabin', 'soft', sp.FONT_TXT)]
    plain = str(tmp / 'plain.png'); Image.new('RGB', (W, H), sp.rgba(P['bg'])[:3]).save(plain)
    want = set(a.only.split(',')) if a.only else {'intro', 'focus', 'break', 'end', 'outro'}
    if a.stills:
        def save(im, n): im.convert('RGB').save(out / n, quality=88)
        p = Image.open(plain).convert('RGBA'); sp.card(P, intro_lines, tmp / 'i.png'); p.alpha_composite(Image.open(tmp / 'i.png')); save(p, 'intro.jpg')
        base = still(tmp)
        for name, fr, txt, lab, done in (('focus', .62, sp.mmss(a.focus * 37), 'focus', False), ('break', .4, sp.mmss(a.brk * 24), 'break', False), ('end', 1, 'done!', 'you did it', True)):
            im = base.copy(); im.alpha_composite(timer(fr, txt, lab, glow)); save(im, f'{name}.jpg')
        save(sp.outro_still(None, P, tmp, False), 'outro.jpg')
        return
    loop = str(tmp / 'loop.mp4')
    if want & {'focus', 'break', 'end'}:
        base_loop(tmp, loop)
    if 'intro' in want:
        sp.card(P, intro_lines, tmp / 'i.png'); sp.fade_piece(plain, tmp / 'i.png', 6.5, str(out / 'intro.mp4'))
    if 'focus' in want:
        rp.timer_piece_full(loop, frames(a.focus, 'focus', glow), a.focus * 60, str(out / 'focus.mp4'))
    if 'break' in want:
        rp.timer_piece_full(loop, frames(a.brk, 'break', glow), a.brk * 60, str(out / 'break.mp4'))
    if 'end' in want:
        timer(1, 'done!', 'you did it', glow).save(tmp / 'end.png')
        rp.run(['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-i', loop, '-loop', '1', '-i', str(tmp / 'end.png'),
                '-filter_complex', '[0:v][1:v]overlay=format=auto,format=yuv420p', '-t', '5', *rp.ENC, str(out / 'end.mp4')])
    if 'outro' in want:
        OL = dict(ring=(960, 380, 380)); obg = str(tmp / 'obg.png'); sp.base_png(OL, P, obg)
        ol = str(tmp / 'loop_outro.mp4'); sp.hog_loop({'hog_speed': .8, 'night': True}, OL, obg, 'break', ol)
        sp.outro_card(P, OL, tmp / 'o.png'); sp.fade_piece(ol, tmp / 'o.png', 15, str(out / 'outro.mp4'), loop=True)
