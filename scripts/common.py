"""Shared helpers: camera ray maths, mesh builders, node shorthand."""
import bpy, bmesh, json, os, math, numpy as np
from mathutils import Matrix, Vector, Euler
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MATCH = json.load(open(os.path.join(ROOT, 'assets', 'match.json')))
W, H = 736, 414                       # reference pixel space used for every placement
CAM = Vector(MATCH['camera']['loc']); PITCH = math.radians(MATCH['camera']['pitch_deg'])
F = W * MATCH['camera']['lens'] / MATCH['camera']['sensor']
FWD = Vector((0, math.cos(PITCH), -math.sin(PITCH))); RIGHT = Vector((1, 0, 0)); UP = RIGHT.cross(FWD)

def ray(px, py, depth):
    return CAM + depth * (FWD + RIGHT * (px - W/2) / F - UP * (py - H/2) / F)
def pose(name):
    return Matrix(MATCH['objects'][name]['matrix'])
def place(px, py, depth, lean=0, tilt=0, yaw=0):
    """lean: top to the right in image; tilt: top away from camera; yaw about own axis (deg)."""
    r = math.radians
    return Matrix.Translation(ray(px, py, depth)) @ Matrix.Rotation(r(lean), 4, 'Y') @ Matrix.Rotation(-r(tilt), 4, 'X') @ Matrix.Rotation(r(yaw), 4, 'Z')

# ---------- objects ----------
def coll(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c
def add(name, data, col, mat=None, M=None, parent=None):
    o = bpy.data.objects.new(name, data); coll(col).objects.link(o)
    if mat is not None: data.materials.append(mat)
    if parent: o.parent = parent
    if M is not None: o.matrix_local = M
    return o
def empty(name, col, M):
    o = bpy.data.objects.new(name, None); o.empty_display_size = .05; coll(col).objects.link(o); o.matrix_world = M; return o
def smooth(me, angle=35):
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(angle))
def mesh(name, v, f, smooth_angle=35):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], f); me.update()
    if smooth_angle: smooth(me, smooth_angle)
    return me
def rrect(w, d, r, n=8):
    pts = []
    for cx, cy, a0 in ((w/2-r, d/2-r, 0), (-w/2+r, d/2-r, 90), (-w/2+r, -d/2+r, 180), (w/2-r, -d/2+r, 270)):
        for i in range(n+1):
            a = math.radians(a0 + 90*i/n); pts.append((cx + r*math.cos(a), cy + r*math.sin(a)))
    return pts
def slab(name, w, d, h, r=.004, bevel=.0008, seg=3, n=8, z0=0):
    """Rounded-rectangle slab, bottom at z0, with softly bevelled rims."""
    p = rrect(w, d, r, n); N = len(p); v, rings = [], []
    prof = []
    for i in range(seg+1):
        a = math.pi/2*i/seg; prof.append((bevel*(1-math.sin(a)), bevel*(1-math.cos(a))))
    levels = [(ins, z0+zz) for ins, zz in prof] + [(ins, z0+h-zz) for ins, zz in reversed(prof)]
    for ins, z in levels:
        q = rrect(w-2*ins, d-2*ins, max(r-ins, 1e-5), n); rings.append(len(v)); v += [(x, y, z) for x, y in q]
    f = [tuple(range(N-1, -1, -1)), tuple(range(rings[-1], rings[-1]+N))]
    for a, b in zip(rings, rings[1:]):
        f += [(a+i, a+(i+1) % N, b+(i+1) % N, b+i) for i in range(N)]
    me = mesh(name, v, f); me.polygons[0].use_smooth = me.polygons[1].use_smooth = False      # keep big faces truly flat so reflections don't bend
    return me
def lathe(name, prof, n=96, ribs=0, amp=0, angle=35):
    """Revolve [(radius, z)...]; radius 0 closes the end."""
    v, f, rows = [], [], []
    for r, z in prof:
        if r < 1e-6: rows.append([len(v)]); v.append((0, 0, z)); continue
        row = []
        for i in range(n):
            a = 2*math.pi*i/n; rr = r*(1+amp*math.cos(ribs*a)); row.append(len(v)); v.append((rr*math.cos(a), rr*math.sin(a), z))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            j = (i+1) % n
            if len(a) == 1 and len(b) == 1: continue
            if len(a) == 1: f.append((a[0], b[j], b[i]))
            elif len(b) == 1: f.append((a[i], a[j], b[0]))
            else: f.append((a[i], a[j], b[j], b[i]))
    me = mesh(name, v, f, angle)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return me
