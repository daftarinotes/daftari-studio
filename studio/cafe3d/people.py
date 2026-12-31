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
    b.inputs['Base Color'].default_value = (*_srgb(hexcol), 1)
    tc = nt.nodes.new('ShaderNodeTexCoord'); bp = nt.nodes.new('ShaderNodeBump'); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if kind == 'knit':          # chunky knit: little vertical stitches
        b.inputs['Roughness'].default_value = .85
        if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value = .5
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 1)
        w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'X'; w.inputs['Scale'].default_value = 60; w.inputs['Distortion'].default_value = 1.5
        v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 120
        mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'
        nt.links.new(tc.outputs['Object'], w.inputs['Vector']); nt.links.new(tc.outputs['Object'], v.inputs['Vector'])
        nt.links.new(w.outputs['Fac'], mx.inputs[0]); nt.links.new(v.outputs['Distance'], mx.inputs[1]); nt.links.new(mx.outputs[0], bp.inputs['Height'])
        bp.inputs['Strength'].default_value = .35
    elif kind == 'cloth':       # trousers and aprons: a fine woven look
        b.inputs['Roughness'].default_value = .8
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 260; n.inputs['Detail'].default_value = 2
        nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs['Fac'], bp.inputs['Height']); bp.inputs['Strength'].default_value = .15
    elif kind == 'skin':        # soft skin with a little light passing through, and fine pores
        b.inputs['Roughness'].default_value = .5
        if 'Subsurface Weight' in b.inputs:
            b.inputs['Subsurface Weight'].default_value = .25; b.inputs['Subsurface Radius'].default_value = (.9, .45, .3)
            if 'Subsurface Scale' in b.inputs: b.inputs['Subsurface Scale'].default_value = .01
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 400
        nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs['Fac'], bp.inputs['Height']); bp.inputs['Strength'].default_value = .04
    elif kind == 'hair':        # strands combed back from the face
        b.inputs['Roughness'].default_value = .45
        w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'Y'; w.inputs['Scale'].default_value = 90; w.inputs['Distortion'].default_value = 4
        nt.links.new(tc.outputs['Object'], w.inputs['Vector']); nt.links.new(w.outputs['Fac'], bp.inputs['Height']); bp.inputs['Strength'].default_value = .3
    else:                       # plain: shoes, glasses
        b.inputs['Roughness'].default_value = .35 if kind == 'shiny' else .6
        bp.inputs['Strength'].default_value = 0
    _mats[key] = m; return m

