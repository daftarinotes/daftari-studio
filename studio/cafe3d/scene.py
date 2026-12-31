"""The café library, built in Blender from code (runs headless with the bpy module).
python3 scene.py <camera> <out.png> [samples] [scale%]"""
import bpy, addon_utils, math, random, sys, os
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, 'tex')
addon_utils.enable('cycles', default_set=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
R = random.Random(5)

def mat(name, col, rough=.5, metal=0., emit=None, estr=0., img=None, spec=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if img:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(img); nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = estr
    return m

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in c)

def box(name, loc, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.scale = size; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(m)
    bev = o.modifiers.new('b', 'BEVEL'); bev.width = min(.012, min(size) / 3); bev.segments = 2
    return o

def cyl(name, loc, r, h, m, verts=32, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o

def plane(name, loc, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.scale = (size[0], size[1], 1); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(m); return o

# ---------------- materials
WALL = mat('wall', srgb('#b89a74'), .9)
DARKWOOD = mat('darkwood', srgb('#3a2418'), .45)
WOOD = mat('wood', srgb('#6b4428'), .5)
PANEL = mat('panel', srgb('#4a2c1c'), .4)
BLACK = mat('black', srgb('#1e1d1f'), .5)
BRASS = mat('brass', srgb('#c99a4e'), .28, 1.)
COPPER = mat('copper', srgb('#c46a3a'), .25, 1.)
REDLEATHER = mat('redleather', srgb('#7a1f24'), .38)
GREENLEATHER = mat('greenleather', srgb('#2c5a3c'), .36)
REDLAQ = mat('redlaq', srgb('#8e2a26'), .3)
SOFA = mat('sofa', srgb('#8d7f68'), .85)
TABLETOP = mat('tabletop', srgb('#26262a'), .35)
WHITE = mat('cup', srgb('#f2eee6'), .2)
FLOOR = mat('floor', srgb('#3e2616'), .5)
RUG = mat('rug', (1, 1, 1), .95, img=os.path.join(TEX, 'rug.png'))
SHADE = mat('shade', srgb('#e8d6a8'), .6, emit=srgb('#ffd59a'), estr=6)
PLASTER = mat('ceiling', srgb('#cbb894'), .9)

def grain(m, c1, c2, scale=6., bump=.15):
    """wood grain: a stretched wave texture between two browns, with a little bump"""
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 14)
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = scale; wv.inputs['Distortion'].default_value = 6; wv.inputs['Detail'].default_value = 3
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*srgb(c1), 1); cr.color_ramp.elements[1].color = (*srgb(c2), 1)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    nt.links.new(wv.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])

def plaster(m, c1, c2):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 8
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*srgb(c1), 1); cr.color_ramp.elements[1].color = (*srgb(c2), 1)
    nt.links.new(nz.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    nz2 = nt.nodes.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 40; bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .06
    nt.links.new(nz2.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])

grain(WOOD, '#5a3620', '#7a4c2c'); grain(DARKWOOD, '#2a180e', '#43281a', 5); grain(PANEL, '#3a2014', '#52301c', 4, .08)
plaster(WALL, '#a88560', '#c4a27a'); plaster(PLASTER, '#a58a66', '#bba07c')
# rugs: a soft woven bump
# a wood floor with planks: a brick texture drives the colour
nt = FLOOR.node_tree; b = nt.nodes['Principled BSDF']
br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Color1'].default_value = (*srgb('#4a2e1a'), 1); br.inputs['Color2'].default_value = (*srgb('#3a2414'), 1)
br.inputs['Mortar'].default_value = (*srgb('#2a1a10'), 1); br.inputs['Scale'].default_value = 7.0; br.inputs['Mortar Size'].default_value = .004
br.offset = .5; br.squash = 4; br.inputs['Brick Width'].default_value = 1.2; br.inputs['Row Height'].default_value = .12; nt.links.new(br.outputs['Color'], b.inputs['Base Color'])

# books: random colour per book from a palette
BOOK = bpy.data.materials.new('book'); BOOK.use_nodes = True; nt = BOOK.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .6
oi = nt.nodes.new('ShaderNodeObjectInfo'); ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
pal = ['#7a1f24', '#2c3a5a', '#d8c9a8', '#3c6a5c', '#c08a3a', '#1e1e22', '#8a5a3a', '#efe8da', '#5a3050', '#b84a32', '#486a8c', '#a89060']
els = ramp.color_ramp.elements
for i, h in enumerate(pal):
    e = els[i] if i < 2 else els.new(i / len(pal)); e.position = i / len(pal); e.color = (*srgb(h), 1)
nt.links.new(oi.outputs['Random'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])

# ---------------- the room (x: left..right, y: front..back, z: up). Back wall at y=6
W2, BACK, H = 4.3, 5.0, 5.5          # the ceiling is raised so a strip of windows fits above the bookcases
PH = 4.4                              # where the pendant lamps hang from (as before)
plane('floor', (0, 0, 0), (14, 16), FLOOR)
plane('ceiling', (0, 0, H), (14, 16), PLASTER, rot=(math.pi, 0, 0))
plane('backwall', (0, BACK, H / 2), (14, H), WALL, rot=(math.pi / 2, 0, 0))
plane('leftwall', (-W2, 0, H / 2), (16, H), PANEL, rot=(math.pi / 2, 0, math.pi / 2))
plane('rightwall', (W2, 0, H / 2), (16, H), WALL, rot=(math.pi / 2, 0, -math.pi / 2))
plane('frontwall', (0, -8, H / 2), (14, H), WALL, rot=(math.pi / 2, 0, math.pi))
box('skirting', (0, BACK - .03, .1), (14, .06, .2), DARKWOOD)
def rugmat(n):
    m = mat('rug_' + n, (1, 1, 1), .95, img=os.path.join(TEX, f'rug_{n}.png')); nt = m.node_tree
    t = [x for x in nt.nodes if x.type == 'TEX_IMAGE'][0]; nt.links.new(t.outputs['Alpha'], nt.nodes['Principled BSDF'].inputs['Alpha'])
    return m
