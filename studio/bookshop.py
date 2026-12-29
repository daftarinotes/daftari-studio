"""The bookshop: Sabri studies inside a cozy bookshop, seen from the street through its big window on a
snowy night. Designed with Soaad on 29 Dec (Day 30).

    python studio/render_pieces.py --look bookshop --focus 50 --break 10 --rounds 3 --out pieces/

- The whole screen is the indigo shop front ("Daftari Books · study · read · rest"), with gold lettering,
  brass lanterns, panelled wood, a wide window and a door on the right. No bricks, no pavement.
- Inside: walls of old books, warm hanging lights, fairy lights, a red rug, book stacks in the window.
- Focus: Sabri, big in the middle pane, writes at her desk in her shawl. Breaks: Sabri on her sofa with tea.
- The timer is a little chalkboard hanging in the door glass, in handwriting: focus / tea time / done!
- Snow falls over everything. The photo bookshelf, rug and Sabri clips are reused from the photo cabin.
"""
import math, os, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

import render_pieces as rp
import simple as sp
import cabin
import photocabin as pc
import bookshop_art as art

HERE = Path(__file__).resolve().parent
W, H = 1920, 1080
HAND = str(HERE / 'assets/fonts/DfHand.ttf')
FOCUS_AT, FOCUS_SIZE, FOCUS_CROP = (536, 318), (458, 600), (520, 681, 435, 123)      # her stool stands on the floor (Soaad, 29 Dec)
BREAK_AT, BREAK_SIZE = (527, 372), (479, 560)
BOARD = (1572, 410, 1748, 600)                      # the chalkboard in the door glass


def board_base():
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.line((1600, 262, 1630, 420), fill=(60, 40, 25), width=4); d.line((1720, 262, 1690, 420), fill=(60, 40, 25), width=4)
    x0, y0, x1, y1 = BOARD
    d.rounded_rectangle((x0 + 6, y0 + 8, x1 + 6, y1 + 8), 10, fill=(0, 0, 0, 70))
    d.rounded_rectangle(BOARD, 10, fill=(122, 88, 56)); d.rounded_rectangle((x0 + 12, y0 + 12, x1 - 12, y1 - 12), 6, fill=(36, 44, 40))
    return im


_BASE = None


def board(label, time_text, small=False):
    global _BASE
    if _BASE is None: _BASE = board_base()
    im = _BASE.copy(); d = ImageDraw.Draw(im); cx = (BOARD[0] + BOARD[2]) / 2
    d.text((cx, 470), label, font=ImageFont.truetype(HAND, 40 if len(label) > 6 else 44), fill=(240, 236, 224), anchor='mm')
    d.text((cx, 540), time_text, font=ImageFont.truetype(HAND, 46 if small else 64), fill=(240, 236, 224), anchor='mm')
    return im


def frames(minutes, label):
    total = minutes * 60
    for s in range(total):
        yield board(label, sp.mmss(total - s))


def build(tmp):
    art.CLEAR[:] = [462, 1070]; art.FAIRY_Y[0] = 290; art.FLOOR_Y[0] = 830
    fr = art.front(4, '#28324F')
    for kind, at, size in (('focus', FOCUS_AT, FOCUS_SIZE), ('break', BREAK_AT, BREAK_SIZE)):
        art.interior(sabri=False, hog_xy=at, hog_h=size[1])
        art.LAYERS['back'].convert('RGB').save(tmp / f'room_{kind}.png')
        front_items = art.LAYERS['front']
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); lay.alpha_composite(front_items); lay.alpha_composite(fr)
    glow = art.finish_layers(fr)
    lay.alpha_composite(glow)
    lay.save(tmp / 'front.png')
    pc.grain().save(tmp / 'grain.png'); pc.weather_frames(True, tmp / 'weather')


