"""Sabri's study loop (30 s, repeats seamlessly):
writing along the lines of his notebook, reaching for his coffee and taking a sip, flipping a page,
a short thinking pause with his chin on his hand, and a very gentle breath.

The poses come from Soaad's Sabri in 3D page (writing, holding tea, drinking, pencil up, thinking), exported
as glTF files; here they are blended joint by joint, so he moves smoothly from one to the next."""
import bpy, math, os
from mathutils import Matrix, Quaternion, Vector

LOOP = 30.0
JOINTS = ['hips', 'spine', 'neck', 'shoulderL', 'shoulderR', 'upperArmL', 'upperArmR', 'lowerArmL', 'lowerArmR',
          'handL', 'handR', 'upperLegL', 'upperLegR', 'lowerLegL', 'lowerLegR', 'footL', 'footR']
# (start, end, from pose, to pose); between the steps he holds the last pose
STEPS = [(7.0, 8.2, 'write', 'mug'), (8.2, 9.4, 'mug', 'drink'), (11.0, 12.2, 'drink', 'mug'), (12.2, 13.4, 'mug', 'write'),
         (19.0, 19.6, 'write', 'up'), (20.6, 21.2, 'up', 'write'),
         (25.5, 26.7, 'write', 'chin'), (28.3, 29.5, 'chin', 'write')]
FLIP = (19.6, 20.6)                       # the page turns over
HOLD_CUP = (7.25, 13.15)                    # the cup is in his hand (picked up and put back where his hand rests)

ss = lambda x: 0. if x <= 0 else 1. if x >= 1 else x * x * (3 - 2 * x)