# layered rugs, the way the café in the photo has them, slightly overlapping and turned
RUGS = [('tree', (.45, 1.3), (3.5, 5.5), 0, .008),           # the big red one in the middle of the room, under the round tables
        ('sage', (-W2 + 1.65, 1.0), (2.6, 7.6), 0, .010)]          # a long green one along the banquette, under Sabri's corner
for n, (x, y), (sw, sh), deg, z in RUGS:
    m = RUG if n == 'old' else rugmat(n)
    plane('rug_' + n, (x, y, z), (sw, sh), m, rot=(0, 0, math.radians(deg)))


# ---------------- a strip of high windows: above the bookcases and along the top of the right wall
SKY = mat('sky', (1, 1, 1), .5); st = SKY.node_tree; em = st.nodes.new('ShaderNodeEmission')
em.inputs['Color'].default_value = (1, .9, .74, 1); em.inputs['Strength'].default_value = 1.15; SKY_EM = em
st.links.new(em.outputs[0], st.nodes['Material Output'].inputs['Surface'])
FRAME = DARKWOOD
WZ0, WZ1 = 4.3, 5.3
def window_strip(a, b, inward, n):
    """panes between points a and b (on the wall, x/y), a sky glow behind, wood frames, and daylight shining in and down"""
    a, b = Vector((*a, 0)), Vector((*b, 0)); d = (b - a); L = d.length; d.normalize(); ang = math.atan2(d.y, d.x)
    inw = Vector((*inward, 0)); mid = (a + b) / 2; zc = (WZ0 + WZ1) / 2
    glass = plane('windowsky', mid + Vector((0, 0, zc)) - inw * .005, (L, WZ1 - WZ0), SKY, rot=(math.pi / 2, 0, ang))
    for z in (WZ0, WZ1): box('wframe', mid + Vector((0, 0, z)) + inw * .04, (L, .1, .08), FRAME, rot=(0, 0, ang))
    box('wsill', mid + Vector((0, 0, WZ0 - .06)) + inw * .1, (L, .22, .04), FRAME, rot=(0, 0, ang))
    for i in range(n + 1):
        p = a + d * (L * i / n)
        box('mullion', p + Vector((0, 0, zc)) + inw * .04, (.07, .1, WZ1 - WZ0), FRAME, rot=(0, 0, ang))
        if i < n: box('transom', p + d * (L / n / 2) + Vector((0, 0, WZ0 + (WZ1 - WZ0) * .62)) + inw * .04, (L / n, .06, .04), FRAME, rot=(0, 0, ang))
    bpy.ops.object.light_add(type='AREA', location=mid + Vector((0, 0, zc)) + inw * .15); lt = bpy.context.object; lt.name = 'winlight'
    lt.visible_camera = False; lt.visible_glossy = False; lt.data.shape = 'RECTANGLE'; lt.data.size = L; lt.data.size_y = WZ1 - WZ0; lt.data.energy = 220 * L; lt.data.color = (1, .88, .7)
    aim = (inw * .85 + Vector((0, 0, -.55))).normalized()
    lt.rotation_euler = aim.to_track_quat('-Z', 'Y').to_euler(); lt.rotation_euler.rotate_axis('Z', 0)
    # keep the long side of the light along the wall
    q = aim.to_track_quat('-Z', 'X'); lt.rotation_euler = q.to_euler()
WINDOWS = os.environ.get('WINDOWS', 'back,right').split(',')      # which walls get the strip: back (above the library), right, left
if 'back' in WINDOWS: window_strip((-W2 + .1, BACK - .01), (W2 - .1, BACK - .01), (0, -1), 10)
if 'right' in WINDOWS: window_strip((W2 - .01, BACK - .2), (W2 - .01, -7.6), (-1, 0), 11)
if 'left' in WINDOWS: window_strip((-W2 + .01, -7.6), (-W2 + .01, BACK - .2), (1, 0), 11)

# tall bookcases on the back wall, with face-out books and books standing in rows
def bookcase(x0, w=2.6, h=4.2, shelves=6, faceout=True):
    y = BACK - .22
    box('case_back', (x0, y + .15, h / 2), (w, .04, h), DARKWOOD)
    for sx in (-w / 2, w / 2): box('case_side', (x0 + sx, y, h / 2), (.08, .4, h), DARKWOOD)
    box('case_top', (x0, y, h + .06), (w + .2, .46, .14), DARKWOOD)
    for k in range(shelves + 1):
        z = .25 + k * (h - .3) / shelves
        box('shelf', (x0, y, z), (w, .4, .04), DARKWOOD)
        if k == shelves: break
        zc = z + .02; x = x0 - w / 2 + .1
        while x < x0 + w / 2 - .25:
            if faceout and R.random() < .55:                      # a face-out book leaning back
                ci = R.randrange(16); bw, bh = R.uniform(.26, .34), R.uniform(.34, .44)
                cm = bpy.data.materials.get(f'cover{ci}') or mat(f'cover{ci}', (1, 1, 1), .5, img=os.path.join(TEX, f'cover{ci}.png'))
                p = plane('cover', (x + bw / 2, y - .02, zc + bh / 2), (bw, bh), cm, rot=(math.radians(82), 0, 0))
                x += bw + R.uniform(.12, .22)
            else:                                                   # a row of spines
                n = R.randint(5, 12)
                for _ in range(n):
                    tw, th = R.uniform(.025, .055), R.uniform(.24, .4)
                    if x > x0 + w / 2 - .12: break
                    o = box('book', (x + tw / 2, y + .02, zc + th / 2), (tw, R.uniform(.18, .26), th), BOOK)
                    o.rotation_euler[1] = R.uniform(-.03, .03); x += tw + .002
                x += R.uniform(.08, .2)
    # a small brass picture light on top
    cyl('plight', (x0, y - .18, h + .02), .05, w * .5, BRASS, rot=(0, math.pi / 2, 0))
    bpy.ops.object.light_add(type='AREA', location=(x0, y - .3, h - .05)); L = bpy.context.object
    L.data.shape = 'RECTANGLE'; L.data.size = w * .7; L.data.size_y = .1; L.data.energy = 160; L.data.color = (1, .74, .45)
    L.rotation_euler = (math.radians(-35), 0, 0)

