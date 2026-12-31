"""30-second seamless loops of the café with Sabri really studying (see sabri_anim.py) and the guests moving
(see people.py). python3 loop2.py <out_dir> <first> <last> [samples] [pct]
Env: ANGLES (comma list), FPS (24), TIMES (comma list of seconds, for test stills instead of frames)."""
import os, sys, math, random
OUT, G0, G1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
SAMPLES = int(sys.argv[4]) if len(sys.argv) > 4 else 20; PCT = int(sys.argv[5]) if len(sys.argv) > 5 else 100
os.environ.setdefault('SABRI_FUR', '1'); os.environ.setdefault('WINDOWS', 'back,right,left')
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'scene.py')).read().split("if __name__ == '__main__' and sys.argv[1] == 'project':")[0]
sys.argv = ['scene.py', 'none', 'x']; __file__ = os.path.join(HERE, 'scene.py'); exec(compile(src, 'scene.py', 'exec'))
import importlib.util as _ilu
_sp = _ilu.spec_from_file_location('sabri_anim', os.path.join(HERE, 'sabri_anim.py')); sabri_anim = _ilu.module_from_spec(_sp); _sp.loader.exec_module(sabri_anim)
sabri_pose = sabri_anim.setup(HERE, (-W2 + 1.25, 1.0, .771, -.1))
guest_pose = people.animate if 'people' in globals() and hasattr(people, 'animate') else (lambda t: None)
FPS = int(os.environ.get('FPS', 24)); LOOP = sabri_anim.LOOP; N = int(FPS * LOOP)
ANGLES = os.environ.get('ANGLES', 'photo,far').split(',')
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.seed = 11
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, PCT
apply_time(os.environ.get('TIME', 'afternoon'))
sc.view_settings.view_transform = 'AgX'
for lk in ('AgX - Punchy', 'AgX - Medium High Contrast'):
    try: sc.view_settings.look = lk; break
    except TypeError: pass
os.makedirs(OUT, exist_ok=True)
jobs = []
if os.environ.get('TIMES'):
    for a in ANGLES:
        for tt in os.environ['TIMES'].split(','): jobs.append((a, float(tt), f'{a}_t{float(tt):05.1f}.png'))
else:
    for g in range(G0, min(G1, N * len(ANGLES) - 1) + 1): jobs.append((ANGLES[g // N], (g % N) / FPS, f'{ANGLES[g // N]}_{g % N:04d}.png'))
cur = None
for a, t, name in jobs:
    if a != cur: camera(a); cur = a
    sabri_pose(t); guest_pose(t); bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(OUT, name); bpy.ops.render.render(write_still=True)
