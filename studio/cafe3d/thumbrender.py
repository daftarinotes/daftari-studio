import os, sys
os.environ.setdefault('SABRI_FUR', '1'); os.environ.setdefault('WINDOWS', 'back,right,left')
HERE = '/tmp/cafe'; cam, out, samples, pct, dof = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5])
src = open(os.path.join(HERE, 'scene.py')).read().split("if __name__ == '__main__' and sys.argv[1] == 'project':")[0]
sys.argv = ['scene.py', 'none', 'x']; __file__ = os.path.join(HERE, 'scene.py'); exec(compile(src, 'scene.py', 'exec'))
camera(cam); apply_time('afternoon')
if dof:
    c = sc.camera; c.data.dof.use_dof = True; c.data.dof.focus_distance = (Vector((SPOT[0] + .15, SPOT[1], 1.0)) - c.location).length; c.data.dof.aperture_fstop = dof
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, pct
sc.view_settings.view_transform = 'AgX'
for lk in ('AgX - Punchy', 'AgX - Medium High Contrast'):
    try: sc.view_settings.look = lk; break
    except TypeError: pass
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