for bxx in (-2.55, 0, 2.55): bookcase(bxx, w=2.5, h=4.1, shelves=7, faceout=True)
# dark wood panelling and a narrow bookcase on the left, framed pictures
for z in (.6, 1.8, 3.0, 4.2):
    box('rail', (-W2 + .03, 0, z), (.05, 16, .05), DARKWOOD)
for i, (yy, zz) in enumerate(((2.7, 2.0), (1.8, 2.3), (.9, 1.9), (0, 2.4), (-.9, 2.0), (-1.8, 2.2))):
    pm = mat(f'pic{i}', (1, 1, 1), .6, img=os.path.join(TEX, f'pic{i % 6}.png'))
    box('frame', (-W2 + .05, yy, zz), (.05, .62, .78), mat('gilt', srgb('#a07838'), .35, .8))
    plane('pic', (-W2 + .085, yy, zz), (.5, .66), pm, rot=(math.pi / 2, 0, -math.pi / 2))
box('blackcab', (-W2 + .45, 3.9, 1.5), (.8, 1.0, 3.0), BLACK)
for k in range(4):
    for j in range(8):
        o = box('book', (-W2 + .62, 3.5 + j * .1, .55 + k * .7), (.22, .05, R.uniform(.24, .32)), BOOK)

# the banquette along the left with small dark tables and chairs
box('banq_seat', (-W2 + .5, 1.2, .25), (.7, 6.5, .5), SOFA)
box('banq_back', (-W2 + .18, 1.2, .75), (.2, 6.5, .9), SOFA)
SPOT = (-W2 + .74, 1.0)   # at the front of the seat, leaning in to his notebook                                                # Sabri sits on the banquette here, facing into the room
SAB = 0.29                                                         # his size: his bottom lands on the banquette seat (0.5 m)
# the small tables stand in one line along the banquette, close together, like the photo
for i, yy in enumerate((-2.2, -1.1, 1.0, 2.15, 3.2)):
    tx = -W2 + 1.45
    box('ttop', (tx, yy, .74), (.7, .7, .04), TABLETOP); box('tedge', (tx, yy, .715), (.72, .72, .02), WOOD)
    for dx in (-.3, .3):
        for dy in (-.3, .3): box('tleg', (tx + dx, yy + dy, .36), (.04, .04, .72), WOOD)
    box('chair_seat', (tx + .75, yy, .46), (.45, .45, .05), WOOD)
    for dy in (-.18, .18): box('chair_post', (tx + .96, yy + dy, .72), (.04, .04, .5), WOOD)
    box('chair_rail', (tx + .96, yy, .92), (.04, .42, .12), WOOD); box('chair_rail', (tx + .96, yy, .72), (.03, .36, .04), WOOD)
    for dx in (-.18, .18):
        for dy in (-.18, .18): box('cleg', (tx + .75 + dx, yy + dy, .23), (.035, .035, .46), WOOD)
    cx_, cy_ = (tx + .2, yy - .18) if yy == 1.0 else (tx - .1, yy + .15)     # on his table the cup moves aside for the notebook
    cyl('cup', (cx_, cy_, .8), .045, .08, WHITE); cyl('saucer', (cx_, cy_, .765), .08, .01, WHITE)
    box('tent', (tx + .22 if yy == 1.0 else tx + .15, yy + .05 if yy == 1.0 else yy - .1, .82), (.08, .04, .14), REDLAQ, rot=(0, 0, .3))

