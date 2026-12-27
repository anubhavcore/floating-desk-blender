"""Terrain, wind-combed grass (real curves, one per blade), seed heads, flowers."""
from common import *
import random
RNG = np.random.default_rng(11)
P_ = np.random.default_rng(5).permutation(4096)
G_ = np.random.default_rng(6).uniform(-1, 1, 4096)

def vnoise(x, y, s, seed=0):
    """Smooth 2-D value noise in [-1, 1]; s = feature size in metres."""
    x = x/s + seed*17.31; y = y/s - seed*9.77
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x-xi, y-yi
    u, v = fx*fx*fx*(fx*(fx*6-15)+10), fy*fy*fy*(fy*(fy*6-15)+10)
    g = lambda a, b: G_[(P_[(a+seed*31) & 4095] + b) & 4095]
    return (g(xi, yi)*(1-u)+g(xi+1, yi)*u)*(1-v) + (g(xi, yi+1)*(1-u)+g(xi+1, yi+1)*u)*v
sstep = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
gauss = lambda x, y, cx, cy, sx, sy: np.exp(-((x-cx)/sx)**2-((y-cy)/sy)**2)

# ridge line read off the reference: image column -> image row
RX = [-120, 0, 60, 130, 200, 260, 330, 430, 500, 560, 620, 660, 736, 860]
RY = [84, 84, 84, 87, 93, 97, 97, 96, 92, 87, 83, 77, 73, 70]
CREST, TOP = 6.6, .175      # crest distance and typical standing height of the grass
def ground(x, y):
    dep = np.maximum(y*math.cos(PITCH) + (CAM.z-.2)*math.sin(PITCH), .3)
    px = W/2 + F*x/dep; row = np.interp(px, RX, RY)
    crest = CREST - .9*sstep(560, 720, px)
    zc = CAM.z - crest*np.tan(PITCH + np.arctan((row-H/2)/F)) - TOP - .055
    z = zc*sstep(4.0, 6.0, y)
    z = z - .16*np.maximum(y-crest, 0)**1.6
    z = z + (.060*vnoise(x, y, .85, 1) + .042*vnoise(x, y, .36, 2))*(1-.6*sstep(5.2, 6.2, y)) + .060*(1-sstep(4.2, 6.0, y))
    z = z + .165*gauss(x, y, .66, 2.86, .50, .36) - .06*gauss(x, y, -.30, 3.05, .60, .24) + .095*gauss(x, y, .40, 3.02, .25, .13)    # swell that swallows the desk's right end
    z = z - .085*gauss(x, y, -.75, 3.20, .45, .32)                                        # dip that shows the legs
    z = z - .10*gauss(x, y, -.15, 3.65, .85, .35)                                         # hollow under the desk
    return z

def blades(n, x, y, length, phi, b0, b1, npt=8):
    """Integrate each blade from near-vertical b0 to lean b1 (radians from vertical) along heading phi."""
    t = (np.arange(npt)/(npt-1))[None, :]; ang = b0[:, None] + (b1-b0)[:, None]*t**.85
    ph = phi[:, None] + RNG.normal(0, .16, n)[:, None]*t
    seg = (length/(npt-1))[:, None]; am = .5*(ang[:, 1:]+ang[:, :-1]); pm = .5*(ph[:, 1:]+ph[:, :-1])
    d = np.stack([np.sin(am)*np.cos(pm), np.sin(am)*np.sin(pm), np.cos(am)], -1)*seg[..., None]
    p = np.zeros((n, npt, 3)); p[:, 1:] = np.cumsum(d, 1); p[..., 0] += x[:, None]; p[..., 1] += y[:, None]; p[..., 2] += ground(x, y)[:, None] - .01
    return p

def flow(x, y):
    """Wind heading, lean and length fields shared by every blade."""
    phi = .22 + .62*vnoise(x, y, 1.15, 3) + .38*vnoise(x, y, .45, 4)
    lean = .86 + .36*vnoise(x, y, .9, 5) + .30*vnoise(x, y, .34, 6)
    ln = (.225 + .040*vnoise(x, y, .8, 7) + .045*vnoise(x, y, .27, 8))*(1-.22*sstep(4.6, 6.2, y))
    swirl = gauss(x, y, .42, 2.45, .42, .16); lean = lean + .45*swirl; phi = phi*(1-.7*swirl)     # flattened streak, lower right
    return phi, lean, ln

