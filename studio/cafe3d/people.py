"""Café guests and a barista, sculpted like soft clay figures. Each person is made of metaballs, so the parts flow
into each other (shoulders into arms, neck into head, chin, cheeks, nose, ears) instead of looking like a doll of
separate pieces. Clothes, skin and hair are separate surfaces with their own texture: knit for jumpers, a woven
look for trousers, soft skin, and strands for hair. Some wear glasses."""
import bpy, math, random
from mathutils import Vector, Quaternion

R = random.Random(11)
def _srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
_mats = {}
def material(kind, hexcol):
    key = kind + hexcol
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(key); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*_srgb(hexcol), 1); m['hex'] = hexcol
    tc = nt.nodes.new('ShaderNodeTexCoord'); bp = nt.nodes.new('ShaderNodeBump'); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if kind == 'knit':          # chunky knit: little vertical stitches
        b.inputs['Roughness'].default_value = .85
        if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value = .5
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 1)
        w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'X'; w.inputs['Scale'].default_value = 60; w.inputs['Distortion'].default_value = 1.5
        v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 120
        mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'
        nt.links.new(tc.outputs['Object'], w.inputs['Vector']); nt.links.new(tc.outputs['Object'], v.inputs['Vector'])
        mx.inputs[0].default_value = 1.0; nt.links.new(v.outputs['Distance'], mx.inputs[1])
        folds = nt.nodes.new('ShaderNodeTexNoise'); folds.inputs['Scale'].default_value = 9; folds.inputs['Detail'].default_value = 3
        nt.links.new(tc.outputs['Object'], folds.inputs['Vector'])
        add = nt.nodes.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; add.inputs[2].default_value = 0
        nt.links.new(folds.outputs['Fac'], add.inputs[0]); add.inputs[1].default_value = 3.0
        tot = nt.nodes.new('ShaderNodeMath'); tot.operation = 'ADD'; nt.links.new(mx.outputs[0], tot.inputs[0]); nt.links.new(add.outputs[0], tot.inputs[1])
        nt.links.new(tot.outputs[0], bp.inputs['Height']); bp.inputs['Strength'].default_value = .35; bp.inputs['Distance'].default_value = .02
        cv = nt.nodes.new('ShaderNodeTexNoise'); cv.inputs['Scale'].default_value = 25; nt.links.new(tc.outputs['Object'], cv.inputs['Vector'])
        mixc = nt.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; mixc.blend_type = 'MULTIPLY'; mixc.inputs['Factor'].default_value = .25
        mixc.inputs['A'].default_value = (*_srgb(hexcol), 1); nt.links.new(cv.outputs['Color'], mixc.inputs['B']); nt.links.new(mixc.outputs['Result'], b.inputs['Base Color'])
    elif kind == 'cloth':       # trousers and aprons: a fine woven look
        b.inputs['Roughness'].default_value = .8
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 260; n.inputs['Detail'].default_value = 2
        f2 = nt.nodes.new('ShaderNodeTexWave'); f2.inputs['Scale'].default_value = 7; f2.inputs['Distortion'].default_value = 6
        ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'; nt.links.new(n.outputs['Fac'], ad.inputs[0]); nt.links.new(f2.outputs['Fac'], ad.inputs[1])
        nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(tc.outputs['Object'], f2.inputs['Vector'])
        nt.links.new(ad.outputs[0], bp.inputs['Height']); bp.inputs['Strength'].default_value = .3
    elif kind == 'skin':        # soft skin with a little light passing through, and fine pores
        b.inputs['Roughness'].default_value = .5
        if 'Subsurface Weight' in b.inputs:
            b.inputs['Subsurface Weight'].default_value = .25; b.inputs['Subsurface Radius'].default_value = (.9, .45, .3)
            if 'Subsurface Scale' in b.inputs: b.inputs['Subsurface Scale'].default_value = .01
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 400
        nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs['Fac'], bp.inputs['Height']); bp.inputs['Strength'].default_value = .05
        cv = nt.nodes.new('ShaderNodeTexNoise'); cv.inputs['Scale'].default_value = 18; nt.links.new(tc.outputs['Object'], cv.inputs['Vector'])
        mixc = nt.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; mixc.blend_type = 'OVERLAY'; mixc.inputs['Factor'].default_value = .15
        mixc.inputs['A'].default_value = (*_srgb(hexcol), 1); mixc.inputs['B'].default_value = (.9, .35, .3, 1)
        nt.links.new(cv.outputs['Fac'], mixc.inputs['Factor']); nt.links.new(mixc.outputs['Result'], b.inputs['Base Color'])
    elif kind == 'hair':        # strands combed back from the face
        b.inputs['Roughness'].default_value = .45
        w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'Y'; w.inputs['Scale'].default_value = 90; w.inputs['Distortion'].default_value = 4
        nt.links.new(tc.outputs['Object'], w.inputs['Vector']); nt.links.new(w.outputs['Fac'], bp.inputs['Height']); bp.inputs['Strength'].default_value = .3
    elif kind.startswith('plaid'):   # gingham / tartan wool: two sets of bands crossing, soft woollen fibres
        base = _srgb(hexcol); stripe = _srgb(kind.split(':')[1]) if ':' in kind else (.95, .93, .88)
        b.inputs['Roughness'].default_value = .9
        if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value = .6
        bands = []
        for ax in ('X', 'Z'):
            w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = ax; w.wave_profile = 'SIN'; w.inputs['Scale'].default_value = 7
            nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
            r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'; r.color_ramp.elements[1].position = .55
            nt.links.new(w.outputs['Fac'], r.inputs['Fac']); bands.append(r)
        mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'ADD'; nt.links.new(bands[0].outputs['Color'], mx.inputs[0]); nt.links.new(bands[1].outputs['Color'], mx.inputs[1])
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = .5; nt.links.new(mx.outputs[0], mm.inputs[0])
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs['A'].default_value = (*base, 1); mix.inputs['B'].default_value = (*stripe, 1)
        nt.links.new(mm.outputs[0], mix.inputs['Factor']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 300; n.inputs['Detail'].default_value = 4
        nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs['Fac'], bp.inputs['Height']); bp.inputs['Strength'].default_value = .35
    elif kind == 'curly':       # a bun or curls: little tight loops
        b.inputs['Roughness'].default_value = .7
        v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 140; v.feature = 'DISTANCE_TO_EDGE'
        nt.links.new(tc.outputs['Object'], v.inputs['Vector']); nt.links.new(v.outputs['Distance'], bp.inputs['Height']); bp.inputs['Strength'].default_value = .6
    else:                       # plain: shoes, glasses
        b.inputs['Roughness'].default_value = .35 if kind == 'shiny' else .6
        bp.inputs['Strength'].default_value = 0
    _mats[key] = m; return m