# Sabri in 3D: the model from her Sabri in 3D page (website/sabri3d.html), sitting and writing at his own desk
def add_sabri(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sabri.glb')):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    rig = bpy.data.objects.new('sabri', None); sc.collection.objects.link(rig)
    for o in new:
        if o.parent is None: o.parent = rig
    seat = 1.72                                                    # where he sits in the model's own units
    rig.scale = (SAB, SAB, SAB); rig.rotation_euler = (0, 0, math.pi / 2)   # he faces +x, into the room
    rig.location = (SPOT[0], SPOT[1], .5 - seat * SAB)
    for o in new:                                                  # flat "painted" parts read too bright in a dim room
        for m in (o.data.materials if o.type == 'MESH' else []):
            if m and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == 'BSDF_PRINCIPLED': n.inputs['Roughness'].default_value = .65
    # his desk gets the same look as the café tables: the dark top with a wood edge, wood legs
    bpy.context.view_layer.update()
    def in_body(o):
        while o:
            if o.name == 'hips': return True
            o = o.parent
        return False
    parts = []
    for o in new:
        if o.type != 'MESH' or in_body(o): continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        parts.append((o, max(v.x for v in bb) - min(v.x for v in bb), max(v.y for v in bb) - min(v.y for v in bb),
                      min(v.z for v in bb), max(v.z for v in bb)))
    flat = [p for p in parts if p[4] - p[3] < .08]
    top = max(flat, key=lambda p: p[1] * p[2]) if flat else None    # the desk top: the biggest flat piece
    for (o, sx, sy, z0, z1) in parts:
        if top and o is top[0]: m = TABLETOP
        elif z1 - z0 > .4 and max(sx, sy) < .1: m = WOOD                                 # legs
        elif top and z1 <= top[3] + .01 and (sx > .4 or sy > .3): m = WOOD              # the frame under the top
        else: continue                                                                  # notebook, pencil, mug stay as they are
        o.data.materials.clear(); o.data.materials.append(m)
    if os.environ.get('SABRI_FUR', '0') == '1' or os.environ.get('HOOD'):
        import importlib.util; spec = importlib.util.spec_from_file_location('fur', os.path.join(HERE, 'fur.py')); fur = importlib.util.module_from_spec(spec); spec.loader.exec_module(fur)
        fur.dress(new, os.environ.get('HOOD') or None, os.environ.get('SABRI_FUR', '0') == '1')
    return rig
if os.environ.get('NO_SABRI') != '1': add_sabri(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sit.glb'))
# his notebook on his table, open, facing him
PAPER = mat('paper', srgb('#f3ead8'), .8)
box('notebook', (-W2 + 1.45 - .2, 1.0, .765), (.26, .34, .012), PAPER, rot=(0, 0, -.1))
box('nbcover', (-W2 + 1.45 - .2, 1.0, .758), (.28, .36, .006), mat('nbcover', srgb('#3f6b5a'), .6), rot=(0, 0, -.1))

ROUND = ((1.0, 3.0), (-.05, .25))
# round tables on the rug
for (rx, ry) in ROUND:
    cyl('rtop', (rx, ry, .74), .5, .04, TABLETOP, 48); cyl('rstem', (rx, ry, .37), .05, .72, WOOD); cyl('rfoot', (rx, ry, .03), .28, .05, WOOD)
    for a in (0, 2.2, 4.3):
        cx, cy = rx + math.cos(a) * .8, ry + math.sin(a) * .8
        box('chair_seat', (cx, cy, .46), (.45, .45, .05), WOOD, rot=(0, 0, a))
        for lx in (-.18, .18):
            for ly in (-.18, .18):
                box('cleg', (cx + math.cos(a) * lx - math.sin(a) * ly, cy + math.sin(a) * lx + math.cos(a) * ly, .23), (.035, .035, .46), WOOD)
        bxp, byp = rx + math.cos(a) * 1.0, ry + math.sin(a) * 1.0
        for sgn in (-1, 1): box('chair_post', (bxp - math.sin(a) * .18 * sgn, byp + math.cos(a) * .18 * sgn, .72), (.04, .04, .5), WOOD)
        box('chair_rail', (bxp, byp, .92), (.04, .42, .12), WOOD, rot=(0, 0, a))
    cyl('cup', (rx + .1, ry, .8), .045, .08, WHITE); cyl('saucer', (rx + .1, ry, .765), .08, .01, WHITE)

# the long bar on the right: red lacquer front, wooden top with brass edge, red leather stools
bx = W2 - 1.6          # room behind the bar for the barista
box('bar_front', (bx, 1.0, .55), (.12, 7.0, 1.1), REDLAQ)
box('bar_body', (bx + .4, 1.0, .55), (.7, 7.0, 1.1), DARKWOOD)
box('bar_top', (bx + .3, 1.0, 1.13), (1.0, 7.2, .07), WOOD)
box('bar_rail', (bx - .22, 1.0, 1.13), (.05, 7.2, .07), BRASS)
cyl('footrail', (bx - .3, 1.0, .22), .025, 7.0, BRASS, rot=(math.pi / 2, 0, 0))
for k in range(7):
    sy = -2.0 + k * .95
    cyl('stool_seat', (bx - .6, sy, .78), .22, .1, GREENLEATHER, 40); cyl('stool_stem', (bx - .6, sy, .4), .03, .75, BRASS)
    cyl('stool_ring', (bx - .6, sy, .28), .16, .02, BRASS); cyl('stool_foot', (bx - .6, sy, .02), .2, .03, BRASS)
# on the bar: a brass lamp, a copper urn, a tray of little glasses
cyl('lamp_base', (bx + .35, 3.8, 1.2), .08, .06, BRASS); cyl('lamp_stem', (bx + .35, 3.8, 1.42), .015, .44, BRASS)
bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=.22, radius2=.12, depth=.22, location=(bx + .35, 3.8, 1.68)); o = bpy.context.object; o.data.materials.append(SHADE)
bpy.ops.object.light_add(type='POINT', location=(bx + .35, 3.8, 1.6)); L = bpy.context.object; L.data.energy = 60; L.data.color = (1, .75, .45); L.data.shadow_soft_size = .1
bpy.ops.mesh.primitive_uv_sphere_add(radius=.28, location=(bx + .3, 2.7, 1.5)); o = bpy.context.object; o.data.materials.append(COPPER); bpy.ops.object.shade_smooth()
cyl('urn_base', (bx + .3, 2.7, 1.22), .15, .12, BRASS)
box('tray', (bx + .25, 1.6, 1.18), (.45, .6, .02), mat('silver', srgb('#c8c8c4'), .25, 1.))
for k in range(6): cyl('glass', (bx + .15 + (k % 2) * .18, 1.4 + (k // 2) * .18, 1.24), .03, .1, mat('glassy', srgb('#d8a050'), .1))
for k in range(6):
    box('wainscot', (W2 - .03, -2.6 + k * 1.3, 1.7), (.04, 1.1, .8), PANEL)
box('rightrail', (W2 - .03, 1.0, 2.2), (.05, 16, .06), DARKWOOD)
for i, yy in enumerate((3.0, -1.4)):          # the middle spot is the menu board now
    box('frame', (W2 - .05, yy, 3.0), (.05, .8, 1.0), mat('gilt2', srgb('#a07838'), .35, .8))
    plane('pic', (W2 - .085, yy, 3.0), (.66, .86), mat(f'picR{i}', (1, 1, 1), .6, img=os.path.join(TEX, f'pic{(i + 3) % 6}.png')), rot=(math.pi / 2, 0, math.pi / 2))
# wall sconces and warm light
for (x, y, z) in ((-W2 + .1, 2.8, 3.1), (-W2 + .1, -.2, 3.1), (W2 - .1, 4.0, 3.2), (W2 - .1, 0.0, 3.2)):
    cyl('sconce', (x, y, z), .07, .18, BRASS, rot=(0, math.pi / 2, 0))
    bpy.ops.object.light_add(type='POINT', location=(x + (.3 if x < 0 else -.3), y, z)); L = bpy.context.object; L.data.energy = 90; L.data.color = (1, .68, .38)
bpy.ops.object.light_add(type='AREA', location=(0, 1.5, PH - .1)); L = bpy.context.object; L.data.size = 6; L.data.energy = 150; L.data.color = (1, .74, .5)
# brass pendant domes over the round tables, and little green-shaded lamps on the small tables
for (px_, py_) in (*ROUND, (-W2 + 1.45, 2.2)):
    cyl('cord', (px_, py_, (H + PH - 1.4) / 2), .008, H - (PH - 1.4), BLACK)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.26, location=(px_, py_, PH - 1.4)); o = bpy.context.object; o.scale[2] = .6
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(BRASS); bpy.ops.object.shade_smooth()
    bpy.ops.object.light_add(type='POINT', location=(px_, py_, PH - 1.62)); L = bpy.context.object; L.data.energy = 140; L.data.color = (1, .66, .36); L.data.shadow_soft_size = .15
# ---------------- the café counter: a back counter behind the barista with a coffee machine, shelves of jars and cups,
# and on the bar: cakes under a glass dome, croissants, a cookie jar and an old cash register
STEEL = mat('steel', srgb('#c9c6c0'), .22, 1.)
CREAM = mat('cream', srgb('#efe6d2'), .45)
GLASS = bpy.data.materials.new('glass'); GLASS.use_nodes = True; _gb = GLASS.node_tree.nodes['Principled BSDF']
_gb.inputs['Transmission Weight'].default_value = 1.; _gb.inputs['Roughness'].default_value = .03; _gb.inputs['IOR'].default_value = 1.45
PASTRY = mat('pastry', srgb('#c9843a'), .55); PASTRY2 = mat('pastry2', srgb('#e0a860'), .6)
BEANS = mat('beans', srgb('#3a2014'), .5)
cx0 = W2 - .23
box('backcounter', (cx0, 1.0, .45), (.46, 5.6, .9), DARKWOOD)
box('backtop', (cx0 - .01, 1.0, .92), (.5, 5.7, .04), WOOD)
for k in range(7): box('door_line', (W2 - .465, -1.4 + k * .8, .45), (.01, .01, .8), BLACK)
# espresso machine with two group heads, steam wand and cups warming on top
box('esp_body', (cx0, .5, 1.13), (.36, .6, .38), STEEL); box('esp_top', (cx0, .5, 1.33), (.38, .62, .03), STEEL)
box('esp_front', (cx0 - .185, .5, 1.12), (.01, .5, .24), REDLAQ)
for gy in (.35, .65):
    cyl('group', (cx0 - .2, gy, 1.02), .035, .05, STEEL); cyl('portafilter', (cx0 - .24, gy, .99), .03, .03, BLACK)
    box('handle', (cx0 - .32, gy, .99), (.14, .02, .02), BLACK)
    cyl('shotcup', (cx0 - .22, gy, .97), .028, .06, CREAM)
cyl('wand', (cx0 - .2, .86, 1.0), .006, .2, STEEL)
for k in range(6): cyl('topcup', (cx0 - .05 + (k % 2) * .1, .3 + (k // 2) * .14, 1.385), .035, .07, CREAM)
# grinder and a kettle
cyl('grinder', (cx0, 1.2, 1.1), .07, .32, BLACK); bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=.05, radius2=.09, depth=.16, location=(cx0, 1.2, 1.34)); o = bpy.context.object; o.data.materials.append(GLASS)
cyl('grinder_beans', (cx0, 1.2, 1.3), .055, .08, BEANS)
cyl('kettle', (cx0, 1.6, 1.03), .07, .18, COPPER); cyl('kettle_lid', (cx0, 1.6, 1.13), .04, .02, BLACK)
# stacks of cups and saucers
for k, (yy) in enumerate((2.0, 2.2, 2.4)):
    for j in range(4): cyl('stackcup', (cx0, yy, .97 + j * .055), .04, .05, CREAM)
# shelves on the wall with jars of beans, tea tins, plates and bottles
for zz in (1.55, 1.95):
    box('shelf', (W2 - .12, 1.0, zz), (.24, 5.2, .03), WOOD)
    for k in range(13):
        yy = -1.4 + k * .4 + R.uniform(-.05, .05)
        kind = k % 4
        if kind == 0: cyl('jar', (W2 - .12, yy, zz + .1), .05, .17, GLASS); cyl('jarbeans', (W2 - .12, yy, zz + .07), .045, .11, BEANS); cyl('jarlid', (W2 - .12, yy, zz + .19), .052, .02, BRASS)
        elif kind == 1: cyl('tin', (W2 - .12, yy, zz + .08), .045, .14, mat(f'tin{k}', srgb(['#b8562e', '#2c5a3c', '#2f4a6b', '#d8a840'][k % 4]), .4))
        elif kind == 2: cyl('plate', (W2 - .2, yy, zz + .12), .09, .01, CREAM, rot=(0, math.pi / 2 - .15, 0))
        else: cyl('bottle', (W2 - .12, yy, zz + .13), .03, .22, mat('bottleglass', srgb('#5a3a1a'), .1))
# a chalk menu board above the shelves
box('menuframe', (W2 - .04, 1.0, 2.55), (.04, 1.6, .7), WOOD); box('menu', (W2 - .065, 1.0, 2.55), (.01, 1.5, .6), mat('chalk', srgb('#24302a'), .9))
for k in range(6): box('menuline', (W2 - .075, .55 + (k % 2) * .9 - (.2 if k % 2 else 0), 2.75 - (k // 2) * .17), (.005, .5 - (k % 3) * .1, .02), mat('chalkline', srgb('#d8d4c8'), .9))
# on the bar: cake stand with a glass dome, croissants, a cookie jar, the register
ty = bx + .32; tz = 1.165
cyl('cakestand', (ty, .3, tz + .06), .16, .012, CREAM); cyl('cakestem', (ty, .3, tz + .03), .03, .06, CREAM)
cyl('cake', (ty, .3, tz + .13), .12, .12, mat('cake', srgb('#f2e2c8'), .6)); cyl('cakelayer', (ty, .3, tz + .13), .122, .02, mat('jam', srgb('#9a2a2a'), .4))
for k in range(6): bpy.ops.mesh.primitive_uv_sphere_add(radius=.015, location=(ty + .09 * math.cos(k), .3 + .09 * math.sin(k), tz + .2)); bpy.context.object.data.materials.append(mat('berry', srgb('#a01e2a'), .3))
bpy.ops.mesh.primitive_uv_sphere_add(radius=.17, location=(ty, .3, tz + .07), segments=32, ring_count=16); dome = bpy.context.object; dome.scale = (1, 1, 1.3)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); dome.data.materials.append(GLASS); bpy.ops.object.shade_smooth()
box('board', (ty, -.45, tz + .015), (.3, .55, .03), WOOD)
def croissant(c, a):
    for k in range(5):
        t = (k - 2) / 2; p = Vector((c[0], c[1], 0)) + Vector((math.cos(a) * t * .085 - math.sin(a) * abs(t) * .045, math.sin(a) * t * .085 + math.cos(a) * abs(t) * .045, 0))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.048 - .014 * abs(t), location=(p.x, p.y, tz + .06)); o = bpy.context.object; o.scale = (1, 1, .7)
        o.data.materials.append(PASTRY if k % 2 else PASTRY2); bpy.ops.object.shade_smooth()
for k in range(4): croissant((ty - .06 + (k % 2) * .12, -.6 + (k // 2) * .2), .3 * k)
cyl('cookiejar', (ty, -1.15, tz + .12), .09, .22, GLASS); cyl('cookielid', (ty, -1.15, tz + .245), .093, .03, BRASS)
for k in range(7): cyl('cookie', (ty + R.uniform(-.03, .03), -1.15 + R.uniform(-.03, .03), tz + .03 + k * .022), .055, .014, PASTRY2, rot=(R.uniform(-.2, .2), R.uniform(-.2, .2), 0))
# an old brass and cream cash register
box('reg_body', (ty + .05, -2.0, tz + .1), (.32, .38, .2), CREAM); box('reg_drawer', (ty - .11, -2.0, tz + .05), (.02, .34, .07), BRASS)
box('reg_keys', (ty - .02, -2.0, tz + .23), (.2, .36, .08), BRASS, rot=(0, .5, 0))
for k in range(12): cyl('key', (ty - .07 + (k % 3) * .045, -2.12 + (k // 3) * .08, tz + .28 - (k % 3) * .02), .012, .015, CREAM)
box('reg_screen', (ty + .12, -2.0, tz + .33), (.06, .22, .1), BRASS); box('reg_glass', (ty + .088, -2.0, tz + .335), (.005, .18, .06), mat('regsign', srgb('#1e1612'), .3))
GREEN = mat('greenglass', srgb('#1f5a30'), .25, emit=srgb('#2f7a40'), estr=.6)
GREEN_ON = mat('greenglass_on', srgb('#1f5a30'), .25, emit=srgb('#6aa040'), estr=2.2)     # lit: the green glass glows warm
GREEN_OFF = mat('greenglass_off', srgb('#1f5a30'), .22)                                    # switched off
BULB = mat('bulb', (1, 1, 1), .3, emit=(1, .72, .4), estr=25)
LIT_LAMPS = (-2.2, 1.0, 3.2)                                                               # Sabri's lamp and two others
for yy in (-2.2, -1.1, 1.0, 2.15, 3.2):
    tx = -W2 + 1.45
    lx, ly = (tx + .22, yy + .24) if yy == 1.0 else (tx - .2, yy - .2)
    cyl('glamp_base', (lx, ly, .78), .06, .03, BRASS); cyl('glamp_stem', (lx, ly, .9), .01, .22, BRASS)
    lit = yy in LIT_LAMPS
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=.11, radius2=.04, depth=.09, location=(lx, ly, 1.03)); o = bpy.context.object; o.data.materials.append(GREEN_ON if lit else GREEN_OFF); bpy.ops.object.shade_smooth()
    if lit:                                       # a warm bulb glowing under the shade
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.025, location=(lx, ly, .985)); o = bpy.context.object; o.data.materials.append(BULB)
        bpy.ops.object.light_add(type='POINT', location=(lx, ly, .95)); L = bpy.context.object; L.data.energy = 70; L.data.color = (1, .66, .34); L.data.shadow_soft_size = .03
# plants
POT = mat('pot', srgb('#7a4e34'), .7)
LEAFM = mat('monstera', (1, 1, 1), .5, img=os.path.join(TEX, 'monstera.png')); lt = LEAFM.node_tree
lt.links.new([x for x in lt.nodes if x.type == 'TEX_IMAGE'][0].outputs['Alpha'], lt.nodes['Principled BSDF'].inputs['Alpha'])
STEM = mat('stem', srgb('#4a6a3a'), .6)
for (px_, py_, s_) in ((-W2 + .55, -2.9, 1.1), (W2 - .35, 4.45, 1.1)):
    cyl('pot', (px_, py_, .28 * s_), .26 * s_, .56 * s_, POT); cyl('soil', (px_, py_, .55 * s_), .24 * s_, .02, mat('soil', srgb('#2a1c12'), .9))
    for k in range(9):
        a = k * 2.4 + R.uniform(-.3, .3); tilt = R.uniform(.35, .9); L = R.uniform(.7, 1.25) * s_
        tip = (px_ + math.cos(a) * math.sin(tilt) * L, py_ + math.sin(a) * math.sin(tilt) * L, .55 * s_ + math.cos(tilt) * L)
        mid = ((px_ + tip[0]) / 2, (py_ + tip[1]) / 2, (.55 * s_ + tip[2]) / 2)
        st = cyl('stem', mid, .012 * s_, L, STEM, 8); st.rotation_euler = (0, tilt, a)
        lw = R.uniform(.42, .6) * s_
        lf = plane('leaf', tip, (lw, lw * 1.1), LEAFM); lf.rotation_euler = (R.uniform(.6, 1.2), 0, a - math.pi / 2)
        lf.modifiers.new('bend', 'SIMPLE_DEFORM').deform_method = 'BEND'; lf.modifiers['bend'].angle = R.uniform(.3, .7)
if os.environ.get('PEOPLE', '1') == '1':
    import importlib.util as _ilu; _sp = _ilu.spec_from_file_location('people', os.path.join(HERE, 'people.py')); people = _ilu.module_from_spec(_sp); _sp.loader.exec_module(people)
    people.place_all(W2, ROUND, -W2 + 1.45, bx)
else:
    people = None
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (.05, .03, .018, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1

# ---------------- cameras
CAMS = {
    'overview': dict(loc=(2.6, -5.4, 3.9), look=(-.6, 2.4, .5), lens=22),     # from the balcony, looking down into the café
    'focus':    dict(loc=(0.10, -2.3, 1.3), look=(-3.10, 1.6, .95), lens=32),   # eye level towards Sabri's spot by the banquette
    'bar':      dict(loc=(-1.4, -3.4, 1.5), look=(4.8, 2.6, 1.1), lens=28),    # along the bar with the red stools
    'shelves':  dict(loc=(0.2, -1.8, 1.55), look=(0.0, 6.0, 1.9), lens=32),    # straight at the bookcases over the rug
    'photo':    dict(loc=(-0.40, -1.3, 3.1), look=(-3.10, 1.45, .6), lens=30),     # like the photo: from above, onto Sabri's corner
    'sabdbg':   dict(loc=(-2.30, .3, 1.3), look=(-3.65, 1.0, 1.0), lens=40),
    'corner':   dict(loc=(-4.05, -1.5, 4.15), look=(-3.25, 1.15, .55), lens=24),   # up in the corner by the ceiling
    'corner2':  dict(loc=(-1.00, -.9, 4.2), look=(-3.55, 1.0, .65), lens=28),     # high over the room, steep down
    'far':      dict(loc=(.2, -5.6, 4.95), look=(-.55, 2.1, .5), lens=21),     # like her photo: high at the front, the whole café below
    'guest':    dict(loc=(-1.9, -2.3, 1.45), look=(-3.55, -1.1, 1.05), lens=45),
    'thumb':    dict(loc=(-1.75, -.35, 1.55), look=(-3.45, 1.15, .95), lens=34),   # thumbnail: Sabri big, café soft behind
    'solo':     dict(loc=(-.9, -3.4, 2.1), look=(-3.0, -1.4, .8), lens=30),
    'hairdbg':  dict(loc=(-1.25, 1.45, 1.45), look=(-2.15, 2.15, 1.05), lens=40),
    'legs':     dict(loc=(-1.0, -.05, 1.0), look=(-.05, .25, .55), lens=40),
    'counter':  dict(loc=(-.2, -1.4, 2.0), look=(3.6, .3, 1.05), lens=28),
    'guests3':  dict(loc=(2.1, 1.0, 1.55), look=(.8, 3.0, .95), lens=40),
    'guests2':  dict(loc=(1.2, -1.5, 1.6), look=(-.15, .45, .95), lens=38),
    'face':     dict(loc=(-2.65, .2, 1.55), look=(-3.62, 1.0, 1.22), lens=42),
    'portrait': dict(loc=(-1.70, -.55, 1.7), look=(-3.65, 1.0, .85), lens=36),
    'sitcom':   dict(loc=(-1.0, .45, 1.45), look=(-4.95, 1.1, .95), lens=30),   # 90s sitcom: straight on at the banquette, like the couch shot
    'close':    dict(loc=(-0.30, 3.9, 1.35), look=(-3.00, .4, .9), lens=30),     # from the back, towards Sabri's spot, the other side
}

def camera(name):
    c = CAMS[name]; bpy.ops.object.camera_add(location=c['loc']); cam = bpy.context.object
    d = Vector(c['look']) - Vector(c['loc']); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = c['lens']
    sc.camera = cam

def project(name, pts):
    """screen positions (pixels, 1920x1080) of 3D points for a camera"""
    from bpy_extras.object_utils import world_to_camera_view
    camera(name); bpy.context.view_layer.update()
    out = []
    for p in pts:
        v = world_to_camera_view(sc, sc.camera, Vector(p)); out.append((round(v.x * 1920), round((1 - v.y) * 1080)))
    return out

def spot(loc, target, energy, color, size=.4, angle=60):
    bpy.ops.object.light_add(type='SPOT', location=loc); L = bpy.context.object
    L.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    L.data.energy = energy; L.data.color = color; L.data.shadow_soft_size = size; L.data.spot_size = math.radians(angle); L.data.spot_blend = .8
    return L

def area(loc, target, energy, color, size):
    bpy.ops.object.light_add(type='AREA', location=loc); L = bpy.context.object
    L.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    L.data.energy = energy; L.data.color = color; L.data.size = size; return L


TIMES = {   # sky colour, sky brightness, daylight colour, daylight strength, lamps strength, room ambience
    'morning':   ((.55, .75, 1.0), 1.3, (.85, .93, 1.0), 2.4, .35, (.05, .06, .075)),
    'afternoon': ((1.0, .86, .66), 1.15, (1.0, .88, .70), 1.0, 1.0, (.05, .03, .018)),
    'golden':    ((1.0, .55, .22), 1.3, (1.0, .55, .24), 2.2, .7, (.06, .03, .012)),
    'night':     ((.02, .04, .13), .35, (.25, .35, .8), .03, 1.35, (.008, .009, .018)),
    'rainy':     ((.50, .57, .65), .75, (.68, .76, .88), .7, 1.15, (.03, .033, .04)),
}
def apply_time(name):
    """time of day: the window sky, the daylight coming in, and how bright the lamps are"""
    sky, skys, day, days, lamps, amb = TIMES[name]
    SKY_EM.inputs['Color'].default_value = (*sky, 1); SKY_EM.inputs['Strength'].default_value = skys
    if name == 'rainy':        # streaks of rain running down the glass
        nt = SKY.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (60, 60, 2)
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.5; nz.inputs['Detail'].default_value = 4
        cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .45; cr.color_ramp.elements[0].color = (*sky, 1)
        cr.color_ramp.elements[1].position = .62; cr.color_ramp.elements[1].color = (sky[0] * .6, sky[1] * .65, sky[2] * .7, 1)
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
        nt.links.new(nz.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], SKY_EM.inputs['Color'])
    for o in bpy.data.objects:
        if o.type != 'LIGHT': continue
        if o.name.startswith('winlight'): o.data.color = day; o.data.energy *= days
        else: o.data.energy *= lamps
    w = bpy.context.scene.world
    if w and w.use_nodes and 'Background' in w.node_tree.nodes: w.node_tree.nodes['Background'].inputs['Color'].default_value = (*amb, 1)

def apply_look(look):
    """cozy: the lamps only. sitcom: a bright, even TV-studio light from the front, like a 90s show.
    disney: a warm golden key, a cool fill, a glowing rim on Sabri and a soft background (depth of field)."""
    sab = Vector((SPOT[0], SPOT[1], 1.0)); cam = sc.camera
    if look == 'sitcom':
        for L in [o for o in bpy.data.objects if o.type == 'LIGHT']: L.data.energy *= .6          # the lamps glow, but don't light the set
        area(cam.location + Vector((.8, -.6, 2.2)), sab, 380, (1, .86, .7), 3.0)                # the big soft key from the lighting grid
        area(cam.location + Vector((.6, 2.2, 1.6)), sab, 160, (1, .9, .8), 3.0)               # the fill from the other side
        area(Vector((-2.4, 1.0, H - .2)), sab, 140, (1, .85, .68), 4.0)                         # a top light over the whole set
        w = sc.world.node_tree.nodes['Background']; w.inputs['Color'].default_value = (.08, .06, .045, 1)
    elif look == 'disney':
        for L in [o for o in bpy.data.objects if o.type == 'LIGHT']: L.data.energy *= .75
        spot(Vector((-1.2, 4.2, 3.6)), sab, 6000, (1, .7, .38), .25, 30)                     # golden key, like late sun through a window
        area(cam.location + Vector((-.5, .5, .5)), sab, 120, (.55, .66, 1), 2.5)               # a cool blue fill from the camera side
        spot(Vector((-5.35, 1.9, 2.3)), sab + Vector((0, 0, .3)), 2200, (1, .8, .5), .1, 40)  # the rim light behind him, a glowing edge
        cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (sab - cam.location).length; cam.data.dof.aperture_fstop = 1.4


if __name__ == '__main__' and sys.argv[1] == 'project':
    import json; print('PROJ', json.dumps({c: project(c, [(SPOT[0], SPOT[1], 0), (SPOT[0], SPOT[1], 1.75), (SPOT[0], SPOT[1] - .6, 0), (SPOT[0], SPOT[1] + .6, 0)]) for c in CAMS}))
elif __name__ == '__main__':
    name, out = sys.argv[1], sys.argv[2]; samples = int(sys.argv[3]) if len(sys.argv) > 3 else 64; pct = int(sys.argv[4]) if len(sys.argv) > 4 else 100
    camera(name); apply_look(os.environ.get('LOOK', 'cozy')); apply_time(os.environ.get('TIME', 'afternoon'))
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, pct
    sc.view_settings.view_transform = 'AgX'
    for lk in (['AgX - Base Contrast', 'AgX - Medium Contrast'] if os.environ.get('LOOK') == 'sitcom' else ['AgX - Punchy', 'AgX - Medium High Contrast']):
        try: sc.view_settings.look = lk; break
        except TypeError: pass
    sc.render.filepath = out; bpy.ops.render.render(write_still=True)

