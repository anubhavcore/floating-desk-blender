"""Breakdown looks for the comparison video: 'wire' (coloured wireframe on navy) and 'flat' (plain colours, even light, no effects)."""
from common import *
WIRE = {'Laptop': (1.0, .46, .10), 'Clock': (.30, .62, 1.0), 'Book': (.70, .48, 1.0), 'Booklet': (.92, .55, .95), 'Glasses case': (1.0, .40, .34), 'Pen holder': (.95, .85, .45),
        'Cactus': (.26, .95, .42), 'Monstera': (.45, 1.0, .30), 'Cup': (1.0, .66, .32), 'Desk': (.36, .78, .95)}
NAVY = (.0050, .0125, .0215)
def flat_world(col):
    t = bpy.context.scene.world.node_tree; t.nodes.clear(); n = N(t); o = t.nodes.new('ShaderNodeOutputWorld'); t.links.new(n('Background', Color=(*col, 1), Strength=1.0).outputs[0], o.inputs[0])
def wire_mat(name, col, size=.9, fill=.020, see_through=0., gain=1.):
    m, n, out = material('Wire '+name); w = n('Wireframe', _set=dict(use_pixel_size=True), Size=size).outputs[0]
    line = n('Emission', Color=(*col, 1), Strength=gain).outputs[0]; body = n('Emission', Color=(*(NAVY[i]+col[i]*fill for i in range(3)), 1), Strength=1.0).outputs[0]
    if see_through: body = n('MixShader', i0=see_through, i1=body, i2=n('BsdfTransparent').outputs[0]).outputs[0]
    n.t.links.new(n('MixShader', i0=w, i1=body, i2=line).outputs[0], out.inputs[0]); return m
def apply(kind):
    S = bpy.context.scene; cam = S.camera.data; S.render.use_motion_blur = False; cam.dof.use_dof = False
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
    if kind == 'flat': flat_world((.78, .80, .83)); return
    flat_world(NAVY); S.cycles.use_denoising = False; mats = {k: wire_mat(k, c) for k, c in WIRE.items()}
    ground = wire_mat('Ground', (.050, .150, .190), size=.8, fill=.0); glass = wire_mat('Glass', (.30, .55, .70), size=.3, see_through=.985, gain=.30); heads = wire_mat('Heads', (.18, .42, .48), size=.6)
    digits = wire_mat('Digits', (.62, .82, 1.0), fill=.80)          # solid, so the time stays readable
    g, n, out = material('Wire grass'); t = n('HairInfo').outputs['Intercept']; n.t.links.new(n('Emission', Color=n.mix(t, (.005, .016, .025), (.034, .130, .165)), Strength=1.0).outputs[0], out.inputs[0])
    for o in bpy.data.objects:
        d = o.data
        if d is None or not hasattr(d, 'materials'): continue
        r = o
        while r.parent: r = r.parent
        if o.name.startswith('Digits'): d.materials[0] = digits; continue
        m = g if o.type == 'CURVES' and o.name != 'Cactus spines' else mats.get(r.name) or (glass if o.name.startswith('Bubble') else ground if o.name.startswith('Ground') else heads)
        if len(d.materials) == 0: d.materials.append(m)
        for i in range(len(d.materials)): d.materials[i] = m
        if o.type == 'CURVES' and o.name in ('Grass', 'Stray stems'): d.attributes['radius'].data.foreach_set('value', np.full(len(d.attributes['radius'].data), .00034, 'f'))