N = [0]
NOREMESH = {'brow', 'frames', 'laces'}
FUZZY = {'top', 'hat'}
def fuzz(o, mat):
    hm = bpy.data.materials.new('fuzz' + mat.name); hm.use_nodes = True; hb = hm.node_tree.nodes['Principled BSDF']
    hb.inputs['Base Color'].default_value = mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value[:]
    hb.inputs['Roughness'].default_value = .7
    o.data.materials.append(hm)
    ps = o.modifiers.new('fuzz', 'PARTICLE_SYSTEM').particle_system; st = ps.settings
    st.type = 'HAIR'; st.count = 6000; st.hair_length = .003; st.use_advanced_hair = True; st.normal_factor = .003; st.factor_random = .0015
    st.material = len(o.data.materials); st.root_radius = 1; st.tip_radius = 0; st.radius_scale = .00045
    st.child_type = 'INTERPOLATED'; st.rendered_child_count = 5; st.roughness_1 = .003; st.render_step = 2; st.display_step = 2
class Person:
    """parts of the same material are melted together into one smooth surface (voxel remesh + smoothing),
    so shoulders run into arms and the neck into the head, like a sculpted clay figure"""
    def __init__(self, pos, face):
        N[0] += 1; self.id = N[0]; self.pos, self.face = pos, face
        self.root = bpy.data.objects.new(f'guest{self.id}', None); bpy.context.scene.collection.objects.link(self.root)
        self.parts = {}; self.mats = {}; self.skinned = set()
    def _keep(self, name, mat, o):
        self.parts.setdefault(name, []).append(o); self.mats[name] = mat; return o
    def blob(self, name, mat, c, size, stiff=2.):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=c, segments=24, ring_count=14); o = bpy.context.object; o.scale = size
        return self._keep(name, mat, o)
    def bone(self, name, mat, a, b, r, stiff=2.):
        a, b = Vector(a), Vector(b); d = b - a
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=max(d.length, 1e-4), location=(a + b) / 2, vertices=20); o = bpy.context.object
        o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); self._keep(name, mat, o)
        for p in (a, b): self.blob(name, mat, p, (r, r, r))
    def taper(self, name, mat, a, b, r1, r2):
        """a limb that gets thinner from a to b (upper arm to elbow, thigh to knee)"""
        a, b = Vector(a), Vector(b); d = b - a
        bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=max(d.length, 1e-4), location=(a + b) / 2, vertices=24); o = bpy.context.object
        o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); self._keep(name, mat, o)
        self.blob(name, mat, a, (r1, r1, r1)); self.blob(name, mat, b, (r2, r2, r2))
    def ring(self, name, mat, c, r, t, axis):
        """a cuff or a collar"""
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=t, location=c, major_segments=32, minor_segments=10); o = bpy.context.object
        o.rotation_euler = Vector(axis).normalized().to_track_quat('Z', 'Y').to_euler(); return self._keep(name, mat, o)
    def skin_part(self, name, mat, pts, edges, sub=2):
        """a continuous body surface grown around a skeleton (Blender's Skin modifier, then smoothed):
        pts = [(position, (radius_x, radius_y))], edges = [(i, j)], the first point is the root"""
        me = bpy.data.meshes.new(f'sk{self.id}{name}'); me.from_pydata([p for p, r in pts], edges, [])
        o = bpy.data.objects.new(f'sk{self.id}{name}', me); bpy.context.scene.collection.objects.link(o)
        sk = o.modifiers.new('skin', 'SKIN'); sk.use_smooth_shade = True; sk.branch_smoothing = .6
        for i, (p, r) in enumerate(pts): me.skin_vertices[0].data[i].radius = r if isinstance(r, tuple) else (r, r)
        me.skin_vertices[0].data[0].use_root = True
        ss = o.modifiers.new('smooth', 'SUBSURF'); ss.levels = sub; ss.render_levels = sub
        self.skinned.add(name); return self._keep(name, mat, o)
    def solid(self, obj, mat):
        obj.data.materials.append(mat); obj.parent = self.root; return obj
    def finish(self):
        for name, objs in self.parts.items():
            bpy.ops.object.select_all(action='DESELECT')
            for o in objs: o.select_set(True)
            for ob in objs:                       # bake skin/smooth so the pieces can be joined
                bpy.context.view_layer.objects.active = ob
                for md in list(ob.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
            bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
            if len(objs) > 1: bpy.ops.object.join()
            o = bpy.context.view_layer.objects.active; o.name = f'g{self.id}{name}'; o.data.materials.append(self.mats[name])
            if name not in NOREMESH and name not in self.skinned:
                rm = o.modifiers.new('melt', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = .0045 if name in ('skin', 'hat') else .006; rm.use_smooth_shade = True
                sm = o.modifiers.new('soft', 'LAPLACIANSMOOTH'); sm.lambda_factor = .5; sm.iterations = 4; sm.use_volume_preserve = True
            bpy.ops.object.shade_smooth()
            if name in FUZZY:                     # a wool fuzz on knitted things, like a real jumper
                for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
                fuzz(o, self.mats[name])
            o.parent = self.root
        self.root.location = self.pos; self.root.rotation_euler = (0, 0, self.face)

SKIN = ['#e9c4a4', '#d6a682', '#b98563', '#8d5a3c', '#f0d2b8', '#a8714e']
TOPS = ['#c23a2b', '#2f4a6b', '#6e7b4a', '#d8b46a', '#7a4a6a', '#3d3d42', '#e8e0d0', '#8a5a3a', '#4a6e74']
LEGS = ['#2a2a30', '#3a3a4a', '#5a4a3a', '#232a3a']

def make_head(p, c, skin, hair, style='short', glasses=False, wide=1.0, jaw=1.0, hat=None, hatcol='#2f5fa8'):
    """a simple, friendly head: a smooth egg shape, a small round nose, round ears, two dark dot eyes, rosy cheeks"""
    sk = material('skin', skin); c = Vector(c); hk = 'curly' if style in ('curlybun', 'afro') else 'hair'; hr = material(hk, hair)
    p.blob('skin', sk, c, (.08, .068 * wide, .092))                                            # head
    p.blob('skin', sk, c + Vector((.02, 0, -.05)), (.06, .056 * wide, .05))                    # soft jaw
    for sd in (-1, 1): p.blob('skin', sk, c + Vector((-.004, sd * .07 * wide, -.01)), (.016, .014, .022))   # ears
    p.taper('skin', sk, c + Vector((.07, 0, .0)), c + Vector((.092, 0, -.016)), .014, .016)    # nose
    p.taper('skin', sk, c + Vector((-.005, 0, -.07)), c + Vector((-.01, 0, -.15)), .028, .032)  # slim neck
    for sd in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.0075, location=c + Vector((.074, sd * .028, .016)), segments=12, ring_count=8)
        p.solid(bpy.context.object, material('shiny', '#141110'))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.016, location=c + Vector((.066, sd * .04, -.018)), segments=12, ring_count=8)
        bl = p.solid(bpy.context.object, material('plain', '#e89a8a')); bl.scale = (.3, 1, .7)            # rosy cheeks
    if style in ('short', 'bun', 'bob', 'long', 'wavy', 'pony', 'curlybun'):
        p.blob('hair', hr, c + Vector((-.012, 0, .024)), (.086, .074 * wide, .082))
        p.blob('hair', hr, c + Vector((.04, 0, .062)), (.045, .068 * wide, .026))
    if style == 'short':
        for sd in (-1, 1): p.blob('hair', hr, c + Vector((.0, sd * .062 * wide, .01)), (.04, .016, .04))  # sideburns, like the reference
    if style in ('bun', 'curlybun'): p.blob('bun', material('curly' if style == 'curlybun' else 'hair', hair), c + Vector((-.085, 0, .06)), (.05, .052, .05))
    if style == 'pony': p.taper('hair', hr, c + Vector((-.085, 0, .03)), c + Vector((-.11, 0, -.15)), .032, .016)
    if style == 'bob':
        for sd in (-1, 1): p.blob('hair', hr, c + Vector((-.012, sd * .066 * wide, -.04)), (.06, .026, .07))
    if style in ('long', 'wavy'):
        p.blob('hair', hr, c + Vector((-.055, 0, -.07)), (.042, .078 * wide, .12)); p.blob('hair', hr, c + Vector((-.065, 0, -.19)), (.036, .082, .09))
        for sd in (-1, 1):
            p.taper('hair', hr, c + Vector((-.005, sd * .07 * wide, -.0)), c + Vector((.012, sd * .09, -.2)), .028, .02)
            if style == 'wavy':
                for k in range(3): p.blob('hair', hr, c + Vector((.005 * k, sd * (.086 + .008 * (k % 2)), -.07 - .055 * k)), (.025, .025, .028))
    if style == 'bald':
        for sd in (-1, 1): p.blob('hair', hr, c + Vector((-.03, sd * .06, -.005)), (.042, .022, .028))
    if hat == 'fedora':
        hm = material('cloth', '#4a3a2e')
        bpy.ops.mesh.primitive_cylinder_add(radius=.135, depth=.012, location=c + Vector((-.005, 0, .062)), vertices=40); p.solid(bpy.context.object, hm)
        bpy.ops.mesh.primitive_cylinder_add(radius=.088, depth=.095, location=c + Vector((-.005, 0, .108)), vertices=40); p.solid(bpy.context.object, hm)
        bpy.ops.mesh.primitive_cylinder_add(radius=.09, depth=.022, location=c + Vector((-.005, 0, .076)), vertices=40); p.solid(bpy.context.object, material('plain', '#1e1612'))
    if hat == 'beanie':                                                                        # a ribbed beanie sitting high, like the reference
        hm = material('knit', hatcol)
        p.blob('hat', hm, c + Vector((-.012, 0, .05)), (.088, .08 * wide, .075)); p.ring('hat', hm, c + Vector((-.004, 0, .03)), .076, .02, (0, 0, 1))
    if glasses:
        gm = material('shiny', '#2a1e18')
        for sd in (-1, 1):
            bpy.ops.mesh.primitive_torus_add(major_radius=.02, minor_radius=.0024, location=c + Vector((.083, sd * .028, .014)), major_segments=24, minor_segments=8)
            t = p.solid(bpy.context.object, gm); t.rotation_euler = (0, math.pi / 2, 0)
            p.bone('frames', gm, c + Vector((.08, sd * .048, .015)), c + Vector((.0, sd * .07 * wide, .02)), .0022)
        p.bone('frames', gm, c + Vector((.087, -.009, .016)), c + Vector((.087, .009, .016)), .0022)

