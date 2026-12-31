"""Sabri walks into the café, the camera following from behind, and sits down at his table to write.
python3 clip.py <out_dir> <first_frame> <last_frame> [samples] [pct] [look]
Frames are rendered one by one as PNGs (out_dir/f0000.png ...), so GitHub Actions can split them over many machines."""
import os, sys, math
os.environ['NO_SABRI'] = '1'
OUT, F0, F1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
SAMPLES = int(sys.argv[4]) if len(sys.argv) > 4 else 16; PCT = int(sys.argv[5]) if len(sys.argv) > 5 else 100
LOOK = sys.argv[6] if len(sys.argv) > 6 else 'cozy'
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'scene.py')).read().split("if __name__ == '__main__' and sys.argv[1] == 'project':")[0]
sys.argv = ['scene.py', 'none', 'x']; __file__ = os.path.join(HERE, 'scene.py'); exec(compile(src, 'scene.py', 'exec'))
from mathutils import Vector, Quaternion, Matrix

FPS = 30
# ---------- Sabri: the standing model, with the sitting pose read from the second file ----------
def load(p):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p)
    return {o.name: o for o in bpy.data.objects if o not in before}
A = load(os.path.join(HERE, 'stand.glb'))
B = load(os.path.join(HERE, 'sit.glb'))
key = lambda n: n.split('.')[0]
Bk = {key(n): o.matrix_basis.decompose() for n, o in B.items()}
for o in B.values(): bpy.data.objects.remove(o, do_unlink=True)
nodes = {key(n): o for n, o in A.items()}
STAND = {k: o.matrix_basis.decompose() for k, o in nodes.items()}
SIT = {k: Bk[k] for k in nodes}
rig = bpy.data.objects.new('sabri', None); sc.collection.objects.link(rig)
for o in A.values():
    if o.parent is None: o.parent = rig
    if o.type == 'MESH':
        for m in o.data.materials:
            if m and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == 'BSDF_PRINCIPLED': n.inputs['Roughness'].default_value = .65
rig.scale = (SAB, SAB, SAB)

