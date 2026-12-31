"""Put the café loops together into the long study video.
python assemble.py <frames_dir> <out.mp4> [minutes] [angles]
Each angle gets an equal share of the time (60 min, 3 angles: 20 min each), with a soft 1.5 s crossfade between
angles, a fade in and out, café ambience for the whole length, and a bell at the start and at the end."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO)); import mixer, join
frames, out = Path(sys.argv[1]), Path(sys.argv[2])
minutes = float(sys.argv[3]) if len(sys.argv) > 3 else 60; angles = (sys.argv[4] if len(sys.argv) > 4 else 'photo,portrait,far').split(',')
FPS, LOOP, XF = int(os.environ.get('FPS', 24)), float(os.environ.get('LOOP', 6.0)), 1.5
ENC = ['-c:v', 'libx264', '-crf', '18', '-maxrate', '3M', '-bufsize', '6M', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS)]   # capped at 3 Mb/s so Drive does not fill
tmp = Path(tempfile.mkdtemp())
def run(*a): subprocess.run(['ffmpeg', '-v', 'error', '-y', *a], check=True)
loops = {}
for a in angles:                                                     # one seamless loop file per angle
    loops[a] = tmp / f'{a}.mp4'; run('-framerate', str(FPS), '-pattern_type', 'glob', '-i', str(frames / f'{a}_*.jpg'), *ENC, str(loops[a]))
import os
INTRO = os.environ.get('INTRO')                                         # a game-show opening made by intro.py
intro = json.loads(Path(os.environ['INTRO_EVENTS']).read_text()) if INTRO else None
first, last = angles[0], angles[-1]
run('-i', str(loops[first]), *(['-vf', 'fade=in:st=0:d=2'] if not INTRO else []), *ENC, str(tmp / 'first.mp4'))
run('-i', str(loops[last]), '-vf', f'fade=out:st={LOOP - 3}:d=3', *ENC, str(tmp / 'last.mp4'))
trans = []
for a, b in zip(angles, angles[1:]):                                 # crossfade from one angle to the next
    t = tmp / f'x_{a}_{b}.mp4'; trans.append(t)
    run('-i', str(loops[a]), '-i', str(loops[b]), '-filter_complex', f'[0][1]xfade=transition=fade:duration={XF}:offset={LOOP - XF}', *ENC, str(t))
share = minutes * 60 / len(angles); n = round(share / LOOP)            # loops per angle
lst = []
for i, a in enumerate(angles):
    k = n - (1 if i > 0 else 0) - (1 if i < len(angles) - 1 else 0)   # the crossfade file stands in for one loop at each side
    files = [loops[a]] * k
    if i == 0: files[0] = tmp / 'first.mp4'
    if i == len(angles) - 1: files[-1] = tmp / 'last.mp4'
    lst += files
    if i < len(trans): lst.append(trans[i])
if INTRO: lst.insert(0, Path(INTRO).resolve())
(tmp / 'list.txt').write_text(''.join(f"file '{p}'\n" for p in lst))
run('-f', 'concat', '-safe', '0', '-i', str(tmp / 'list.txt'), '-c', 'copy', str(tmp / 'video.mp4'))
total = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(tmp / 'video.mp4')], capture_output=True, text=True).stdout)
mix = mixer.parse(json.dumps({'focus': [{'s': 'cafe', 'lvl': 'medium', 'move': 'waves'}, {'s': 'room', 'lvl': 'low'}], 'break': 'same'}))
events = []; t0 = intro['length'] + .6 if intro else 1.0
if intro:                                                             # game-show sounds: soft ticks, then a bright ding
    sr = join.SR
    for e in intro['events']:
        n = int(sr * (.06 if e['kind'] == 'tick' else 1.2)); tt = np.arange(n) / sr
        if e['kind'] == 'tick': w = np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt * 90) * .18
        else: w = sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * 3.5) for f in (1318.5, 1975.5, 2637)) * .09
        events.append((e['t'], w.astype(np.float32), 0.))
for m, at, amp, pan in join.START: events.append((t0 + at, (join.bell(m) * .25 * amp).astype(np.float32), pan))
for m, at, amp, pan in join.END: events.append((total - 7 + at, (join.bell(m) * .25 * amp).astype(np.float32), pan))
mixer.render(mix, [(0, total, 'focus')], total, events, STUDIO / 'assets/sound', tmp / 'audio.wav', fade_in=2, fade_out=4)
run('-i', str(tmp / 'video.mp4'), '-i', str(tmp / 'audio.wav'), '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', str(out))
print('done:', out, round(total), 's')