def sweater(p, tp, z0, bw=1.0, lean=0., neck='crew', arm_targets=None):
    """an oversized jumper grown around the spine and arms as one surface: hips, waist, chest, sloping shoulders,
    sleeves that are a little puffy at the elbow and gathered at a ribbed cuff"""
    lx = lean * .1
    pts = [((0, 0, z0 + .12), (.12, .16 * bw)), ((lx * .4, 0, z0 + .26), (.11, .15 * bw)), ((lx * .8, 0, z0 + .4), (.115, .165 * bw)),
           ((lx, 0, z0 + .5), (.085, .13 * bw)), ((lx, 0, z0 + .56), (.045, .045))]
    edges = [(0, 1), (1, 2), (2, 3), (3, 4)]
    for sd, (el, wr) in zip((-1, 1), arm_targets):
        sh = Vector((lx, sd * .17 * bw, z0 + .49)); i = len(pts)
        mid = sh.lerp(el, .5)
        pts += [(sh, .055 * bw), (mid, .052 * bw), (el, .05 * bw), (el.lerp(wr, .5), .046), (wr, .04)]
        edges += [(3, i), (i, i + 1), (i + 1, i + 2), (i + 2, i + 3), (i + 3, i + 4)]
    p.skin_part('top', tp, pts, edges)
    for sd, (el, wr) in zip((-1, 1), arm_targets): p.ring('top', tp, wr, .036, .011, (wr - el))   # ribbed cuffs
    p.ring('top', tp, (0, 0, z0 + .1), .135 * bw, .022, (0, 0, 1))                                 # ribbed hem
    if neck == 'turtle': p.skin_part('top', tp, [((lx, 0, z0 + .53), .045), ((lx, 0, z0 + .63), .04)], [(0, 1)], 1)
    else: p.ring('top', tp, (lx, 0, z0 + .555), .042, .014, (0, 0, 1))
    return Vector((lx, 0, z0 + .5))

