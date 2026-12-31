"""Quick look at one guest on a chair, from the side and from the front three-quarter."""
import bpy, math, sys, os, importlib.util
from mathutils import Vector
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sp = importlib.util.spec_from_file_location('people', '/tmp/cafe/people.py'); people = importlib.util.module_from_spec(sp); sp.loader.exec_module(people)
sc = bpy.context.scene
def box(c, s, col):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.scale = s
    m = bpy.data.materials.new('m'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*col, 1); o.data.materials.append(m)
# chair at the person's back (like the café chairs), facing +x
cx = -.02
box((cx, 0, .46), (.45, .45, .05), (.35, .2, .1)); box((cx - .21, 0, .72), (.04, .42, .5), (.35, .2, .1))
for dx in (-.18, .18):
    for dy in (-.18, .18): box((cx + dx, dy, .23), (.035, .035, .46), (.35, .2, .1))
box((.75, 0, .74), (.7, .7, .04), (.08, .07, .06))
box((0, 0, -.01), (6, 6, .02), (.5, .45, .4))
kind = sys.argv[-1] if len(sys.argv) > 1 else 'trousers'
kw = dict(top='#efe6d6', legs='#6b5a48', hair='#6b4226', strands='wavy', fem=True) if kind == 'wavy' else dict(top='#7a4a6a', legs='#3d4a3a', hair='#1e1612', strands='curly', fem=True, skin='#8d5a3c') if kind == 'curly' else dict(top='#6e7b4a', legs='#3a3a4a') if kind == 'trousers' else dict(top='#b8562e', legs='#2f5fa8', plaid='#f2e6c8', fem=True, skirt=(kind == 'skirt'))
people.seated((0, 0, 0), 0, seat=.46, **kw)
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (.6, .6, .65, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1; sc.world = w
bpy.ops.object.light_add(type='SUN', rotation=(.7, .3, .5)); bpy.context.object.data.energy = 3
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 50
sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 800, 600
VIEWS = (('side', (-.9, -1.1, 1.35), (.0, 0, 1.05)), ('front', (1.1, -.7, 1.3), (.05, 0, 1.1))) if kind in ('wavy', 'curly') else (('side', (.3, -2.2, .8), (.15, 0, .6)), ('front', (1.6, -1.2, 1.0), (.15, 0, .6)))
for name, loc, look in VIEWS:
    cam.location = loc; cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.data.objects['Cube.004'].hide_render = (name == 'front') if 'Cube.004' in bpy.data.objects else False
    sc.render.filepath = f'/tmp/cafe/pt_{kind}_{name}.png'; bpy.ops.render.render(write_still=True)