N = [0]
NOREMESH = {'brow', 'frames'}
class Person:
    """parts of the same material are melted together into one smooth surface (voxel remesh + smoothing),
    so shoulders run into arms and the neck into the head, like a sculpted clay figure"""
    def __init__(self, pos, face):
        N[0] += 1; self.id = N[0]; self.pos, self.face = pos, face
        self.root = bpy.data.objects.new(f'guest{self.id}', None); bpy.context.scene.collection.objects.link(self.root)
        self.parts = {}; self.mats = {}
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
    def solid(self, obj, mat):
        obj.data.materials.append(mat); obj.parent = self.root; return obj
    def finish(self):
        for name, objs in self.parts.items():
            bpy.ops.object.select_all(action='DESELECT')
            for o in objs: o.select_set(True)
            bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
            if len(objs) > 1: bpy.ops.object.join()
            o = bpy.context.view_layer.objects.active; o.name = f'g{self.id}{name}'; o.data.materials.append(self.mats[name])
            if name not in NOREMESH:
                rm = o.modifiers.new('melt', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = .006; rm.use_smooth_shade = True
                sm = o.modifiers.new('soft', 'LAPLACIANSMOOTH'); sm.lambda_factor = .6; sm.iterations = 6; sm.use_volume_preserve = True
            bpy.ops.object.shade_smooth(); o.parent = self.root
        self.root.location = self.pos; self.root.rotation_euler = (0, 0, self.face)

SKIN = ['#e9c4a4', '#d6a682', '#b98563', '#8d5a3c', '#f0d2b8', '#a8714e']
TOPS = ['#c23a2b', '#2f4a6b', '#6e7b4a', '#d8b46a', '#7a4a6a', '#3d3d42', '#e8e0d0', '#8a5a3a', '#4a6e74']
LEGS = ['#2a2a30', '#3a3a4a', '#5a4a3a', '#232a3a']

def make_head(p, c, skin, hair, style='short', glasses=False, wide=1.0, jaw=1.0):
    """a head with a real face shape: skull, cheeks, jaw and chin, nose, ears, brow; eyes are small dark beads"""
    sk = material('skin', skin); hr = material('hair', hair); c = Vector(c)
    p.blob('skin', sk, c, (.09, .085 * wide, .105))                                           # skull
    p.blob('skin', sk, c + Vector((.035, 0, -.055)), (.06, .07 * wide * jaw, .06))            # jaw
    p.blob('skin', sk, c + Vector((.07, 0, -.085)), (.03, .035, .03), 2.5)                    # chin
    for s in (-1, 1):
        p.blob('skin', sk, c + Vector((.06, s * .045, -.03)), (.035, .035, .035), 2.5)        # cheeks
        p.blob('skin', sk, c + Vector((-.005, s * .088 * wide, -.01)), (.015, .012, .028), 3) # ears
    p.bone('skin', sk, c + Vector((.088, 0, .0)), c + Vector((.107, 0, -.035)), .016, 3)      # nose
    p.bone('skin', sk, c + Vector((0, 0, -.1)), c + Vector((-.01, 0, -.16)), .045)            # neck
    for s in (-1, 1):                                                                          # eyes and eyebrows
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.009, location=(0, 0, 0), segments=12, ring_count=8)
        e = p.solid(bpy.context.object, material('plain', '#141110')); e.location = c + Vector((.083, s * .032, .012))
        p.bone('brow', material('hair', hair), c + Vector((.084, s * .018, .036)), c + Vector((.078, s * .05, .034)), .006, 3)
    # hair
    if style in ('short', 'bun', 'bob', 'long'):
        p.blob('hair', hr, c + Vector((-.015, 0, .03)), (.093, .09 * wide, .09))
        p.blob('hair', hr, c + Vector((.045, 0, .075)), (.05, .08 * wide, .03), 2.5)           # fringe line over the forehead
    if style == 'bun': p.blob('hair', hr, c + Vector((-.085, 0, .08)), (.04, .045, .04), 3)
    if style == 'bob':
        for s in (-1, 1): p.blob('hair', hr, c + Vector((-.01, s * .08 * wide, -.04)), (.06, .03, .07))
    if style == 'long': p.blob('hair', hr, c + Vector((-.06, 0, -.09)), (.04, .085, .14))
    if style == 'bald':
        for s in (-1, 1): p.blob('hair', hr, c + Vector((-.04, s * .07, -.005)), (.04, .03, .03), 3)
    if glasses:                                                                                # thin round frames
        gm = material('shiny', '#2a1e18')
        for s in (-1, 1):
            bpy.ops.mesh.primitive_torus_add(major_radius=.022, minor_radius=.0028, location=(0, 0, 0))
            t = p.solid(bpy.context.object, gm); t.location = c + Vector((.093, s * .033, .01)); t.rotation_euler = (0, math.pi / 2, 0)
            p.bone('frames', gm, c + Vector((.088, s * .055, .012)), c + Vector((.0, s * .09 * wide, .02)), .0025, 4)
        p.bone('frames', gm, c + Vector((.097, -.011, .014)), c + Vector((.097, .011, .014)), .0025, 4)