def hand(p, sk, wr, d, sd, curl=0.):
    """a slim wrist, a palm and four fingers and a thumb, grown as one smooth hand"""
    d = Vector(d).normalized(); side = Vector((-d.y, d.x, 0)).normalized() * -sd; up = Vector((0, 0, 1))
    palm = wr + d * .045
    pts = [(wr, .02), (wr + d * .02, (.024, .02)), (palm, (.03, .014))]; edges = [(0, 1), (1, 2)]
    for k in range(4):
        o = side * (.018 * (k - 1.5) / 1.5); ln = .045 - .006 * abs(k - 1.5)
        base = palm + d * .02 + o; tip = base + d * ln * (1 - curl) - up * (.012 + ln * curl)
        i = len(pts); pts += [(base, .0085), (base.lerp(tip, .5), .0078), (tip, .0068)]; edges += [(2, i), (i, i + 1), (i + 1, i + 2)]
    tb = wr + d * .03 - side * .022; tt = tb + d * .03 - side * .012; i = len(pts)
    pts += [(tb, .01), (tt, .008)]; edges += [(1, i), (i, i + 1)]
    p.skin_part('skin', sk, pts, edges, 2)

def sneakers(p, pos, col, sd):
    s = Vector(pos)
    p.blob('shoes', material('plain', col), s + Vector((.01, 0, .035)), (.075, .043, .032))
    p.blob('soles', material('plain', '#efe8dc'), s + Vector((.012, 0, .012)), (.085, .047, .014))
    for k in range(3): p.bone('laces', material('plain', '#f4efe6'), s + Vector((.02 + .018 * k, -.022, .062)), s + Vector((.02 + .018 * k, .022, .062)), .003)