def render(a, out):
    tmp = Path(tempfile.mkdtemp())
    clip_f = HERE / 'assets/hog/side-shawl-night.webm'
    pc.CLIPS['focus'] = (clip_f, FOCUS_CROP, FOCUS_SIZE)
    pc.CLIPS['break'] = (pc.CLIPS['break'][0], pc.CLIPS['break'][1], BREAK_SIZE)
    pc.HOGPOS.update({'focus': FOCUS_AT, 'break': BREAK_AT})
    pc.DECOR['kind'] = ''; pc.FRAME['bg'] = None; pc.FRAME['all'] = False
    build(tmp)
    total = a.rounds * (a.focus + a.brk) - (a.brk if a.no_last_break else 0)
    length = {60: '1 hour', 90: '1.5 hours', 120: '2 hours', 150: '2.5 hours', 180: '3 hours', 210: '3.5 hours', 240: '4 hours'}.get(total, '')
    P = cabin.P
    intro_lines = [(470, 96, 'study with me', 'ink', sp.FONT_TXT),
                   (590, 38, (length + '  ·  ' if length else '') + f'pomodoro {a.focus} / {a.brk}  ·  cozy bookshop', 'soft', sp.FONT_TXT)]
    plain = str(tmp / 'plain.png'); Image.new('RGB', (W, H), sp.rgba(P['bg'])[:3]).save(plain)
    want = set(a.only.split(',')) if a.only else {'intro', 'focus', 'break', 'end', 'outro'}
    if a.stills:
        def save(im, n): im.convert('RGB').save(out / n, quality=88)
        f = pc.still(tmp, 'focus', 10); b = pc.still(tmp, 'break', 6)
        im = f.copy(); im.alpha_composite(board('focus', sp.mmss(a.focus * 37))); save(im, 'focus.jpg')
        im = b.copy(); im.alpha_composite(board('tea time', sp.mmss(a.brk * 24))); save(im, 'break.jpg')
        im = f.copy(); im.alpha_composite(board('done!', 'you did it', True)); save(im, 'end.jpg')
        return
    loops = {}
    for kind in ('focus', 'break'):
        if want & ({'focus', 'end'} if kind == 'focus' else {'break'}):
            rp.progress(f'Making the moving {kind} scene', 3 if kind == 'focus' else 12)
            loops[kind] = str(tmp / f'loop_{kind}.mp4'); pc.base_loop(tmp, kind, loops[kind])
    if 'intro' in want:
        sp.card(P, intro_lines, tmp / 'i.png'); sp.fade_piece(plain, tmp / 'i.png', 6.5, str(out / 'intro.mp4'))
    if 'focus' in want:
        rp.progress('Adding the chalkboard timer to the focus part', 22)
        rp.timer_piece_full(loops['focus'], frames(a.focus, 'focus'), a.focus * 60, str(out / 'focus.mp4'))
    if 'break' in want:
        rp.progress('Adding the chalkboard timer to the break part', 70)
        rp.timer_piece_full(loops['break'], frames(a.brk, 'tea time'), a.brk * 60, str(out / 'break.mp4'))
    rp.progress('Making the opening and the ending', 85)
    if 'end' in want:
        board('done!', 'you did it', True).save(tmp / 'end.png')
        rp.run(['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-i', loops['focus'], '-loop', '1', '-i', str(tmp / 'end.png'),
                '-filter_complex', '[0:v][1:v]overlay=format=auto,format=yuv420p', '-t', '5', *rp.ENC, str(out / 'end.mp4')])
    if 'outro' in want:
        OL = dict(ring=(960, 380, 380)); obg = str(tmp / 'obg.png'); sp.base_png(OL, P, obg)
        ol = str(tmp / 'loop_outro.mp4'); sp.hog_loop({'hog_speed': .8, 'night': True}, OL, obg, 'break', ol)
        sp.outro_card(P, OL, tmp / 'o.png'); sp.fade_piece(ol, tmp / 'o.png', 15, str(out / 'outro.mp4'), loop=True)