def seated(pos, face, seat=.46, table=.76, top=None, legs=None, skin=None, hair='#3a2618', style='short', glasses=False,
           arms='table', build=1.0, lean=.0):
    """someone sitting at a table, facing `face`; build > 1 is broader"""
    p = Person(pos, face); tp = material('knit', top or R.choice(TOPS)); lg = material('cloth', legs or R.choice(LEGS))
    skin = skin or R.choice(SKIN); sk = material('skin', skin); bw = build
    z0 = seat + .02
    # trousers: hips and legs, sitting
    p.blob('legs', lg, (0, 0, z0 + .08), (.14, .17 * bw, .1))
    for s in (-1, 1):
        p.bone('legs', lg, (0, s * .09, z0 + .08), (.42, s * .1, z0 + .07), .07 * bw)
        p.bone('legs', lg, (.42, s * .1, z0 + .06), (.45, s * .1, .1), .058)
        p.blob('shoes', material('shiny', '#2a201a'), (.5, s * .1, .045), (.08, .045, .04))
    # jumper: belly, chest, shoulders and arms all one soft surface
    lx = lean * .12
    p.blob('top', tp, (.0 + lx * .5, 0, z0 + .2), (.13 * bw, .17 * bw, .14))
    p.blob('top', tp, (.01 + lx, 0, z0 + .4), (.12 * bw, .19 * bw, .14))
    for s in (-1, 1):
        sh = Vector((lx, s * .19 * bw, z0 + .5))
        if arms == 'chin' and s == 1:
            el = Vector((.3, s * .15, table + .04)); hand = Vector((.2 + lx, s * .04, z0 + .66))
        elif arms == 'cup' and s == 1:
            el = Vector((.2, s * .22, table + .1)); hand = Vector((.4, s * .14, table + .08))
        else:
            el = Vector((.2, s * .21 * bw, table + .1)); hand = Vector((.4, s * .1, table + .04))
        p.bone('top', tp, sh, el, .055 * bw); p.bone('top', tp, el, hand - (hand - el).normalized() * .05, .045)
        p.blob('skin', sk, hand, (.045, .035, .025), 2.5)                                     # hand
        p.bone('skin', sk, hand + Vector((.03, 0, 0)), hand + Vector((.05, -s * .02, -.005)), .012, 3)  # thumb
    make_head(p, (.03 + lx * 1.3, 0, z0 + .66), skin, hair, style, glasses, wide=.95 + .1 * bw, jaw=.9 + .15 * (bw - 1))
    p.finish(); return p

def standing(pos, face, top='#e8e0d0', apron='#2e3a30', skin=None, hair='#6b4226', style='bun', glasses=False):
    p = Person(pos, face); tp = material('knit', top); ap = material('cloth', apron); lg = material('cloth', '#2a2a30')
    skin = skin or R.choice(SKIN); sk = material('skin', skin)
    for s in (-1, 1):
        p.bone('legs', lg, (0, s * .09, .08), (0, s * .09, .9), .07); p.blob('shoes', material('shiny', '#2a201a'), (.04, s * .09, .04), (.09, .045, .04))
    p.blob('top', tp, (0, 0, 1.05), (.13, .18, .16)); p.blob('top', tp, (0, 0, 1.3), (.12, .2, .16))
    p.blob('apron', ap, (.06, 0, 1.0), (.08, .17, .22))
    for s in (-1, 1):
        sh = Vector((0, s * .2, 1.42)); el = Vector((.12, s * .25, 1.17)); hand = Vector((.4, s * .15, 1.17))
        p.bone('top', tp, sh, el, .055); p.bone('top', tp, el, hand - (hand - el).normalized() * .05, .045)
        p.blob('skin', sk, hand, (.045, .035, .025), 2.5)
    make_head(p, (0, 0, 1.6), skin, hair, style, glasses)
    p.finish(); return p

def place_all(W2, ROUND, tx, bx):
    bq = -W2 + .62
    seated((bq, -1.1, 0), 0, seat=.5, top='#c23a2b', hair='#1e1612', style='bun', skin='#d6a682')
    seated((tx + .78, -2.2, 0), math.pi, top='#2f4a6b', hair='#5a3a2a', style='short', glasses=True, build=1.15, skin='#f0d2b8')
    seated((tx + .78, 2.15, 0), math.pi, arms='chin', top='#b8562e', hair='#a87a48', style='long', skin='#e9c4a4')
    seated((bq, 3.2, 0), 0, seat=.5, top='#3d3d42', hair='#c8c2b8', style='bald', glasses=True, build=1.2, skin='#b98563')
    seated((tx + .78, 3.2, 0), math.pi, top='#7a4a6a', hair='#1e1612', style='bob', skin='#8d5a3c', arms='cup')
    looks = [dict(top='#6e7b4a', hair='#3a2618', style='short', skin='#a8714e', build=1.1),
             dict(top='#e8e0d0', hair='#6b4226', style='long', glasses=True, skin='#e9c4a4', arms='cup'),
             dict(top='#4a6e74', hair='#1e1612', style='bun', skin='#8d5a3c'),
             dict(top='#8a5a3a', hair='#c8c2b8', style='short', glasses=True, skin='#f0d2b8', build=1.15)]
    k = 0
    for (rx, ry), who in zip(ROUND, ((0, 2.2), (2.2, 4.3))):
        for a in who:
            seated((rx + math.cos(a) * .78, ry + math.sin(a) * .78, 0), a + math.pi, lean=.3, **looks[k]); k += 1
    standing((bx + .95, 1.6, 0), math.pi, hair='#6b4226', style='bun', skin='#d6a682', glasses=True)