def seated(pos, face, seat=.46, table=.76, top=None, legs=None, skin=None, hair='#3a2618', style='short', glasses=False,
           arms='table', build=1.0, lean=.0, fem=False, hat=None, skirt=False, shoes='#2f5fa8', plaid=None, neck='crew', hatcol='#2f5fa8', hold=None):
    p = Person(pos, face); tp = material('knit', top or R.choice(TOPS))
    lk = ('plaid:' + plaid) if plaid else 'cloth'; lg = material(lk, legs or R.choice(LEGS))
    skin = skin or R.choice(SKIN); sk = material('skin', skin); bw = build; z0 = seat + .02
    # legs: one smooth surface from the seat down both legs (trousers), or a skirt with bare shins
    if skirt:
        p.skin_part('legs', lg, [((-.02, 0, z0 + .1), (.12, .17)), ((.2, 0, z0 + .09), (.12, .2)), ((.44, 0, z0 + .06), (.1, .22))], [(0, 1), (1, 2)])
        for sd in (-1, 1): p.skin_part('skin', sk, [((.42, sd * .09, z0 + .02), .034), ((.45, sd * .09, .32), .03), ((.46, sd * .095, .1), .022)], [(0, 1), (1, 2)])
    else:
        pts = [((0, 0, z0 + .09), (.11, .15 * bw))]; edges = []
        for sd in (-1, 1):
            i = len(pts); pts += [((.02, sd * .085, z0 + .08), .075 * bw), ((.24, sd * .095, z0 + .085), .07 * bw), ((.43, sd * .1, z0 + .07), .06),
                                  ((.45, sd * .1, .32), .056), ((.46, sd * .1, .13), .056)]
            edges += [(0, i), (i, i + 1), (i + 1, i + 2), (i + 2, i + 3), (i + 3, i + 4)]
        p.skin_part('legs', lg, pts, edges)
        for sd in (-1, 1): p.ring('legs', lg, (.46, sd * .1, .14), .058, .015, (0, 0, 1))
    for sd in (-1, 1):
        p.taper('socks', material('knit', '#efe8dc'), (.46, sd * .1, .13), (.46, sd * .1, .06), .026, .026)
        sneakers(p, (.47, sd * .1, 0), shoes, sd)
    # arms: where the elbows and wrists go for this pose
    tg = []
    for sd in (-1, 1):
        if arms == 'chin' and sd == 1:
            el = Vector((.3, sd * .15, table + .04)); wr = Vector((.2, sd * .05, z0 + .56))
        elif arms == 'cup' and sd == 1:
            el = Vector((.2, sd * .22, table + .05)); wr = Vector((.3, sd * .12, table + .12))
        elif arms == 'write':
            el = Vector((.2, sd * .22, table + .04)); wr = Vector((.36, sd * (.06 if sd == 1 else .14), table + .03))
        elif arms == 'type':
            el = Vector((.2, sd * .21, table + .04)); wr = Vector((.36, sd * .09, table + .035))
        elif arms == 'read':
            el = Vector((.22, sd * .2, table + .04)); wr = Vector((.36, sd * .1, table + .1))
        else:
            el = Vector((.2, sd * .22 * bw, table + .04)); wr = Vector((.37, sd * .12, table + .03))
        tg.append((el, wr))
    t = sweater(p, tp, z0, bw, lean, neck, tg)
    for sd, (el, wr) in zip((-1, 1), tg):
        d = (wr - el) if not (arms == 'chin' and sd == 1) else Vector((-.05, 0, .1))
        hand(p, sk, wr, d, sd, curl=.5 if (arms in ('cup', 'read') or (arms == 'chin' and sd == 1)) else .1)
    if hold == 'book':                                                     # an open book held over the table
        bm = material('plain', '#f2ece0'); bpy.ops.mesh.primitive_cube_add(size=1, location=(.42, 0, table + .14)); bk = p.solid(bpy.context.object, bm); bk.scale = (.15, .26, .012); bk.rotation_euler = (0, -.6, 0)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(.425, 0, table + .135)); cv = p.solid(bpy.context.object, material('plain', '#9a3a2a')); cv.scale = (.155, .27, .006); cv.rotation_euler = (0, -.6, 0)
    if hold == 'cup':                                                      # a takeaway cup in the right hand
        cm = material('plain', '#f4efe6'); wr = tg[1][1]
        bpy.ops.mesh.primitive_cylinder_add(radius=.035, depth=.11, location=wr + Vector((.05, -.02, .03))); p.solid(bpy.context.object, cm)
        bpy.ops.mesh.primitive_cylinder_add(radius=.037, depth=.015, location=wr + Vector((.05, -.02, .09))); p.solid(bpy.context.object, material('plain', '#2a2420'))
    if hold == 'notebook':                                                 # an open notebook and a pencil in the writing hand
        pm = material('plain', '#f4eee2'); bpy.ops.mesh.primitive_cube_add(size=1, location=(.4, 0, table + .008)); nb = p.solid(bpy.context.object, pm); nb.scale = (.2, .3, .01)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(.4, 0, table + .003)); cv = p.solid(bpy.context.object, material('plain', '#2f5fa8')); cv.scale = (.21, .31, .005)
        for k in range(5):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(.33 + k * .03, -.04, table + .014)); ln = p.solid(bpy.context.object, material('plain', '#9a948a')); ln.scale = (.003, .1, .001)
        wr = tg[1][1]; bpy.ops.mesh.primitive_cylinder_add(radius=.005, depth=.15, location=wr + Vector((.06, -.03, .02))); pc = p.solid(bpy.context.object, material('plain', '#d8a840')); pc.rotation_euler = (.5, .7, 0)
    if hold == 'laptop':                                                   # an open laptop, hands on the keys
        lm = material('shiny', '#b8b6b2'); bpy.ops.mesh.primitive_cube_add(size=1, location=(.42, 0, table + .01)); lb = p.solid(bpy.context.object, lm); lb.scale = (.22, .32, .015)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(.54, 0, table + .12)); ls = p.solid(bpy.context.object, lm); ls.scale = (.012, .32, .21); ls.rotation_euler = (0, -.25, 0)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(.533, 0, table + .12)); sc_ = p.solid(bpy.context.object, material('plain', '#cfe0e8')); sc_.scale = (.004, .29, .18); sc_.rotation_euler = (0, -.25, 0)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.012, location=(.56, 0, table + .2)); p.solid(bpy.context.object, material('plain', '#e8e6e2'))   # a little sticker on the lid
    if hold == 'tablet':
        bpy.ops.mesh.primitive_cube_add(size=1, location=(.4, 0, table + .12)); tb = p.solid(bpy.context.object, material('shiny', '#3a3633')); tb.scale = (.17, .24, .01); tb.rotation_euler = (0, -.9, 0)
    make_head(p, (.02 + t.x * 1.3, 0, z0 + .7), skin, hair, style, glasses, wide=.95 + .08 * bw, hat=hat, hatcol=hatcol)
    p.finish(); return p

