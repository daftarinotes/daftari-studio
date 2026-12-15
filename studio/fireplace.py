"""The fireplace style: a brick fireplace with a fire on its logs, coloured to
match the chosen colour (simple/palettes.json, "fire"), with the small hedgehog
ring and the countdown in the corner or along the bottom.

Look name: fire-<corner|bottom>-<colour>, e.g. fire-corner-forest.
"""
import base64, colorsys, json, os, shutil, tempfile
from pathlib import Path
from PIL import Image

import render_pieces as rp

HERE = Path(__file__).resolve().parent
LOOP = 8  # the fire repeats every 8 seconds
# where the fireplace picture goes (scale, x, y) for each timer layout
PLACE = {'corner': (1.0, -170, 0), 'bottom': (.85, 144, -62)}


def hearth_palette(P):
    F = P['fire']
    dark = sum(rp_hex(P['bg'])) / 3 < 110
    return {'outer': F['flame'][0], 'mid': F['flame'][1], 'inner': F['flame'][2], 'core': '#FFF6E0', 'glow': F['flame'][1],
            'brick': F['brick'][0], 'brick2': F['brick'][1], 'mortar': F['mortar'], 'stone': F['stone'],
            'wood': '#8A5A36' if dark else '#7A4E2E', 'wood2': '#5E3B22',
            'accent': F['flame'][0], 'metal': '#2E2A28',
            'books': [P['acc'], F['flame'][1], F['brick'][1], P['disc']],
            'sparks': [F['flame'][2], F['flame'][1], '#FFF6E0']}


def rp_hex(h):
    h = h.lstrip('#')
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def render_frames(P, out, seconds=LOOP, still_at=None):
    """Transparent 1920x1080 pictures of the fireplace, 24 a second."""
    from playwright.sync_api import sync_playwright
    out.mkdir(parents=True, exist_ok=True)
    pal = hearth_palette(P)
    times = [still_at] if still_at is not None else [i / rp.FPS for i in range(round(seconds * rp.FPS))]
    web = HERE / 'web'
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
        p = b.new_page(viewport={'width': 1920, 'height': 1080})
        p.goto((web / 'hearth3d.html').as_uri() + '?brick#' + json.dumps(pal).replace('#', '%23'))
        p.wait_for_timeout(800)
        for i, t in enumerate(times):
            url = p.evaluate(f'()=>{{draw({t});return document.getElementById("view").toDataURL("image/png")}}')
            (out / f'f{i:05d}.png').write_bytes(base64.b64decode(url.split(',')[1]))
        b.close()
    return out


def placed(img, layout):
    s, x, y = PLACE[layout]
    if s != 1:
        img = img.resize((round(1920 * s), round(1080 * s)), Image.LANCZOS)
    canvas = Image.new('RGBA', (1920, 1080), (0, 0, 0, 0))
    canvas.alpha_composite(img, (max(0, x), max(0, y)) if x >= 0 and y >= 0 else (0, 0)) if x >= 0 and y >= 0 else canvas.paste(img, (x, y), img)
    return canvas


def base_loop(look, L, layout, bg, frames_dir, kind, out, sp):
    """Background + fireplace (8 s loop) + hedgehog in the ring (its own loop).
    200 s is a whole number of both loops, so the result loops cleanly."""
    s, x, y = PLACE[layout]
    crop, (w, h), (hx, hy) = sp.hog_geom(L, kind)
    speed = rp.STUDY_SPEED if kind == 'focus' else float(look.get('hog_speed', 0.8))
    clip = rp.hog_clip(kind, look.get('night'))
    hog_len = round(rp.clip_seconds(clip) / speed, 2)
    total = 200 if abs(hog_len - 50) < .1 else hog_len if abs(hog_len / LOOP - round(hog_len / LOOP)) < .01 else hog_len * LOOP
    fw, fh = round(1920 * s / 2) * 2, round(1080 * s / 2) * 2
    rp.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', str(rp.FPS), '-i', bg,
            '-loop', '1', '-framerate', str(rp.FPS), '-i', str(frames_dir / 'f%05d.png'),
            '-stream_loop', '-1', '-c:v', 'libvpx-vp9', '-i', str(clip), '-filter_complex',
            f'[1:v]scale={fw}:{fh}:flags=lanczos[f];[0:v][f]overlay={x}:{y}:format=auto[a];'
            f'[2:v]setpts=(PTS-STARTPTS)/{speed},fps={rp.FPS},crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]},'
            f'scale={w}:{h}:flags=lanczos[h];[a][h]overlay={hx}:{hy}:format=auto,format=yuv420p',
            '-t', str(total), '-r', str(rp.FPS), '-c:v', 'libx264', '-preset', 'fast', '-crf', '16',
            '-g', '2400', '-keyint_min', '2400', out])


def still(look, L, layout, bg, frame_png, kind, sp):
    im = Image.open(bg).convert('RGBA')
    s, x, y = PLACE[layout]
    f = Image.open(frame_png).convert('RGBA')
    if s != 1:
        f = f.resize((round(1920 * s), round(1080 * s)), Image.LANCZOS)
    im.paste(f, (x, y), f)
    tmp = Path(tempfile.mkdtemp()) / 'bg.png'
    im.convert('RGB').save(tmp)
    return sp.hog_still(L, str(tmp), kind, look.get('night'))