ANIM = False          # shoot.py --anim switches wind on
def hair(name, P, rad, col, mat, taper=(1, .12), root=None, bend=None):
    n, k = P.shape[:2]; c = bpy.data.hair_curves.new(name); c.add_curves([k]*n)
    c.attributes['position'].data.foreach_set('vector', P.astype('f').ravel())
    t = np.arange(k)/(k-1); prof = taper[1] + (taper[0]-taper[1])*(1-t**2.2); prof[0] *= .8
    c.attributes.new('radius', 'FLOAT', 'POINT').data.foreach_set('value', (rad[:, None]*prof[None]).astype('f').ravel())
    c.attributes.new('gcol', 'FLOAT_COLOR', 'CURVE').data.foreach_set('color', np.c_[col, np.ones(n)].astype('f').ravel())
    if ANIM:          # what the wind modifier needs: where each blade is rooted and how freely each point moves
        c.attributes.new('root', 'FLOAT_VECTOR', 'CURVE').data.foreach_set('vector', (P[:, 0] if root is None else root).astype('f').ravel())
        c.attributes.new('bend', 'FLOAT', 'POINT').data.foreach_set('value', (np.tile(t**1.7, n) if bend is None else np.full(n*k, bend)).astype('f'))
    o = add(name, c, 'Meadow', mat)
    if ANIM: wind(o, 'CURVE')
    return o

def wind_group(domain):
    """Geometry Nodes breeze: slow gusts travelling left to right plus a fine flutter, strongest at the tips."""
    nm = 'Meadow wind ' + domain.lower(); g = bpy.data.node_groups.get(nm)
    if g: return g
    g = bpy.data.node_groups.new(nm, 'GeometryNodeTree'); g.is_modifier = True
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n, L = g.nodes, g.links
    def node(kind, inp=(), **kw):
        q = n.new(kind)
        for a, b in kw.items(): setattr(q, a, b)
        for i, v in inp:
            if isinstance(v, bpy.types.NodeSocket): L.new(v, q.inputs[i])
            else: q.inputs[i].default_value = v
        return q
    M = lambda op, a, b=0., c=0.: node('ShaderNodeMath', ((0, a), (1, b), (2, c)), operation=op).outputs[0]
    gi, go = n.new('NodeGroupInput'), n.new('NodeGroupOutput'); sec = n.new('GeometryNodeInputSceneTime').outputs['Seconds']
    attr = lambda name, typ: next(o for o in node('GeometryNodeInputNamedAttribute', (('Name', name),), data_type=typ).outputs if o.enabled and o.name == 'Attribute')
    x, y, _ = node('ShaderNodeSeparateXYZ', ((0, attr('root', 'FLOAT_VECTOR')),)).outputs
    def noise(sx, sy, speed, rate, seed):
        v = node('ShaderNodeCombineXYZ', ((0, M('MULTIPLY_ADD', M('MULTIPLY_ADD', sec, -speed, x), sx, seed)), (1, M('MULTIPLY', y, sy)), (2, M('MULTIPLY', sec, rate)))).outputs[0]
        q = node('ShaderNodeTexNoise', (('Vector', v), ('Scale', 1.), ('Detail', 1.))); return M('SUBTRACT', q.outputs[0], .5)
    gust, side, flut = noise(.95, .7, 1.25, .10, 3.1), noise(1.3, 1.1, .8, .16, 41.7), noise(9., 7., .9, 1.5, 77.)
    dx = M('ADD', M('MULTIPLY_ADD', gust, .150, .006), M('MULTIPLY', flut, .020)); dy = M('ADD', M('MULTIPLY', side, .060), M('MULTIPLY', flut, .012)); dz = M('MULTIPLY', dx, -.32)
    off = node('ShaderNodeCombineXYZ', ((0, dx), (1, dy), (2, dz))).outputs[0]
    ev = node('GeometryNodeFieldOnDomain', data_type='FLOAT_VECTOR', domain=domain); vi = next(i for i in ev.inputs if i.enabled); L.new(off, vi); vo = next(o for o in ev.outputs if o.enabled)
    sc = node('ShaderNodeVectorMath', ((0, vo),), operation='SCALE'); L.new(attr('bend', 'FLOAT'), sc.inputs['Scale'])
    sp = n.new('GeometryNodeSetPosition'); L.new(gi.outputs[0], sp.inputs['Geometry']); L.new(sc.outputs[0], sp.inputs['Offset']); L.new(sp.outputs[0], go.inputs[0]); return g