def standing(pos, face, top='#e8e0d0', apron='#2e3a30', skin=None, hair='#6b4226', style='curlybun', glasses=False):
    p = Person(pos, face); tp = material('knit', top); ap = material('cloth', apron); lg = material('cloth', '#5a4a3e')
    skin = skin or R.choice(SKIN); sk = material('skin', skin)
    pts = [((0, 0, .95), (.11, .15))]; edges = []
    for sd in (-1, 1):
        i = len(pts); pts += [((0, sd * .085, .92), .072), ((0, sd * .088, .5), .058), ((0, sd * .09, .15), .056)]; edges += [(0, i), (i, i + 1), (i + 1, i + 2)]
    p.skin_part('legs', lg, pts, edges)
    for sd in (-1, 1): p.ring('legs', lg, (0, sd * .09, .16), .058, .015, (0, 0, 1)); sneakers(p, (.03, sd * .09, 0), '#d8a840', sd)
    tg = [(Vector((.1, sd * .24, 1.06)), Vector((.32, sd * .14, 1.17))) for sd in (-1, 1)]
    sweater(p, tp, .83, 1.0, 0, 'turtle', tg)
    p.blob('apron', ap, (.075, 0, 1.0), (.035, .15, .2))
    for sd, (el, wr) in zip((-1, 1), tg): hand(p, sk, wr, wr - el, sd, .2)
    make_head(p, (.0, 0, 1.53), skin, hair, style, glasses)
    p.finish(); return p

