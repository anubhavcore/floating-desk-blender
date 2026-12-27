"""Assemble, light and render.  blender -b --factory-startup --python scripts/shoot.py -- [options]
CLAY=1 swaps every material for matte grey."""
import sys, os, argparse, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import scene_props, scene_meadow, exr2npy
ap = argparse.ArgumentParser(); A = ap.add_argument
A('--out', default=os.path.join(ROOT, 'renders', 'test.exr')); A('--res', type=int, default=1920); A('--samples', type=int, default=64)
A('--density', type=float, default=1.0); A('--border', type=float, nargs=4); A('--save', default=''); A('--detail', type=float, nargs=4, help='also render this 2560-wide crop (x0 y0 x1 y1, 736-space)'); A('--no-render', action='store_true')
A('--anim', action='store_true'); A('--frames', default='', help='1,25,49 or a-b or a-b:step'); A('--part', type=int, nargs=2, default=(0, 1), help='i n: take every n-th frame starting at i'); A('--outdir', default=''); A('--check', action='store_true'); A('--style', default='')
a = ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
a.out = os.path.abspath(a.out); a.outdir = a.outdir and os.path.abspath(a.outdir); a.save = a.save and os.path.abspath(a.save)      # Blender resolves relative paths against the drive root
CLAY = os.environ.get('CLAY') == '1'; scene_meadow.ANIM = a.anim
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; t0 = time.time()
scene_props.build(); t1 = time.time(); scene_meadow.build(a.density); print('built props %.1fs meadow %.1fs' % (t1-t0, time.time()-t1))

# camera
cd = bpy.data.cameras.new('Camera'); cam = bpy.data.objects.new('Camera', cd); S.collection.objects.link(cam); S.camera = cam
cam.location = CAM; cam.rotation_euler = (math.radians(90)-PITCH, 0, 0); cd.lens = MATCH['camera']['lens']; cd.sensor_width = 36; cd.clip_start = .05
cd.dof.use_dof = True; cd.dof.focus_distance = 3.70; cd.dof.aperture_fstop = 4.0; cd.dof.aperture_blades = 9

# one motivated light: warm sun square from the right; angle recovered from the desk shadows
SUN_AZ, SUN_EL = math.radians(91), math.radians(34)       # azimuth from camera forward towards +X
to_sun = Vector((math.sin(SUN_AZ)*math.cos(SUN_EL), math.cos(SUN_AZ)*math.cos(SUN_EL), math.sin(SUN_EL)))
sd = bpy.data.lights.new('Sun', 'SUN'); sd.energy = 7.2; sd.color = (1.0, .80, .58); sd.angle = math.radians(1.6)
sun = bpy.data.objects.new('Sun', sd); S.collection.objects.link(sun); sun.rotation_euler = to_sun.to_track_quat('Z', 'Y').to_euler()

# sky-coloured bounce for the fronts of the props only (light linking), so it never flattens the grass
fd = bpy.data.lights.new('Prop fill', 'AREA'); fd.shape = 'DISK'; fd.size = 3.2; fd.energy = 62; fd.color = (.80, .90, 1.0)
fill = bpy.data.objects.new('Prop fill', fd); S.collection.objects.link(fill); fill.location = (-.9, .3, 2.3); fill.rotation_euler = (Vector((0, 3.5, .5))-fill.location).to_track_quat('-Z', 'Y').to_euler()
fill.light_linking.receiver_collection = coll('Props')

# world: soft blue dome for fill, painted plate for the camera
w = bpy.data.worlds.new('Sky'); S.world = w; w.node_tree.nodes.clear(); n = N(w.node_tree); out = w.node_tree.nodes.new('ShaderNodeOutputWorld')
el = n('SeparateXYZ', Vector=n('TexCoord').outputs['Generated']).outputs[2]
dome = n.ramp(n.math('ADD', n.math('MULTIPLY', el, .5), .5), [(0, (.30, .27, .24)), (.49, (.62, .52, .44)), (.56, (.62, .60, .58)), (.72, (.42, .52, .66)), (1, (.27, .39, .60))])
img = bpy.data.images.load(os.path.join(ROOT, 'assets', 'sky_plate.png')); img.colorspace_settings.name = 'sRGB'
plate = n('TexImage', _set=dict(image=img, extension='EXTEND'), Vector=n('TexCoord').outputs['Window']).outputs[0]
back = n('MapRange', Value=n('SeparateXYZ', Vector=n('TexCoord').outputs['Generated']).outputs[1], From_Min=.2, From_Max=-.9, To_Min=.62, To_Max=.80).outputs[0]
bg1 = n('Background', Color=dome, Strength=back); bg2 = n('Background', Color=plate, Strength=1.05)
w.node_tree.links.new(n('MixShader', i0=n('LightPath').outputs['Is Camera Ray'], i1=bg1.outputs[0], i2=bg2.outputs[0]).outputs[0], out.inputs[0])

# render settings
S.render.engine = 'CYCLES'; C = S.cycles
pr = bpy.context.preferences.addons['cycles'].preferences; DEV = 'CPU'
for kind in [os.environ['CYCLES_DEV']] if 'CYCLES_DEV' in os.environ else ['OPTIX', 'CUDA', 'METAL', 'HIP', 'ONEAPI']:      # first GPU backend that really has a device
    try: pr.compute_device_type = kind
    except TypeError: continue
    pr.get_devices()
    if any(d.type == kind for d in pr.devices): DEV = kind; break