def wind(o, domain): o.modifiers.new('Wind', 'NODES').node_group = wind_group(domain); o.cycles.use_deform_motion = False

def backfield():
    """Sparse meadow behind the start camera; only ever seen as a reflection in the laptop screen."""
    n = 70000; x, y = RNG.uniform(-3.2, 3.2, n), RNG.uniform(-4.0, 1.56, n); phi, lean, ln = flow(x, y)
    hair('Grass behind camera', blades(n, x, y, ln*1.1, phi+RNG.normal(0, .3, n), RNG.uniform(0, .4, n), lean, 5), np.full(n, .0042), palette(x, y, n), bpy.data.materials['Meadow grass'])
    xs, ys = np.meshgrid(np.linspace(-3.6, 3.6, 40), np.linspace(-4.4, 1.0, 40)); v = np.c_[xs.ravel(), ys.ravel(), ground(xs.ravel(), ys.ravel())-.012]
    add('Ground behind camera', mesh('Ground behind camera', v.tolist(), [(j*40+i, j*40+i+1, j*40+i+41, j*40+i+40) for j in range(39) for i in range(39)], 80), 'Meadow', bpy.data.materials['Damp soil'])

def merge_heads():
    """Join flower and seed heads per material and tag them with their stem's root, so they ride the same wind."""
    groups = {}
    for o in [o for o in coll('Meadow').objects if 'root' in o]: groups.setdefault(o.data.materials[0].name, []).append(o)
    for mat, obs in groups.items():
        V, Fc, Rt, b = [], [], [], 0
        for o in obs:
            q = np.array([v.co for v in o.data.vertices]); M_ = np.array(o.matrix_world); V.append(q @ M_[:3, :3].T + M_[:3, 3]); Fc += [tuple(b+i for i in p.vertices) for p in o.data.polygons]; Rt.append(np.tile(list(o['root']), (len(q), 1))); b += len(q)
        V, Rt = np.concatenate(V), np.concatenate(Rt); me = bpy.data.meshes.new('Heads '+mat); me.from_pydata(V.tolist(), [], Fc); me.shade_smooth()
        me.attributes.new('root', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', Rt.astype('f').ravel()); me.attributes.new('bend', 'FLOAT', 'POINT').data.foreach_set('value', np.ones(len(V), 'f'))
        for o in obs: bpy.data.objects.remove(o)
        wind(add('Heads '+mat, me, 'Meadow', bpy.data.materials[mat]), 'POINT')

def grass_mat():
    m, n, out = material('Meadow grass')
    g = n('Attribute', _set=dict(attribute_name='gcol')).outputs['Color']; t = n('HairInfo').outputs['Intercept']
    root = n.mix(1.0, g, (.07, .12, .08), 'MULTIPLY'); tip = n.mix(1.0, g, (2.10, 1.85, 1.45), 'MULTIPLY')
    col = n.mix(n.ramp(t, [(.16, (0, 0, 0)), (.70, (1, 1, 1))]), root, g)
    col = n.mix(n.ramp(t, [(.55, (0, 0, 0)), (1, (1, 1, 1))]), col, tip)
    b = n('BsdfPrincipled', Base_Color=col, Roughness=.42, **{'Specular_IOR_Level': .42})
    tl = n('BsdfTranslucent', Color=n.mix(1.0, col, (1.45, 1.30, .50), 'MULTIPLY'))
    n.t.links.new(n('MixShader', i0=.46, i1=b.outputs[0], i2=tl.outputs[0]).outputs[0], out.inputs[0]); return m

def light_waves(x, y):
    """Slow light/dark swathes, as if thin cloud shade and folded grass alternate down the slope."""
    a = .82 + .52*vnoise(x, y*1.35, .80, 12) + .34*vnoise(x*.8, y*1.6, .34, 13)
    for cx, cy, sx, sy, k in ((1.9, 5.6, .9, .55, -.45), (-1.0, 2.55, .75, .16, -.38), (.25, 2.28, .45, .12, -.35), (.95, 2.62, .5, .15, -.30), (-.55, 4.15, .9, .22, -.30),
                              (-1.6, 5.4, 1.1, .60, -.10), (.6, 4.9, .8, .40, -.08), (.55, 4.15, .5, .25, .28), (-.35, 2.95, .55, .14, .65), (-.75, 1.98, .7, .26, 1.5), (.62, 2.38, .22, .09, .25), (1.35, 3.1, .3, .25, .25)):
        a = a + k*gauss(x, y, cx, cy, sx, sy)
    return np.clip(a, .16, 1.95)

def palette(x, y, n):
    """Per-blade albedo: deep green to yellow-green in patches, a few dry straws."""
    deep, mid, lime, dry = np.array([.030, .105, .020]), np.array([.100, .215, .034]), np.array([.270, .365, .070]), np.array([.36, .28, .10])
    f = np.clip(.46 + .34*vnoise(x, y, 1.3, 9) + .22*vnoise(x, y, .35, 10) + RNG.normal(0, .20, n), 0, 1)[:, None]
    c = np.where(f < .5, deep+(mid-deep)*f*2, mid+(lime-mid)*(f*2-1)); k = RNG.random(n) < .022
    c[k] = dry*RNG.uniform(.6, 1.1, (k.sum(), 1)); w = light_waves(x, y)[:, None]; c = c*np.clip(np.exp(RNG.normal(-.06, .42, (n, 1))), .35, 2.4)*w
    return np.minimum(c*np.array([1, 1.06, 1.1])**np.clip((.9-w)*2.2, 0, 1.6), .85)

def desk_mask(P, rad=0):
    """True for blades that would pierce the visible part of the desk top or its left end."""
    Mi = np.array(pose('board').inverted()); w = MATCH['objects']['board']['extra'][0]
    q = P @ Mi[:3, :3].T + Mi[:3, 3]; u, v, z = q[..., 0], q[..., 1], q[..., 2]
    slab = (u > -.012) & (u < 1.335) & (v > -.012) & (v < w+.012) & (z > -.034) & (z < .004)
    over = (u > -.01) & (u < 1.30) & (v > .012) & (v < w-.01) & (z > -.03)
    legs = (u > -.02) & (u < .13) & (v > -.10) & (v < .02) & (z > -.085)      # keep a sight line to the left legs
    # art-directed trim: keep the camera's view of the desk clear, thinning out towards its buried right end
    e = P - np.array(CAM); dz = e @ np.array(FWD); px = W/2 + F*(e @ np.array(RIGHT))/dz; py = H/2 - F*(e @ np.array(UP))/dz
    top = 218 + (px-153)*.098; back = np.where(px < 198, 218-(px-153)*.733, 185+(px-198)*.096); front = z.mean(1, keepdims=True)*0 + (v < w*.5)
    line = np.minimum(top+3.5, np.interp(px, [372, 398, 430, 465, 500], [246, 236, 226.5, 219, 214]))      # drawn grass line where the desk sinks in
    seen = front.astype(bool) & (py > back) & (py < line) & (px > 150) & (px < 505)
    seen_legs = (v < .34) & (px > 158) & (px < 207) & (py > 215) & (py < 237)
    chance = np.interp(px, [150, 355, 400, 470, 505], [1, .990, .985, .998, 1]); roll = RNG.random((len(P), 1))
    clock = (dz < 3.45) & (px > 456) & (px < 522) & (py > 172) & (py < 211)                                  # nothing crosses the clock
    return (slab | over | legs | clock | (seen & (roll < chance)) | seen_legs).any(1)

def grass(density=1.0):
    """Generate, or reload from assets/cache when nothing that shapes the grass has changed."""
    import hashlib, inspect
    src = ''.join(inspect.getsource(f) for f in (vnoise, ground, blades, flow, desk_mask, grass_data)) + repr((density, RX, RY, CREST, TOP, MATCH))
    d = os.path.join(ROOT, 'assets', 'cache'); os.makedirs(d, exist_ok=True); path = os.path.join(d, 'grass_%s.npz' % hashlib.md5(src.encode()).hexdigest()[:10])
    if not os.path.exists(path):                       # write aside, then swap in, so parallel renders never read a half-written file
        tmp = path[:-4] + '_%d.npz' % os.getpid(); np.savez(tmp, **{k: v.astype('f') for k, v in grass_data(density).items()})
        try: os.replace(tmp, path)
        except OSError: os.remove(tmp)
    z = np.load(path); mat = grass_mat(); print('blades', len(z['P']))
    tint = lambda Q: palette(Q[:, 0, 0], Q[:, 0, 1], len(Q)); A, B = z['P'], z['P2']
    hair('Grass', A, z['rad'], tint(A), mat); hair('Stray stems', B, np.full(len(B), .00115), tint(B)*1.5, mat)

def grass_data(density):
    y0, y1 = 1.55, 8.4; area = 0.36*(y1**2-y0**2)*1.0 + 1.7*(y1-y0); n = int(area*26000*density)
    y = np.sqrt(RNG.uniform(0, 1, n)*((y1+2.3)**2-(y0+2.3)**2)+(y0+2.3)**2)-2.3          # density follows the widening frustum
    half = .36*(y+.3)+.55; x = RNG.uniform(-1, 1, n)*half + .15
    # tufts: blades borrow heading, lean and length from their nearest tuft cell
    cell = .085; ix, iy = np.floor(x/cell), np.floor(y/cell); h = ((ix*73856093).astype(np.int64) ^ (iy*19349663).astype(np.int64)) & 4095
    r1, r2, r3 = G_[h], G_[(h*7+13) & 4095], G_[(h*13+29) & 4095]
    cx, cy = (ix+.5+.35*r1)*cell, (iy+.5+.35*r2)*cell; pull = .46; x += (cx-x)*pull; y += (cy-y)*pull
    phi, lean, ln = flow(x, y)
    phi = phi + .38*r1 + RNG.normal(0, .24, n); lean = np.clip(lean + .26*r2 + RNG.normal(0, .18, n), .15, 1.95)
    ln = ln*(1+.30*r3)*np.clip(RNG.normal(1, .17, n), .45, 1.5)
    P = blades(n, x, y, ln, phi, np.clip(RNG.normal(.16, .10, n), 0, .5), lean)
    keep = ~desk_mask(P); P = P[keep]; x, y = x[keep], y[keep]; n = len(P)
    rad = np.clip(RNG.normal(.00180, .00040, n), .0008, .0030)*(1+.10*np.clip(y-4, 0, 4)); out = dict(P=P, rad=rad)
    # taller stray stems that break up the fur look
    k = int(5200*density); y = RNG.uniform(1.7, 6.6, k); x = RNG.uniform(-1, 1, k)*(.36*y+.4); phi, lean, ln = flow(x, y)
    P = blades(k, x, y, ln*RNG.uniform(1.15, 1.45, k), phi+RNG.normal(0, .35, k), RNG.uniform(.05, .3, k), lean*RNG.uniform(.55, .95, k)); m = ~desk_mask(P)
    out.update(P2=P[m]); return out

def terrain():
    nx, ny = 160, 200; ys = np.linspace(.9, 9.5, ny); v = []
    for y in ys:
        xs = np.linspace(-1, 1, nx)*(.36*y+1.6); v.append(np.c_[xs, np.full(nx, y), ground(xs, np.full(nx, y))-.012])
    f = [(j*nx+i, j*nx+i+1, (j+1)*nx+i+1, (j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)]
    add('Ground', mesh('Ground', np.concatenate(v).tolist(), f, 80), 'Meadow', simple('Damp soil', (.014, .019, .007), rough=.95, noise=.5, scale=40))

def on_grass(px, py, lift=0):
    """Point where the pixel's view ray meets the mean grass surface."""
    d = np.arange(1.5, 8, .01); a, b = np.array(ray(px, py, 0.0)), np.array(ray(px, py, 1.0)); p = a + d[:, None]*(b-a)
    hit = np.nonzero(p[:, 2] <= ground(p[:, 0], p[:, 1]) + TOP + lift)[0]
    return Vector(p[hit[0]].tolist()) if len(hit) else ray(px, py, 6.0)

def plants():
    rng = random.Random(3); T = Matrix.Translation
    seed = simple('Seed heads', (.78, .64, .20), rough=.6, trans=.35, noise=.2, scale=300); stem = simple('Seed stems', (.26, .27, .07), rough=.5, trans=.25)
    petal = simple('White petals', (.82, .78, .68), rough=.6, trans=.3); spike = simple('Timothy spike', (.86, .80, .56), rough=.75, trans=.25, noise=.12, scale=900)
    # shared meshes, instanced
    def merge(nm, parts, mat):
        bm = bmesh.new()
        for kind, M in parts:
            if kind == 'e': bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=7, radius=1, matrix=M)
        me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(mat); return me
    heads = []
    for v in range(4):
        parts = []
        for i in range(11):
            z = i*.0044; a = i*2.4 + v; s = .0030*(1-.045*i)*rng.uniform(.8, 1.2); r = .0032*(1-.06*i)
            parts.append(('e', T((r*math.cos(a), r*math.sin(a), z)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(.6, 4, 'Y') @ Matrix.Diagonal((s*.62, s*.62, s*1.25, 1))))
        heads.append(merge(f'Seed head {v}', parts, seed))
    fl = []
    for i in range(46):
        a, b = i*2.39996, math.acos(1-1.5*(i+.5)/46); d = Vector((math.sin(b)*math.cos(a), math.sin(b)*math.sin(a), math.cos(b)))
        fl.append(('e', T(d*.0075) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((.0016, .0010, .0048, 1))))
    flower = merge('White flower', fl, petal)
    stems = []
    def plant(px, py, me, scale, lean, ln=.17, lift=.02, r=.0008):
        top = on_grass(px, py, lift); d = Vector((math.sin(lean), rng.uniform(-.15, .15), math.cos(lean))).normalized()
        o = bpy.data.objects.new(me.name, me); coll('Meadow').objects.link(o)
        o.matrix_world = T(top) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(rng.uniform(0, 6.3), 4, 'Z') @ Matrix.Scale(scale, 4)
        c2 = top - d*ln*.45; foot = c2 - Vector((d.x*.3, 0, 1)).normalized()*ln*.65; o['root'] = list(foot)
        stems.append([[*(foot*(1-t)**2 + c2*2*t*(1-t) + top*t*t + Vector((0, 0, 0)))] for t in np.linspace(0, 1, 6)] + [[*(top + d*.045*scale)]])
        return o
    for x0, x1, y0, y1, cnt in ((268, 345, 262, 312, 17), (96, 158, 270, 312, 12), (382, 446, 288, 322, 13), (640, 668, 106, 128, 9), (538, 566, 156, 178, 8), (196, 212, 316, 330, 3), (672, 706, 388, 402, 3),
                                (430, 445, 90, 100, 2), (318, 345, 96, 150, 3), (570, 620, 176, 196, 5), (15, 150, 120, 180, 6), (560, 720, 200, 260, 7)):
        for _ in range(cnt): plant(rng.uniform(x0, x1), rng.uniform(y0, y1), rng.choice(heads), rng.uniform(1.35, 2.0), rng.gauss(.35, .4), lift=.03)
    for px, py, s in ((42, 115, .9), (3, 163, .9), (9, 158, .8), (55, 240, 1.2), (49, 235, .9), (153, 230, 1.1), (157, 236, .7), (90, 328, 1.0), (84, 314, .7), (210, 365, 1.0), (170, 110, .8), (177, 113, .7), (367, 157, .9),
                      (373, 165, .8), (605, 98, .7), (565, 147, .9), (573, 153, .9), (509, 98, .7), (512, 117, .7), (190, 118, .6), (30, 104, .6), (585, 166, .7), (694, 236, .6), (22, 186, .7)):
        plant(px, py, flower, s*1.25, rng.gauss(.2, .3), lift=.03)
    # soft timothy spikes in the out-of-focus foreground
    prof = [(0, 0), (.0040, .002), (.0050, .008)] + [(.0049*(1+.07*math.sin(i*2.7)-.004*i), .008+i*.0022) for i in range(1, 27)] + [(.0040, .069), (.0018, .0715), (0, .072)]
    sp = lathe('Timothy spike', prof, 40, ribs=13, amp=.07, angle=80); sp.materials.append(spike)
    for px, py, ln, lean in ((172, 377, 1.55, .20), (192, 369, 1.55, .46), (202, 404, 1.35, .62)):
        plant(px, py, sp, ln, lean, ln=.22, lift=.05, r=.0013)
    # fine bristles so the spikes read as plants, not rods
    br = []
    for _ in range(1500):
        a, z = rng.uniform(0, 6.283), rng.uniform(.002, .071); r = .0050 if z < .066 else .003; d = Vector((math.cos(a), math.sin(a), rng.uniform(.2, .9))).normalized()*rng.uniform(.0016, .0052)
        p = Vector((r*math.cos(a), r*math.sin(a), z)); br.append([p, p+d])
    for o in [o for o in coll('Meadow').objects if o.data == sp]:
        Q = np.array([[list(o.matrix_world @ q) for q in b] for b in br]); hair('Spike bristles', Q, np.full(len(Q), .00026), np.tile([.8, .74, .5], (len(Q), 1)), spike, taper=(1, .3), root=np.tile(list(o['root']), (len(Q), 1)), bend=1.)
    S = np.array(stems); hair('Plant stems', S, np.full(len(S), .0011), np.tile([.26, .27, .07], (len(S), 1)), stem, taper=(1, .7))

def build(density=1.0):
    terrain()
    if density > 0:
        grass(density); plants()
        if ANIM: backfield(); merge_heads()