# ---------- the path: in from the front, up the aisle, left between the tables, to the banquette ----------
PTS = [(-2.75, -3.7), (-2.75, -1.2), (-2.85, -.25), (-3.3, .1), (-3.9, .15), (-4.5, .15)]
def catmull(pts, n=40):
    P = [pts[0]] + pts + [pts[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = [Vector(P[j]) for j in (i - 1, i, i + 1, i + 2)]
        for k in range(n):
            t = k / n
            out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(Vector(pts[-1])); return out
PATH = catmull(PTS); CUM = [0]
for a, b in zip(PATH, PATH[1:]): CUM.append(CUM[-1] + (b - a).length)
LEN = CUM[-1]
def at(d):
    d = max(0, min(LEN, d))
    for i in range(1, len(CUM)):
        if CUM[i] >= d:
            t = (d - CUM[i - 1]) / max(1e-6, CUM[i] - CUM[i - 1]); return PATH[i - 1].lerp(PATH[i], t), (PATH[i] - PATH[i - 1]).normalized()
    return PATH[-1], (PATH[-1] - PATH[-2]).normalized()
ss = lambda x: 0 if x <= 0 else 1 if x >= 1 else x * x * (3 - 2 * x)
SPEED = .85
T_WALK = LEN / SPEED + .5                 # with a gentle slow-down at the end
T_TURN, T_SIT, T_SCOOT, T_WRITE = 1.1, 1.3, 1.0, 3.0
T1 = T_WALK; T2 = T1 + T_TURN; T3 = T2 + T_SIT; T4 = T3 + T_SCOOT; TEND = T4 + T_WRITE
NFRAMES = int(TEND * FPS)

def state(t):
    """where he is, which way he faces, how far he has sat down, and how much he is walking"""
    if t < T1:
        u = t / T1; d = LEN * (u - .18 * math.sin(math.pi * u) ** 2 * u) if False else LEN * (1 - (1 - u) ** 1.6 if u > .85 else u * (1 / (1 - .15 * 0)))
        d = LEN * min(1, (t * SPEED) / LEN) if t * SPEED < LEN - .4 else LEN - .4 * (1 - ss((t - (LEN - .4) / SPEED) / (T1 - (LEN - .4) / SPEED)))
        p, dirv = at(d); h = math.atan2(dirv.y, dirv.x); walk = 1 - .6 * ss((t - (T1 - .6)) / .6); phase = d / .32 * math.pi
        return p.to_3d(), h, 0., walk, phase
    p, _ = at(LEN); p = p.to_3d()
    if t < T2:                                            # turns round to face the room, little steps, past the camera
        u = ss((t - T1) / T_TURN); h = math.pi + u * math.pi
        return p, h, 0., .45 * math.sin(math.pi * (t - T1) / T_TURN), (LEN / .32 + (t - T1) * 7) * math.pi
    if t < T3:                                            # sits down, stepping back onto the banquette
        u = ss((t - T2) / T_SIT)
        return Vector((p.x - .45 * u, p.y, 0)), 2 * math.pi, u, 0., 0.
    u = ss((t - T3) / T_SCOOT) if t < T4 else 1           # scoots along the seat to his table
    return Vector((p.x - .45, p.y + (SPOT[1] - p.y) * u, .012 * math.sin(math.pi * u * 2) ** 2)), 2 * math.pi, 1., 0., 0.

def qx(deg): return Quaternion((1, 0, 0), math.radians(deg))
def pose(t):
    p, h, b, walk, ph = state(t)
    rig.location = p; rig.rotation_euler = (0, 0, h + math.pi / 2)
    for k, o in nodes.items():
        (l0, q0, s0), (l1, q1, s1) = STAND[k], SIT[k]
        l = l0.lerp(l1, b); q = q0.slerp(q1, b); s = s0.lerp(s1, b)
        sw = math.sin(ph)
        if walk > 0:
            if k == 'upperLegL': q = q @ qx(-28 * sw * walk)
            if k == 'upperLegR': q = q @ qx(28 * sw * walk)
            if k == 'lowerLegL': q = q @ qx(30 * max(0, -math.sin(ph - .6)) * walk)
            if k == 'lowerLegR': q = q @ qx(30 * max(0, math.sin(ph - .6)) * walk)
            if k == 'upperArmL': q = q @ qx(18 * sw * walk)
            if k == 'upperArmR': q = q @ qx(-18 * sw * walk)
            if k == 'Node_106': l = l + Vector((0, 0, .06 * abs(math.cos(ph)) * walk))
            if k == 'spine': q = q @ Quaternion((0, 0, 1), math.radians(4 * sw * walk))
        if k == 'spine': s = s * (1 + .012 * math.sin(2 * math.pi * t / 3.2))                     # breathing
        if t > T4 - .3 and k == 'lowerArmR': q = q @ qx(4 * math.sin(2 * math.pi * t * 2.2) * ss((t - T4 + .3) / .6))   # writing
        if t > T4 and k == 'neck': q = q @ Quaternion((0, 0, 1), math.radians(5 * math.sin(2 * math.pi * (t - T4) / 6)))  # a little look
        o.matrix_basis = Matrix.LocRotScale(l, q, s)

# ---------- the camera: close behind him, then easing into the high angle from the photo ----------
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 30
PH_LOC, PH_LOOK = Vector(CAMS['photo']['loc']), Vector(CAMS['photo']['look'])
def follow(t):
    """a camera on a soft lag behind him (averaged over the last second, so it never jerks)"""
    acc_l, acc_k, wsum = Vector(), Vector(), 0
    for i in range(16):
        tt = max(0, t - i * .06); p, h, *_ = state(min(tt, T1)); w = 1 - i / 16
        d = Vector((math.cos(h), math.sin(h), 0))
        acc_l += (p - d * 2.5 + Vector((0, 0, 1.9))) * w; acc_k += (p + d * 1.4 + Vector((0, 0, .45))) * w; wsum += w
    return acc_l / wsum, acc_k / wsum
def camera_at(t):
    fl, fk = follow(t); u = ss((t - (T1 - .8)) / (T3 - T1 + .4))
    loc = fl.lerp(PH_LOC, u); look = fk.lerp(PH_LOOK, u)
    cam.location = loc; cam.rotation_euler = (look - loc).to_track_quat('-Z', 'Y').to_euler()

apply_look(LOOK)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.cycles.seed = 7
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, PCT
sc.view_settings.view_transform = 'AgX'
for lk in ('AgX - Punchy', 'AgX - Medium High Contrast'):
    try: sc.view_settings.look = lk; break
    except TypeError: pass
os.makedirs(OUT, exist_ok=True)
print('NFRAMES', NFRAMES, 'T', round(T1, 2), round(TEND, 2))
FRAMES = [int(x) for x in os.environ['FRAMES'].split(',')] if os.environ.get('FRAMES') else range(F0, min(F1, NFRAMES - 1) + 1)
for f in FRAMES:
    t = f / FPS; pose(t); camera_at(t); bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(OUT, f'f{f:04d}.png'); bpy.ops.render.render(write_still=True)
