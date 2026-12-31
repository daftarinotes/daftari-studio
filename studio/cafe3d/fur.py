"""Sabri with real fur on his body and a real material on his hood (chestnut or wood). Used by scene.py and clip.py."""
import bpy

def node(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n

def ramp(nt, stops):
    r = nt.nodes.new('ShaderNodeValToRGB'); el = r.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1); el[1].position, el[1].color = stops[-1][0], (*stops[-1][1], 1)
    for p, c in stops[1:-1]: e = el.new(p); e.color = (*c, 1)
    return r

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)

def fur(body, length=.0045, count=60000, children=6, group=None):
    """soft peach fuzz that takes its colour from the part it grows on (so his markings stay)"""
    src = body.data.materials[0]; imgs = [n for n in src.node_tree.nodes if n.type == 'TEX_IMAGE']
    m = bpy.data.materials.new('fuzz_' + body.name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    if imgs:
        uv = node(nt, 'ShaderNodeUVMap', from_instancer=True); tx = node(nt, 'ShaderNodeTexImage', image=imgs[0].image)
        nt.links.new(uv.outputs['UV'], tx.inputs['Vector'])
    else:
        tx = node(nt, 'ShaderNodeRGB'); tx.outputs[0].default_value = src.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
    hi = node(nt, 'ShaderNodeHairInfo'); mix = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
    rr = ramp(nt, [(0, (.97, .96, .95)), (1, (1.12, 1.1, 1.08))])                 # roots a little darker, tips catch the light
    nt.links.new(hi.outputs['Intercept'], rr.inputs['Fac']); mix.inputs['Factor'].default_value = 1
    nt.links.new(tx.outputs['Color'], mix.inputs['A']); nt.links.new(rr.outputs['Color'], mix.inputs['B'])
    nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .55
    if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value = .4
    body.data.materials.append(m)
    ps = body.modifiers.new('fur', 'PARTICLE_SYSTEM').particle_system; s = ps.settings
    s.type = 'HAIR'; s.count = count; s.hair_length = length; s.use_advanced_hair = True
    s.normal_factor = length; s.factor_random = length * .3; s.use_rotations = True
    s.material = len(body.data.materials); s.root_radius = 1; s.tip_radius = 0; s.radius_scale = .0016
    s.child_type = 'INTERPOLATED'; s.rendered_child_count = children; s.child_length = .9; s.child_length_threshold = .4
    s.roughness_1 = .002; s.roughness_endpoint = .002; s.clump_factor = 0
    s.effector_weights.gravity = 0; s.display_step = 3; s.render_step = 3
    if group: ps.vertex_group_density = group
    return ps

def hood_material(hood, kind='chestnut'):
    """a real chestnut shell (glossy, streaked, pale rough base) or a carved wooden hood; the face opening stays"""
    old = hood.data.materials[0]; tex = [n for n in old.node_tree.nodes if n.type == 'TEX_IMAGE'][0]
    m = bpy.data.materials.new('hood_' + kind); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = node(nt, 'ShaderNodeTexImage', image=tex.image); uvn = node(nt, 'ShaderNodeUVMap'); nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
    nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])                            # keeps the opening for his face
    tc = node(nt, 'ShaderNodeTexCoord'); g = tc.outputs['Generated']
    sep = node(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(g, sep.inputs['Vector'])
    if kind == 'chestnut':
        mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (14, 14, .6); nt.links.new(g, mp.inputs['Vector'])
        nz = node(nt, 'ShaderNodeTexNoise', **{'Scale': 3.0, 'Detail': 10.0, 'Roughness': .6}); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
        streak = ramp(nt, [(.3, srgb('#4a1d0e')), (.5, srgb('#7a3518')), (.62, srgb('#94461f')), (.75, srgb('#5a2412'))])
        nt.links.new(nz.outputs['Fac'], streak.inputs['Fac'])
        base = ramp(nt, [(0, srgb('#c49a6a')), (.16, srgb('#b08050')), (.24, (1, 1, 1))])   # the pale, matt patch at the bottom of the shell
        nt.links.new(sep.outputs['Z'], base.inputs['Fac'])
        mix = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MIX'); fac = ramp(nt, [(.14, (1, 1, 1)), (.24, (0, 0, 0))])
        nt.links.new(sep.outputs['Z'], fac.inputs['Fac']); nt.links.new(fac.outputs['Color'], mix.inputs['Factor'])
        nt.links.new(streak.outputs['Color'], mix.inputs['A']); nt.links.new(base.outputs['Color'], mix.inputs['B'])
        nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
        rough = node(nt, 'ShaderNodeMapRange'); rough.inputs['To Min'].default_value = .22; rough.inputs['To Max'].default_value = .7
        nt.links.new(fac.outputs['Color'], rough.inputs['Value']); nt.links.new(rough.outputs['Result'], b.inputs['Roughness'])
        if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = .5; b.inputs['Coat Roughness'].default_value = .15
        bp = node(nt, 'ShaderNodeBump', Strength=.12); nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    else:
        mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.2, 1.2, 9); nt.links.new(g, mp.inputs['Vector'])
        wv = node(nt, 'ShaderNodeTexWave', **{'Scale': 2.2, 'Distortion': 5.0, 'Detail': 4.0, 'Detail Scale': 1.5}); wv.wave_type = 'RINGS'
        nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
        wood = ramp(nt, [(0, srgb('#7a4a24')), (.45, srgb('#a8703a')), (.7, srgb('#c08a50')), (1, srgb('#8a5428'))])
        nt.links.new(wv.outputs['Fac'], wood.inputs['Fac']); nt.links.new(wood.outputs['Color'], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = .4
        if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = .35; b.inputs['Coat Roughness'].default_value = .25
        bp = node(nt, 'ShaderNodeBump', Strength=.08); nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    hood.data.materials[0] = m

def white_group(face, thr=.86):
    """a vertex group on the face that is 1 on the white parts of the painted face and 0 on the mask, eyes and lines"""
    img = [n for n in face.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE'][0].image
    w, h = img.size; px = img.pixels[:]; uvl = face.data.uv_layers.active.data
    best = {}
    for poly in face.data.polygons:
        for li in poly.loop_indices:
            u, v = uvl[li].uv; x = min(w - 1, max(0, int(u * w))); y = min(h - 1, max(0, int(v * h))); i = (y * w + x) * 4
            r, g, bb = px[i], px[i + 1], px[i + 2]
            white = 1.0 if (min(r, g, bb) > thr and max(r, g, bb) - min(r, g, bb) < .12) else 0.0
            vi = face.data.loops[li].vertex_index; best[vi] = min(best.get(vi, 1.0), white)
    vg = face.vertex_groups.new(name='white')
    for vi, wt in best.items(): vg.add([vi], wt, 'REPLACE')
    return vg.name

def dress(objs, hood_kind='chestnut', fur_on=True):
    """objs: Sabri's imported objects. Body = Mesh_0, hood = Mesh_28, face = Mesh_29, ears = Mesh_30 / Mesh_32 (names from the glTF)."""
    by = {o.name.split('.')[0]: o for o in objs if o.type == 'MESH'}
    if fur_on:
        fur(by['Mesh_0'])
        fur(by['Mesh_29'], length=.0028, count=14000, children=5, group=white_group(by['Mesh_29']))   # the white of his face, not the mask
        for e in ('Mesh_30', 'Mesh_32'): fur(by[e], length=.0025, count=1500, children=5)            # the white outer ears
    if hood_kind: hood_material(by['Mesh_28'], hood_kind)
