"""The cozy corner style: a cabin corner at night, seen at an angle. A 3D-looking fireplace on the left wall
(with a calm, crackling fire), a big arched window with falling snow, string lights and a pine garland,
a hanging plant, a red tartan rug with a sleeping ginger cat, a side table with a glass of tea, and the
hedgehog (from Soaad's app) reading in her green armchair, turning a page every 10 seconds.
The timer hangs on the wall above the mantle.

Look names: corner-<wall>[_on_<bg>]
  <wall>  the wall behind the fireplace: brick, a colour from simple/palettes.json, or a look folder
          (plaid or photo), tiled like wallpaper and angled with the wall.
  _on_<bg>  put the whole room inside a wooden picture window on <bg>: a colour from palettes.json,
          a look folder (plaid or photo), or planks (the cabin's outside plank wall, like the Photo cabin).
  _left   (after _on_<bg>) a smaller window on the left with the timer outside it on the right,
          like the Photo cabin's window only.
  _panel  (after _on_<bg>) no window: the room fills the right 3/4 of the screen and the timer has the
          left 1/4, on <bg>. _panel_right: the room on the left 3/4, the timer on the right 1/4.
Examples: corner-green-plaid, corner-brick, corner-velvet_on_night, corner-brick_on_planks_left
"""
import os, subprocess, tempfile
from pathlib import Path
from PIL import Image

import render_pieces as rp
import simple as sp
import cabin
from cozy.motion import Corner, Timer, LOOP
from cozy import scene as SC

HERE = Path(__file__).resolve().parent

W, H, FPS = 1920, 1080, rp.FPS
P = cabin.P


def write_loop(room, out, seconds=LOOP):
    """The moving room (no timer) as one loop video."""
    proc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                             '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-g', '2400', '-pix_fmt', 'yuv420p', str(out)], stdin=subprocess.PIPE)
    n = round(seconds * FPS)
    for i in range(n):
        proc.stdin.write(room.frame(i / FPS).tobytes())
        if i % (FPS * 4) == 0:
            rp.progress('Making the moving room', 2 + 10 * i / n)
    proc.stdin.close()
    if proc.wait():
        raise SystemExit('ffmpeg failed for the corner loop')