for d in pr.devices: d.use = d.type == DEV
print('DEVICE', DEV, [d.name for d in pr.devices if d.use])
C.device = 'CPU' if DEV == 'CPU' else 'GPU'; C.samples = a.samples; C.use_adaptive_sampling = True; C.adaptive_threshold = .015
C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'; C.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; C.denoising_use_gpu = DEV != 'CPU'
C.max_bounces = 12; C.diffuse_bounces = 3; C.glossy_bounces = 4; C.transmission_bounces = 10; C.transparent_max_bounces = 16; C.caustics_reflective = C.caustics_refractive = False; C.sample_clamp_indirect = 6
S.cycles_curves.shape = 'RIBBONS'; S.cycles_curves.subdivisions = 2
S.view_settings.view_transform = 'Standard'; S.view_settings.look = 'None'      # tone curve lives in post.py
S.render.resolution_x = a.res; S.render.resolution_y = round(a.res*9/16/2)*2; S.render.film_transparent = False
if a.border:
    S.render.use_border = S.render.use_crop_to_border = True; S.render.border_min_x, S.render.border_min_y, S.render.border_max_x, S.render.border_max_y = a.border
if CLAY:
    m = simple('Clay', (.45, .45, .45), rough=.8); keep = ('Screen glass', 'Display off', 'Bubble glass', 'Keycap', 'Flip card', 'Clock window', 'Flip digits')
    for o in bpy.data.objects:
        for i in range(len(getattr(o.data, 'materials', None) or ())):
            if o.data.materials[i].name not in keep: o.data.materials[i] = m
S.view_layers[0].use_pass_z = True; S.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'; S.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; S.render.image_settings.color_depth = '16'; S.render.filepath = a.out
if a.anim:
    import motion, numpy as np
    motion.apply(cam)
    if a.check: import check_motion; check_motion.run(); sys.exit(0)
    # sky must stay put in the world while the camera turns: project the wide plate from the still's camera
    nt = w.node_tree; d = n('TexCoord').outputs['Generated']; dot = lambda v: n('VectorMath', _set=dict(operation='DOT_PRODUCT'), i0=d, i1=tuple(v)).outputs['Value']; dz = n.math('MAXIMUM', dot(FWD), .05)
    px = n.math('MULTIPLY_ADD', n.math('DIVIDE', dot(RIGHT), dz), F, W/2); py = n.math('MULTIPLY_ADD', n.math('DIVIDE', dot(UP), dz), -F, H/2); X0, X1, Y0, Y1 = -800, 1536, -1300, 260
    uv = n('CombineXYZ', X=n.math('DIVIDE', n.math('SUBTRACT', px, X0), X1-X0), Y=n.math('SUBTRACT', 1.0, n.math('DIVIDE', n.math('SUBTRACT', py, Y0), Y1-Y0)))
    wide = bpy.data.images.load(os.path.join(ROOT, 'assets', 'sky_wide.png')); nt.links.new(n('TexImage', _set=dict(image=wide, extension='EXTEND'), Vector=uv.outputs[0]).outputs[0], bg2.inputs[0])
    S.render.use_motion_blur = True; S.render.motion_blur_shutter = .4; C.adaptive_threshold = .025; S.render.use_persistent_data = True
if a.style: import style; style.apply(a.style)
print('built in %.1fs' % (time.time()-t0))
if a.save: bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=a.save, compress=True)
if a.anim and not a.no_render:
    fr = []
    for part in (a.frames or f'1-{motion.END}').split(','):
        r, _, st = part.partition(':'); lo, _, hi = r.partition('-'); fr += range(int(lo), int(hi or lo)+1, int(st or 1))
    os.makedirs(a.outdir, exist_ok=True); t = time.time(); done = 0
    for f in fr[a.part[0]::a.part[1]]:
        dst = os.path.join(a.outdir, 'f_%04d.npz' % f)
        if os.path.exists(dst): continue                                    # finished frames are kept, so a stopped render resumes
        S.frame_set(f); S.render.filepath = dst[:-4]+'.exr'; bpy.ops.render.render(write_still=True); rgb, z = exr2npy.read(S.render.filepath)
        np.savez(dst[:-4]+'_tmp.npz', rgb=rgb, z=z.astype(np.float16)); os.replace(dst[:-4]+'_tmp.npz', dst); os.remove(S.render.filepath); done += 1
    print('RENDERED %d frames, %.2fs each' % (done, (time.time()-t)/max(done, 1)))
elif not a.no_render:
    t = time.time(); bpy.ops.render.render(write_still=True); print('RENDERED %s in %.1fs' % (a.out, time.time()-t)); exr2npy.convert(os.path.abspath(a.out))
    if a.detail:
        x0, y0, x1, y1 = a.detail; t = time.time(); R_ = S.render; R_.resolution_x, R_.resolution_y = 2560, 1440; R_.use_border = R_.use_crop_to_border = True
        R_.border_min_x, R_.border_max_x, R_.border_min_y, R_.border_max_y = x0/736, x1/736, 1-y1/414, 1-y0/414; R_.filepath = a.out[:-4]+'_detail.exr'
        C.samples = 96; bpy.ops.render.render(write_still=True); exr2npy.convert(os.path.abspath(R_.filepath)); print('RENDERED detail in %.1fs' % (time.time()-t))
