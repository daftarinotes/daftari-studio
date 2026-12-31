"""Seamless short loops of the café for a long study-with-me video. Sabri writes and breathes; the other guests
only breathe (minimal movement). Every motion repeats a whole number of times in LOOP seconds, so the loop
joins invisibly and can be repeated for 20 minutes.

python3 loop.py <out_dir> <first> <last> [samples] [pct]
Frames are numbered across all angles: frame g -> angle ANGLES[g // N], frame g % N."""
import os, sys, math
OUT, G0, G1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
SAMPLES = int(sys.argv[4]) if len(sys.argv) > 4 else 20; PCT = int(sys.argv[5]) if len(sys.argv) > 5 else 100
os.environ.setdefault('SABRI_FUR', '1'); os.environ.setdefault('WINDOWS', 'back,right,left')
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'scene.py')).read().split("if __name__ == '__main__' and sys.argv[1] == 'project':")[0]
sys.argv = ['scene.py', 'none', 'x']; __file__ = os.path.join(HERE, 'scene.py'); exec(compile(src, 'scene.py', 'exec'))
from mathutils import Quaternion, Matrix
FPS, LOOP = 24, 6.0
N = int(FPS * LOOP)
ANGLES = os.environ.get('ANGLES', 'photo,portrait,far').split(',')

def base(o): return o.matrix_basis.copy()
J = {n: bpy.data.objects[n] for n in ('spine', 'neck', 'lowerArmR', 'handR') if n in bpy.data.objects}
B0 = {n: base(o) for n, o in J.items()}
guests = [o for o in bpy.data.objects if o.name.startswith('guest') and o.type == 'EMPTY']
G0S = {o.name: (o.scale.copy(), o.rotation_euler.copy()) for o in guests}
rnd = random.Random(3); PH = {o.name: rnd.uniform(0, 6.28) for o in guests}

def rot(m, axis, deg):
    l, q, s = m.decompose(); return Matrix.LocRotScale(l, q @ Quaternion(axis, math.radians(deg)), s)
def pose(t):
    w = 2 * math.pi * t / LOOP                                       # one full turn per loop
    if 'spine' in J:
        l, q, s = B0['spine'].decompose(); J['spine'].matrix_basis = Matrix.LocRotScale(l, q, s * (1 + .012 * math.sin(2 * w)))  # breathing, 2 per loop
    if 'lowerArmR' in J: J['lowerArmR'].matrix_basis = rot(B0['lowerArmR'], (1, 0, 0), 3.5 * math.sin(15 * w))                  # writing strokes
    if 'handR' in J: J['handR'].matrix_basis = rot(B0['handR'], (0, 0, 1), 4 * math.sin(15 * w + 1.1) + 3 * math.sin(w))
    if 'neck' in J: J['neck'].matrix_basis = rot(B0['neck'], (0, 0, 1), 2.5 * math.sin(w))                                    # a slow little look
    for o in guests:                                                  # the guests: only a soft breath and a tiny sway
        sc0, r0 = G0S[o.name]; p = PH[o.name]
        o.scale = (sc0.x, sc0.y, sc0.z * (1 + .004 * math.sin(2 * w + p)))
        o.rotation_euler = (r0.x, r0.y, r0.z + math.radians(.6) * math.sin(w + p))

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.seed = 11
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, PCT
os.makedirs(OUT, exist_ok=True)
cur = None
for g in range(G0, min(G1, N * len(ANGLES) - 1) + 1):
    a, f = ANGLES[g // N], g % N
    if a != cur:
        camera(a); apply_look(os.environ.get('LOOK', 'cozy')); apply_time(os.environ.get('TIME', 'afternoon')) if cur is None else None
        sc.view_settings.view_transform = 'AgX'
        for lk in ('AgX - Punchy', 'AgX - Medium High Contrast'):
            try: sc.view_settings.look = lk; break
            except TypeError: pass
        cur = a
    pose(f / FPS); bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(OUT, f'{a}_{f:04d}.png'); bpy.ops.render.render(write_still=True)