def render(a, out):
    import re
    m = re.search(r'_out([a-z]+(?:-[a-z]+)*)', a.look)          # a real picture outside the window (make_outside.py)
    if m and (HERE / f'assets/outside/{m.group(1)}.png').exists():
        SC.OUTSIDE['name'] = m.group(1)
    if m: a.look = a.look.replace(m.group(0), '')
    from cozy import extras as XT
    for x in re.findall(r'_x(logs|lampamber|lamppetal|books|notea|sillbooks|sillphoto)', a.look):   # small extras (cozy/extras.py)
        XT.ON.add(x)
    a.look = re.sub(r'_x(logs|lampamber|lamppetal|books|notea|sillbooks|sillphoto)', '', a.look)
    mc = re.search(r'_chair([a-z]+)', a.look)                   # the armchair's colour (cozy/motion.py CHAIRS)
    if mc: os.environ['DS_CHAIR'] = mc.group(1); a.look = a.look.replace(mc.group(0), '')
    mf = re.search(r'_fabric([a-z]+(?:-[a-z]+)*)', a.look)        # flowery upholstery for the Victorian chair (a wallpaper look)
    if mf: os.environ['DS_FABRIC'] = mf.group(1); a.look = a.look.replace(mf.group(0), '')
    if '_rustic' in a.look:                                      # real wood boards and a brick fireplace
        a.look = a.look.replace('_rustic', ''); SC.RUSTIC['on'] = True
        bf = Path(tempfile.mkdtemp()) / 'fireplace_brick.png'; SC.brick_fire_art(bf); SC.FIRE_ART = bf
    look, _, on = a.look.partition('_on_')
    left = next((k for k in ('panel_right', 'panel', 'left') if on.endswith('_' + k)), False)
    if left: on = on[:-len(left) - 1]
    wall = look.split('-', 1)[1] if '-' in look else ''
    if not wall:
        raise SystemExit('corner looks: corner-<wall>[_on_<bg>], e.g. corner-brick or corner-green-plaid_on_night')
    tmp = Path(tempfile.mkdtemp())
    rp.progress('Building the room', 1)
    room = Corner(wall, tmp, FPS, on, left)
    timer = Timer(room.fr)
    total = a.rounds * (a.focus + a.brk) - (a.brk if a.no_last_break else 0)
    length = {60: '1 hour', 90: '1.5 hours', 120: '2 hours', 150: '2.5 hours', 180: '3 hours', 210: '3.5 hours', 240: '4 hours'}.get(total, '')
    intro_lines = [(470, 96, 'study with me', 'ink', sp.FONT_TXT),
                   (590, 38, (length + '  ·  ' if length else '') + f'pomodoro {a.focus} / {a.brk}  ·  cozy corner', 'soft', sp.FONT_TXT)]
    plain = str(tmp / 'plain.png'); Image.new('RGB', (W, H), sp.rgba(P['bg'])[:3]).save(plain)
    want = set(a.only.split(',')) if a.only else {'intro', 'focus', 'break', 'end', 'outro'}
    if a.stills:
        def save(im, n): im.convert('RGB').save(out / n, quality=88)
        p = Image.open(plain).convert('RGBA'); sp.card(P, intro_lines, tmp / 'i.png'); p.alpha_composite(Image.open(tmp / 'i.png')); save(p, 'intro.jpg')
        f = Image.fromarray(room.frame(8.6)).convert('RGBA'); b = Image.fromarray(room.frame(3.0)).convert('RGBA')
        im = f.copy(); im.alpha_composite(timer.layer(.62, sp.mmss(a.focus * 37), 'focus')); save(im, 'focus.jpg')
        im = b.copy(); im.alpha_composite(timer.layer(.4, sp.mmss(a.brk * 24), 'break')); save(im, 'break.jpg')
        im = f.copy(); im.alpha_composite(timer.layer(1, 'done!', 'you did it')); save(im, 'end.jpg')
        save(sp.outro_still(None, P, tmp, False), 'outro.jpg')
        return
    loop = str(tmp / 'loop.mp4')
    if want & {'focus', 'break', 'end'}:
        write_loop(room, loop)
    if 'intro' in want and getattr(a, 'intro', 'card') == 'card':
        sp.card(P, intro_lines, tmp / 'i.png'); sp.fade_piece(plain, tmp / 'i.png', 6.5, str(out / 'intro.mp4'))
    if 'focus' in want:
        rp.progress('Adding the timer to the focus part', 22)
        rp.timer_piece_full(loop, timer.frames(a.focus, 'focus'), a.focus * 60, str(out / 'focus.mp4'))
    if 'break' in want:
        rp.progress('Adding the timer to the break part', 70)
        rp.timer_piece_full(loop, timer.frames(a.brk, 'break'), a.brk * 60, str(out / 'break.mp4'))
    rp.progress('Making the ending', 85)
    if 'end' in want:
        timer.layer(1, 'done!', 'you did it').save(tmp / 'end.png')
        rp.run(['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-i', loop, '-loop', '1', '-i', str(tmp / 'end.png'),
                '-filter_complex', '[0:v][1:v]overlay=format=auto,format=yuv420p', '-t', '5', *rp.ENC, str(out / 'end.mp4')])
    if 'outro' in want:
        OL = dict(ring=(960, 380, 380)); obg = str(tmp / 'obg.png'); sp.base_png(OL, P, obg)
        ol = str(tmp / 'loop_outro.mp4'); sp.hog_loop({'hog_speed': .8, 'night': True}, OL, obg, 'break', ol)
        sp.outro_card(P, OL, tmp / 'o.png'); sp.fade_piece(ol, tmp / 'o.png', 15, str(out / 'outro.mp4'), loop=True)
