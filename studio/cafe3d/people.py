"""Simple clay-like café guests and a barista, in the spirit of stop-motion figures: round heads, a nose, two dot eyes,
no other face details. Everything is built from spheres and cylinders so it renders fast."""
import bpy, math, random
from mathutils import Vector, Matrix

R = random.Random(11)
def _srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
_mats = {}
def clay(hexcol):
    """a soft matt clay surface with faint thumb-print bumps"""
    if hexcol in _mats: return _mats[hexcol]
    m = bpy.data.materials.new('clay' + hexcol); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*_srgb(hexcol), 1); b.inputs['Roughness'].default_value = .62
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 90; nz.inputs['Detail'].default_value = 3
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .08
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    _mats[hexcol] = m; return m

class Fig:
    def __init__(self, pos, face):
        self.root = bpy.data.objects.new('person', None); bpy.context.scene.collection.objects.link(self.root)
        self.root.location = pos; self.root.rotation_euler = (0, 0, face)
    def _add(self, o, m):
        o.data.materials.append(m); bpy.ops.object.shade_smooth(); o.parent = self.root; return o
    def ball(self, c, r, m, scale=(1, 1, 1)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=c, segments=24, ring_count=12); o = bpy.context.object
        o.scale = scale; return self._add(o, m)
    def limb(self, a, b, r, m):
        a, b = Vector(a), Vector(b); d = b - a
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(a + b) / 2, vertices=16); o = bpy.context.object
        o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); self._add(o, m)
        self.ball(a, r, m); self.ball(b, r, m)

SKIN = ['#e9c4a4', '#d6a682', '#b98563', '#8d5a3c', '#f0d2b8', '#a8714e']
HAIR = ['#3a2618', '#1e1612', '#6b4226', '#a87a48', '#c8c2b8', '#5a3a2a']
TOPS = ['#c23a2b', '#2f4a6b', '#6e7b4a', '#d8b46a', '#7a4a6a', '#3d3d42', '#e8e0d0', '#8a5a3a', '#4a6e74']
LEGS = ['#2a2a30', '#3a3a4a', '#5a4a3a', '#232a3a']

def head(f, z, x=0, skin=None, hair=None, bun=False, bob=False, tilt=0):
    skin = clay(skin or R.choice(SKIN)); hair = clay(hair or R.choice(HAIR))
    c = Vector((x, 0, z))
    f.ball(c, .105, skin, (1, .95, 1.08))
    f.ball(c + Vector((-.018, 0, .03)), .108, hair, (1, 1, .92) if not bob else (1.05, 1.08, 1.05))   # hair cap, a bit back
    if bun: f.ball(c + Vector((-.09, 0, .07)), .045, hair)
    f.ball(c + Vector((.1, 0, -.01)), .024, skin, (1, .9, 1))                                          # the nose
    for s in (-1, 1): f.ball(c + Vector((.093, s * .035, .022)), .009, clay('#151210'))                # two dot eyes
    f.ball(c + Vector((0, 0, -.12)), .045, skin, (1, 1, 1.2))                                          # neck

def seated(pos, face, seat=.46, table=.76, top=None, legs=None, skin=None, hair=None, bun=False, lean=0., arms='table', mug=False):
    """a guest sitting, facing `face` (radians), hands on the table in front"""
    f = Fig(pos, face); topm = clay(top or R.choice(TOPS)); legm = clay(legs or R.choice(LEGS))
    hip = Vector((0, 0, seat + .07))
    f.ball(hip + Vector((.04 + lean * .1, 0, .27)), .17, topm, (.85, 1.12, 1.55))                       # body (a jumper)
    f.ball(hip + Vector((.02, 0, .03)), .14, legm, (1, 1.15, .6))                                       # lap
    for s in (-1, 1):
        f.limb((.05, s * .09, seat + .06), (.42, s * .1, seat + .07), .06, legm)                       # thighs
        f.limb((.42, s * .1, seat + .07), (.45, s * .1, .07), .052, legm)                               # shins
        f.ball((.5, s * .1, .05), .055, clay('#2a201a'), (1.6, .9, .7))                                 # shoes
        sh = Vector((.05 + lean * .1, s * .19, seat + .53))
        if arms == 'table':
            el = Vector((.22, s * .2, table + .1)); hand = Vector((.4, s * .1, table + .04))
        elif arms == 'chin' and s == 1:
            el = Vector((.32, s * .16, table + .05)); hand = Vector((.22, s * .05, seat + .66))
        else:
            el = Vector((.2, s * .2, table + .12)); hand = Vector((.38, s * .08, table + .05))
        f.limb(sh, el, .048, topm); f.limb(el, hand, .044, topm); f.ball(hand, .038, clay(skin or '#e0b896'))
    head(f, seat + .78, .06 + lean * .12, skin, hair, bun)
    return f

def standing(pos, face, top=None, apron='#2e3a30', skin=None, hair=None, bun=False):
    """the barista: standing, hands resting on the counter"""
    f = Fig(pos, face); topm = clay(top or '#e8e0d0'); ap = clay(apron); legm = clay('#2a2a30')
    for s in (-1, 1): f.limb((0, s * .1, .05), (0, s * .1, .85), .065, legm); f.ball((.06, s * .1, .04), .06, clay('#2a201a'), (1.6, .9, .7))
    f.ball((0, 0, 1.2), .2, topm, (.8, 1.05, 1.6)); f.ball((.07, 0, 1.0), .19, ap, (.55, 1.0, 1.5))
    for s in (-1, 1):
        sh = Vector((0, s * .21, 1.42)); el = Vector((.16, s * .26, 1.18)); hand = Vector((.42, s * .16, 1.16))
        f.limb(sh, el, .05, topm); f.limb(el, hand, .045, topm); f.ball(hand, .04, clay(skin or '#e0b896'))
    head(f, 1.68, 0, skin, hair, bun)
    return f

def place_all(W2, ROUND, tx, bx):
    """the guests: at the little tables along the banquette, around the round tables, and a barista behind the bar"""
    bq = -W2 + .62                                                  # sitting on the banquette
    seated((bq, -1.1, 0), 0, seat=.5, arms='table', top='#c23a2b', hair='#1e1612', bun=True)
    seated((tx + .78, -2.2, 0), math.pi, arms='table', top='#2f4a6b')
    seated((tx + .78, 2.15, 0), math.pi, arms='chin', top='#d8b46a', hair='#a87a48')
    seated((bq, 3.2, 0), 0, seat=.5, top='#3d3d42', hair='#c8c2b8')
    seated((tx + .78, 3.2, 0), math.pi, top='#7a4a6a', hair='#3a2618', bun=True)
    for (rx, ry), who in zip(ROUND, ((0, 2.2), (2.2, 4.3))):
        for a in who:
            seated((rx + math.cos(a) * .78, ry + math.sin(a) * .78, 0), a + math.pi, table=.76, lean=.3)
    standing((bx + .95, 1.6, 0), math.pi, hair='#6b4226', bun=True)  # behind the bar, facing the room