def _load_pose(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    by = {o.name.split('.')[0]: o for o in new}
    pose = {k: by[k].matrix_basis.copy() for k in JOINTS if k in by}
    return pose, new, by


def setup(here, notebook):
    """notebook = (x, y, z, angle) of his open notebook. Returns the update function pose(t)."""
    J = {k: bpy.data.objects[k] for k in JOINTS if k in bpy.data.objects}
    P = {'write': {k: o.matrix_basis.copy() for k, o in J.items()}}
    pdir = os.path.join(here, 'poses')
    for name in ('mug', 'chin', 'up'):
        pose, objs, _ = _load_pose(os.path.join(pdir, f'p_{name}.glb')); P[name] = pose
        for o in objs: bpy.data.objects.remove(o, do_unlink=True)
    # drinking: also take his own mug from this file and give it to his left hand
    pose, objs, by = _load_pose(os.path.join(pdir, 'p_drink.glb')); P['drink'] = pose
    bpy.context.view_layer.update()
    hand_d = by['handL'].matrix_world.copy()
    cups = [o for o in objs if o.type == 'MESH' and o.parent and o.parent.name.split('.')[0] == 'Node_113']
    cup_local = [(o, hand_d.inverted() @ o.matrix_world) for o in cups]
    for o in objs:
        if o not in cups: bpy.data.objects.remove(o, do_unlink=True)
    for o, loc in cup_local:
        o.parent = J['handL']; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = loc
    # where the cup rests on the table: right where his left hand lies while he writes, standing upright
    for k, m in P['write'].items(): J[k].matrix_basis = m
    bpy.context.view_layer.update()
    table_cups = []
    for o, _ in cup_local:
        c = o.copy(); c.data = o.data; c.parent = None; c.matrix_world = o.matrix_world.copy()
        bpy.context.scene.collection.objects.link(c); table_cups.append(c)
    bpy.context.view_layer.update()
    pts = [c.matrix_world @ Vector(v) for c in table_cups for v in c.bound_box]
    ctr = sum(pts, Vector()) / len(pts); lowest = min(p.z for p in pts)
    # turn the copies upright around their middle (keep the heading of the cup, drop any tilt)
    for c in table_cups:
        l, q, s_ = c.matrix_world.decompose(); e = q.to_euler(); up = Matrix.Rotation(e.z, 4, 'Z')
        tilt_fix = up @ q.to_matrix().to_4x4().inverted()
        c.matrix_world = Matrix.Translation(ctr) @ tilt_fix @ Matrix.Translation(-ctr) @ c.matrix_world
    bpy.context.view_layer.update()
    lowest = min((c.matrix_world @ Vector(v)).z for c in table_cups for v in c.bound_box)
    for c in table_cups: c.location.z += .78 - lowest; c.location.x += .09     # onto the table, by his hand
    # hide the café's own cup on his table (his mug from the page is his cup now)
    for o in bpy.data.objects:
        if o.name.split('.')[0] in ('cup', 'saucer') and abs(o.location.y - notebook[1]) < .45 and abs(o.location.x - notebook[0]) < .45:
            o.hide_render = True
    # a page that turns over: hinged on the spine of the notebook
    nx, ny, nz, na = notebook
    hinge = bpy.data.objects.new('page_hinge', None); bpy.context.scene.collection.objects.link(hinge)
    hinge.location = (nx, ny, nz + .009); hinge.rotation_euler = (0, 0, na)
    bpy.ops.mesh.primitive_plane_add(size=1); pg = bpy.context.object; pg.name = 'page'
    pg.scale = (.25, .165, 1); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for v in pg.data.vertices: v.co.y -= .0825                   # the page lies on the right-hand half
    sub = pg.modifiers.new('soft', 'SUBSURF'); sub.levels = 3; sub.render_levels = 3; sub.subdivision_type = 'SIMPLE'
    bend = pg.modifiers.new('bend', 'SIMPLE_DEFORM'); bend.deform_method = 'BEND'; bend.deform_axis = 'X'; bend.angle = 0
    pm = bpy.data.materials.new('page'); pm.use_nodes = True; nt = pm.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (.93, .9, .84, 1); b.inputs['Roughness'].default_value = .85
    w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'Y'; w.inputs['Scale'].default_value = 70
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .9; r.color_ramp.elements[0].color = (.93, .9, .84, 1)
    r.color_ramp.elements[1].color = (.6, .68, .8, 1); tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(tc.outputs['Object'], w.inputs['Vector']); nt.links.new(w.outputs['Fac'], r.inputs['Fac']); nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    for o in bpy.data.objects:                  # the notebook's own paper gets the same lined pages
        if o.name.split('.')[0] == 'notebook': o.data.materials.clear(); o.data.materials.append(pm)
    pg.data.materials.append(pm); pg.parent = hinge; pg.matrix_parent_inverse = Matrix.Identity(4); pg.location = (0, 0, 0)

    def blend(a, b, u):
        out = {}
        for k in J:
            la, qa, sa = P[a][k].decompose(); lb, qb, sb = P[b][k].decompose()
            out[k] = (la.lerp(lb, u), qa.slerp(qb, u), sa.lerp(sb, u))
        return out

    def pose(t):
        t = t % LOOP
        cur = 'write'; tgt = None; u = 0.
        for (t0, t1, a, b) in STEPS:
            if t >= t1: cur = b
            elif t >= t0: cur, tgt, u = a, b, ss((t - t0) / (t1 - t0)); break
        base = blend(cur, tgt or cur, u if tgt else 0.)
        w = 2 * math.pi * t / LOOP
        # how much he is writing right now (fades in and out around the other actions)
        writing = 1.
        for (t0, t1, a, b) in STEPS:
            if a == 'write' and t0 - .3 <= t <= t1: writing = min(writing, 1 - ss((t - t0 + .3) / .6))
            if b == 'write' and t0 <= t <= t1 + .3: writing = min(writing, ss((t - t1 + .3) / .6))
        for (t0, t1, a, b) in STEPS:
            if a != 'write' and b != 'write' and t0 <= t <= t1: writing = 0.
        if any(t1 <= t <= t2 for t1, t2 in ((8.2, 12.2), (19.6, 20.6), (26.7, 28.3))): writing = 0.
        for k, (l, q, s) in base.items():
            if k == 'lowerArmR':                       # pencil strokes, and the hand travelling along the line
                line = (t % 3.75) / 3.75
                q = q @ Quaternion((1, 0, 0), math.radians(2.2 * math.sin(2 * math.pi * 2.4 * t) * writing))
                q = q @ Quaternion((0, 0, 1), math.radians((-5 + 10 * ss(line / .85) - 10 * ss((line - .85) / .15)) * writing))
            if k == 'handR':
                q = q @ Quaternion((0, 1, 0), math.radians(3 * math.sin(2 * math.pi * 2.4 * t + 1.2) * writing))
            if k == 'spine':                           # a very gentle breath: the shoulders rise a little, nothing swells
                q = q @ Quaternion((1, 0, 0), math.radians(.45 * math.sin(8 * w)))
            if k == 'neck':                            # his eyes follow the pencil along the line
                q = q @ Quaternion((0, 0, 1), math.radians(2.5 * math.sin(8 * w) * writing))
            J[k].matrix_basis = Matrix.LocRotScale(l, q, s)
        held = HOLD_CUP[0] <= t < HOLD_CUP[1]
        for o, _ in cup_local: o.hide_render = not held
        for c in table_cups: c.hide_render = held
        f = ss((t - FLIP[0]) / (FLIP[1] - FLIP[0]))
        pg.rotation_euler = (-math.pi * f, 0, 0)
        bend.angle = -math.radians(35) * math.sin(math.pi * f)
        pg.hide_render = not (FLIP[0] - .02 <= t <= FLIP[1] + .02)     # flat on either side it looks like the notebook itself
    return pose