def tube(name, pts, r0, r1, col, mat, parent=None, M=None):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = 1; c.bevel_resolution = 3; c.use_fill_caps = True
    s = c.splines.new('NURBS'); s.points.add(len(pts)-1); s.use_endpoint_u = True; s.order_u = min(4, len(pts))
    for i, p in enumerate(pts):
        s.points[i].co = (*p, 1); s.points[i].radius = r0 + (r1-r0)*i/(len(pts)-1)
    return add(name, c, col, mat, M, parent)

def system_font(bold=False):
    """An Arial-like face on Windows, macOS or Linux; None falls back to Blender's built-in font."""
    n = 'arialbd.ttf' if bold else 'arial.ttf'; m = 'Arial Bold.ttf' if bold else 'Arial.ttf'; l = 'LiberationSans-Bold.ttf' if bold else 'LiberationSans-Regular.ttf'
    return next((p for p in ('C:/Windows/Fonts/'+n, '/System/Library/Fonts/Supplemental/'+m, '/usr/share/fonts/truetype/liberation/'+l, '/usr/share/fonts/liberation-sans/'+l) if os.path.exists(p)), None)

# ---------- nodes ----------
class N:
    """Small wrapper so materials read like formulas."""
    def __init__(s, tree): s.t = tree
    def __call__(s, kind, _out=0, _set=None, **inp):
        n = s.t.nodes.new('ShaderNode' + kind)
        for k, v in (_set or {}).items(): setattr(n, k, v)
        for k, v in inp.items():
            k = k.replace('_', ' ')
            sock = n.inputs[int(k[1:])] if k[0] == 'i' and k[1:].isdigit() else n.inputs[k]
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
            else: sock.default_value = v
        return n
    def math(s, op, a, b=0.0, c=None, clamp=False):
        n = s.t.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[0]
    def mix(s, fac, a, b, mode='MIX'):
        n = s.t.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode
        en = [i for i in n.inputs if i.enabled]
        for sock, v in zip(en, (fac, a, b)):
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
            else: sock.default_value = (*v, 1) if sock.type == 'RGBA' and len(v) == 3 else v
        return next(o for o in n.outputs if o.enabled)
    def ramp(s, fac, stops):
        n = s.t.nodes.new('ShaderNodeValToRGB'); s.t.links.new(fac, n.inputs[0]); e = n.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for el, (p, c) in zip(e, stops): el.position = p; el.color = (*c, 1)
        return n.outputs[0]
def material(name):
    m = bpy.data.materials.new(name); t = m.node_tree; t.nodes.clear()
    return m, N(t), t.nodes.new('ShaderNodeOutputMaterial')
def simple(name, color, rough=.5, metal=0, spec=.5, coat=0, noise=0, scale=60, bump=0, trans=0, coat_rough=.05):
    """Principled with optional colour mottling, bump and thin translucency."""
    m, n, out = material(name)
    col = (*color, 1); kw = {}
    if noise or bump:
        co = n('TexCoord').outputs['Object']; tx = n('TexNoise', Vector=co, Scale=scale, Detail=6.0, Roughness=.6).outputs[0]
        if noise: col = n.mix(tx, tuple(c*(1-noise) for c in color), tuple(min(1, c*(1+noise)) for c in color))
        if bump: kw['Normal'] = n('Bump', Height=tx, Strength=bump, Distance=.001).outputs[0]
    b = n('BsdfPrincipled', Base_Color=col, Roughness=rough, Metallic=metal, Coat_Weight=coat, Coat_Roughness=coat_rough, **{'Specular_IOR_Level': spec}, **kw)
    sh = b.outputs[0]
    if trans:
        tr = n('BsdfTranslucent', Color=col); sh = n('MixShader', i0=trans, i1=sh, i2=tr.outputs[0]).outputs[0]
    n.t.links.new(sh, out.inputs[0]); return m