def place_all(W2, ROUND, tx, bx):
    bq = -W2 + .62
    seated((bq, -1.1, 0), 0, seat=.5, top='#d9706a', hair='#1e1612', style='long', skin='#d6a682', fem=True, skirt=True, legs='#d8a840', plaid='#f2e6c8', shoes='#d8a840', arms='write', hold='notebook', lean=.4)
    seated((tx + .78, -2.2, 0), math.pi, top='#2f5fa8', hair='#5a3a2a', style='short', glasses=True, skin='#f0d2b8', hat='fedora', legs='#5a4a3e', shoes='#f2ede4', arms='type', hold='laptop')
    seated((tx + .78, 2.15, 0), math.pi, arms='chin', top='#b8562e', hair='#a87a48', style='wavy', skin='#e9c4a4', fem=True, legs='#2f5fa8', plaid='#f2e6c8')
    seated((bq, 3.2, 0), 0, seat=.5, top='#3d3d42', hair='#c8c2b8', style='bald', glasses=True, skin='#b98563', legs='#6b5a48', shoes='#2a201a')
    seated((tx + .78, 3.2, 0), math.pi, top='#7a4a6a', hair='#1e1612', style='long', skin='#8d5a3c', arms='read', fem=True, skirt=True, legs='#3d4a3a', neck='turtle', hold='book')
    looks = [dict(top='#e8a0a0', hair='#1e1612', style='short', skin='#6e4630', hat='beanie', hatcol='#2f5fa8', legs='#2f5fa8', plaid='#f2e6c8', shoes='#2f5fa8'),
             dict(top='#efe6d6', hair='#6b4226', style='wavy', glasses=True, skin='#e9c4a4', arms='cup', fem=True, legs='#6b5a48', hold='cup'),
             dict(top='#2f5fa8', hair='#5a3a26', style='curlybun', skin='#e9c4a4', fem=True, skirt=True, legs='#d8a840', plaid='#f2e6c8', neck='turtle', shoes='#d8a840'),
             dict(top='#6e7b4a', hair='#c8c2b8', style='short', glasses=True, skin='#f0d2b8', legs='#3a3a4a', shoes='#f2ede4', arms='read', hold='tablet')]
    k = 0
    for (rx, ry), who in zip(ROUND, ((0, 2.2), (2.2, 4.3))):
        for a in who:
            seated((rx + math.cos(a) * .78, ry + math.sin(a) * .78, 0), a + math.pi, lean=.3, **looks[k]); k += 1
    standing((bx + .95, 1.6, 0), math.pi, top='#efe6d6', hair='#5a3a26', style='curlybun', skin='#d6a682', glasses=True)
