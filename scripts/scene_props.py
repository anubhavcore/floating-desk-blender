"""Desk shelf and every floating object. Dimensions are real-world metres."""
from common import *
import random

def wood():
    m, n, out = material('Cherry planks')
    co = n('TexCoord').outputs['Object']; sep = n('SeparateXYZ', Vector=co)
    x, y, z = sep.outputs
    strip = n.math('FLOOR', n.math('DIVIDE', y, .030))
    off = n('TexWhiteNoise', _set=dict(noise_dimensions='1D'), W=strip)
    xo = n.math('ADD', x, n.math('MULTIPLY', off.outputs[0], 3.0))
    stave = n.math('FLOOR', n.math('DIVIDE', xo, .95))
    tone = n('TexWhiteNoise', _set=dict(noise_dimensions='2D'), Vector=n('CombineXYZ', X=strip, Y=stave).outputs[0]).outputs[0]
    grain_v = n('CombineXYZ', X=n.math('MULTIPLY', xo, 5.0), Y=n.math('MULTIPLY', y, 150.0), Z=n.math('ADD', n.math('MULTIPLY', z, 150.0), n.math('MULTIPLY', strip, 7.3))).outputs[0]
    grain = n('TexNoise', Vector=grain_v, Scale=1.0, Detail=5.0, Roughness=.62, Distortion=.6).outputs[0]
    broad = n('TexNoise', Vector=n('CombineXYZ', X=n.math('MULTIPLY', xo, 2.0), Y=n.math('MULTIPLY', y, 28.0), Z=strip).outputs[0], Scale=1.0, Detail=3.0).outputs[0]
    base = n.ramp(tone, [(0, (.50, .235, .150)), (.5, (.58, .310, .212)), (1, (.66, .390, .275))])
    col = n.mix(n.math('MULTIPLY', n.math('SUBTRACT', grain, .42, clamp=True), 2.6, clamp=True), base, n.mix(1.0, base, (.52, .38, .30), 'MULTIPLY'))
    col = n.mix(n.math('MULTIPLY', broad, .35), col, n.mix(1.0, col, (.72, .62, .56), 'MULTIPLY'))
    # hairline joints between strips
    fr = n.math('FRACT', n.math('DIVIDE', y, .030)); joint = n.math('LESS_THAN', fr, .022)
    col = n.mix(n.math('MULTIPLY', joint, .55), col, (.12, .045, .025))
    bump = n('Bump', Height=grain, Strength=.12, Distance=.0006)
    b = n('BsdfPrincipled', Base_Color=col, Roughness=n.math('ADD', .36, n.math('MULTIPLY', grain, .16)), Normal=bump.outputs[0], Coat_Weight=.12, Coat_Roughness=.25)
    n.t.links.new(b.outputs[0], out.inputs[0]); return m

def glass():
    """Thin-walled clear shell. Shadow rays pass so bubbles don't cast solid blobs."""
    m, n, out = material('Bubble glass')
    lp = n('LightPath'); g = n('BsdfGlass', Color=(1, 1, 1, 1), Roughness=0.0, IOR=1.38)
    film = n('BsdfGlossy', Color=(.95, .97, 1, 1), Roughness=.02)
    fres = n('LayerWeight', Blend=.18).outputs['Facing']
    s = n('MixShader', i0=n.math('MULTIPLY', n.math('POWER', fres, 3.0), .26), i1=g.outputs[0], i2=film.outputs[0])
    tr = n('BsdfTransparent', Color=(.93, .95, .95, 1))
    vis = n.math('MAXIMUM', lp.outputs['Is Shadow Ray'], lp.outputs['Is Diffuse Ray'])
    n.t.links.new(n('MixShader', i0=vis, i1=s.outputs[0], i2=tr.outputs[0]).outputs[0], out.inputs[0]); return m

def booklet_cover():
    m, n, out = material('Booklet photo cover')
    co = n('TexCoord').outputs['Object']
    a = n('TexNoise', Vector=co, Scale=22.0, Detail=6.0, Distortion=1.2).outputs[0]
    y = n('SeparateXYZ', Vector=co).outputs[1]
    photo = n.ramp(n.math('ADD', a, n.math('MULTIPLY', y, 2.5)), [(.30, (.030, .040, .022)), (.48, (.10, .13, .045)), (.60, (.22, .25, .11)), (.75, (.055, .065, .060))])
    n.t.links.new(n('BsdfPrincipled', Base_Color=photo, Roughness=.32).outputs[0], out.inputs[0]); return m

def text(name, body, size, mat, parent, M, font=None, depth=.0002):
    c = bpy.data.curves.new(name, 'FONT'); c.body = body; c.size = size; c.extrude = depth; c.align_x = 'CENTER'; c.align_y = 'CENTER'
    if font and os.path.exists(font): c.font = bpy.data.fonts.load(font, check_existing=True)
    return add(name, c, 'Props', mat, M, parent)

def build():
    T, Rx = Matrix.Translation, lambda a, ax='X': Matrix.Rotation(math.radians(a), 4, ax)
    rng = random.Random(7)
    alu = simple('Aluminium', (.74, .75, .77), rough=.42, metal=.85, noise=.03, scale=400)
    blk = simple('Screen glass', (.004, .004, .005), rough=.045, spec=.5)
    key = simple('Keycap', (.006, .006, .007), rough=.5, spec=.18)
    well = simple('Key well', (.10, .11, .125), rough=.6, spec=.2)
    white = simple('White plastic', (.80, .79, .77), rough=.38, bump=.05, scale=300)
    steel = simple('Dark steel', (.050, .058, .075), rough=.42, metal=.6)
    slate = simple('Slate book cloth', (.070, .092, .115), rough=.62, noise=.18, scale=900, bump=.35)
    paper = simple('Page block', (.78, .74, .66), rough=.8, noise=.10, scale=700)

    # ---- desk shelf ----
    e = empty('Desk', 'Props', pose('board')); w = MATCH['objects']['board']['extra'][0]; L = 1.32; th = .024
    add('Desk top', slab('Desk top', L, w, th, r=.006, bevel=.0022, seg=4), 'Props', wood(), T((L/2, w/2, -th)), e)
    leg = lathe('Leg', [(0, 0), (.0105, 0), (.0125, .002), (.0175, .235), (.0175, .245), (0, .245)], 40)
    for i, (x, y) in enumerate(((.060, .055), (.040, .255), (L-.06, .055), (L-.06, .3))):
        add(f'Leg {i}', leg.copy(), 'Props', steel, T((x, y, -th-.250)) @ Rx(3 if y < .1 else -3), e)
    add('Under rail', slab('Under rail', L-.08, .035, .010, r=.003), 'Props', steel, T((L/2, .055, -th-.0105)), e)

    # ---- laptop ----
    e = empty('Laptop', 'Props', pose('laptop')); lw, ld = .312, .221
    add('Base', slab('Base', lw, ld, .0125, r=.011, bevel=.0014, n=12), 'Props', alu, T((0, -ld/2, -.0125)), e)
    add('Key well', slab('Key well', .274, .106, .0004, r=.004, bevel=.0001, seg=1), 'Props', well, T((0, -.0735, -.00015)), e)
    kw, gap, x0 = .0163, .0027, -.274/2+.0022
    v = []; rows = [(.0085, [1.0]*14), (.0157, [1]*13+[1.35]), (.0157, [1.35]+[1]*13), (.0157, [1.62]+[1]*11+[1.72]), (.0157, [2.15]+[1]*10+[2.2]), (.0157, [1, 1, 1, 1.2, 5.4, 1.2, 1, 1, 1, 1])]
    yy = -.0225; keys = []
    for kh, cols in rows:
        unit = (.2696 - gap*(len(cols)-1)) / sum(cols); x = x0
        for c in cols:
            kww = unit*c; keys.append((x+kww/2, yy-kh/2, kww, kh)); x += kww+gap
        yy -= kh + gap - .0006
    for i, (kx, ky, a, b) in enumerate(keys):
        add(f'Key {i:02d}', slab(f'Key {i:02d}', a, b, .0010, r=.0016, bevel=.0003, seg=2, n=4), 'Props', key, T((kx, ky, .0002)), e)
    legend = simple('Key legends', (.55, .56, .58), rough=.6)
    L1, L2, L3, L4 = list('`1234567890-=') + ['delete'], ['tab'] + list('QWERTYUIOP[]') + ['\\'], ['caps'] + list("ASDFGHJKL;'") + ['return'], ['shift'] + list('ZXCVBNM,./') + ['shift']
    for (kx, ky, a, b), s in zip(keys, ['esc'] + [f'F{i}' for i in range(1, 13)] + [''] + L1 + L2 + L3 + L4 + ['fn', 'ctrl', 'opt', 'cmd', '', 'cmd', 'opt'] + ['']*3):
        if s: text('Legend '+s, s, .0062 if len(s) == 1 else .0030, legend, e, T((kx, ky, .00123)), system_font(), depth=0)
    pad = simple('Trackpad', (.70, .72, .76), rough=.34, metal=.85)
    add('Trackpad groove', slab('Trackpad groove', .1262, .0772, .0002, r=.005, bevel=.00005, seg=1), 'Props', well, T((0, -.1745, -.0001)), e)
    add('Trackpad', slab('Trackpad', .1252, .0762, .0003, r=.0047, bevel=.0001, seg=1), 'Props', pad, T((0, -.1745, -.00005)), e)
    hinge = lathe('Hinge', [(0, -.146), (.0046, -.146), (.0046, .146), (0, .146)], 32)
    add('Hinge', hinge, 'Props', alu, T((0, .001, -.0035)) @ Rx(90, 'Y'), e)
    a = math.radians(MATCH['objects']['laptop']['extra'][0]*100)
    lid = Matrix(((1, 0, 0, 0), (0, -math.cos(a), -math.sin(a), 0), (0, math.sin(a), -math.cos(a), 0), (0, 0, 0, 1)))  # Y runs up the lid, Z faces the user
    le = bpy.data.objects.new('Lid', None); coll('Props').objects.link(le); le.parent = e; le.matrix_local = lid
    add('Lid shell', slab('Lid shell', lw, ld-.003, .0048, r=.011, bevel=.0012, n=12), 'Props', alu, T((0, ld/2+.0015, -.0050)), le)
    add('Lid glass', slab('Lid glass', lw-.0056, ld-.0086, .0006, r=.0090, bevel=.0002, seg=2, n=12), 'Props', blk, T((0, ld/2+.0015, -.0004)), le)
    # switched-off display: near-black glass with faint wipe marks that only show in reflections
    disp, dn, dout = material('Display off'); q = dn('TexNoise', Vector=dn('Mapping', Vector=dn('TexCoord').outputs['Object'], Scale=(9, 26, 9), Rotation=(0, 0, .5)).outputs[0], Scale=1.6, Detail=6.0, Roughness=.62).outputs[0]
    dn.t.links.new(dn('BsdfPrincipled', Base_Color=(.0065, .0068, .008, 1), Roughness=dn.math('ADD', .030, dn.math('MULTIPLY', dn.math('POWER', q, 2.0), .085)), **{'Specular_IOR_Level': .5}).outputs[0], dout.inputs[0])
    add('Display', slab('Display', lw-.018, ld-.034, .0001, r=.003, bevel=.00002, seg=1), 'Props', disp, T((0, ld/2+.0075, .00022)), le)
    add('Camera dot', lathe('Camera dot', [(0, .0001), (.0011, .0001), (.0011, 0)], 20), 'Props', simple('Camera lens', (.010, .012, .020), rough=.15), T((0, ld-.0065, .0002)), le)

    # ---- flip clock ----
    e = empty('Clock', 'Props', pose('clock')); cw, cd, ch = MATCH['objects']['clock']['extra']
    F0 = Matrix(((1, 0, 0, 0), (0, 0, -1, -cd/2), (0, 1, 0, 0), (0, 0, 0, 1)))        # front face frame: x right, y up, z to viewer
    add('Clock body', slab('Clock body', cw, ch, cd, r=.011, bevel=.0045, seg=5, n=10), 'Props', white, F0 @ T((0, 0, -cd)), e)
    fr = simple('Clock face panel', (.40, .43, .47), rough=.22, coat=.4)
    add('Clock face', slab('Clock face', cw-.013, ch-.013, .0012, r=.006, bevel=.0004), 'Props', fr, F0 @ T((0, 0, -.0004)), e)
    dark = simple('Clock window', (.006, .006, .007), rough=.35)
    add('Clock window', slab('Clock window', .098, .052, .0010, r=.0025, bevel=.0003), 'Props', dark, F0 @ T((.004, .001, .0007)), e)
    card = simple('Flip card', (.014, .014, .016), rough=.55); ink = simple('Flip digits', (.86, .86, .84), rough=.6)
    for i, dg in enumerate(('10', '28')):
        cx = .004 + (-.0235 if i == 0 else .0235)
        for s in (-1, 1):
            add(f'Card {dg}{s}', slab('Card', .0445, .0222, .0008, r=.0022, bevel=.0002, seg=2), 'Props', card, F0 @ T((cx, .001+s*.01145, .0015)), e)
        text(f'Digits {dg}', dg, .0500, ink, e, F0 @ T((cx, .0012, .0024)) @ Matrix.Diagonal((.92, 1, 1, 1)), system_font(bold=True))
        add(f'Split {dg}', slab('Split', .0445, .0009, .0002, r=.0003, bevel=.00004, seg=1), 'Props', dark, F0 @ T((cx, .001, .00262)), e)
    for s in (-1, 1): add(f'Clock pip {s}', slab('Pip', .0036, .0036, .0008, r=.0008, bevel=.0002, seg=1), 'Props', dark, F0 @ T((-.0625, .004+s*.0036, .0007)), e)
    orange = simple('Orange button', (.62, .20, .035), rough=.4)
    add('Alarm button', slab('Alarm button', .026, .016, .0045, r=.005, bevel=.0014), 'Props', orange, T((-.045, -.006, ch/2-.0005)), e)
    add('Mode button', slab('Mode button', .012, .012, .0035, r=.005, bevel=.0012), 'Props', orange, T((.020, -.004, ch/2-.0005)), e)

    # ---- hardback book + photo booklet ----
    e = empty('Book', 'Props', pose('book')); bw, bd, bh = MATCH['objects']['book']['extra']; bh = max(bh, .021)
    for nm, z in (('Cover top', bh/2-.0024), ('Cover bottom', -bh/2)):
        add(nm, slab(nm, bw, bd, .0024, r=.0014, bevel=.0006), 'Props', slate, T((0, 0, z)), e)
    add('Pages', slab('Pages', bw-.006, bd-.008, bh-.0048, r=.0008, bevel=.0003), 'Props', paper, T((-.0005, 0, -bh/2+.0024)), e)
    spine = [(-bw/2+.001 - .0045*math.sin(math.pi*i/14), -bh/2 + bh*i/14) for i in range(15)]
    sv = [(x, y, z) for y in (-bd/2, bd/2) for x, z in spine]
    add('Spine', mesh('Spine', sv, [(i, i+1, i+16, i+15) for i in range(14)], 60), 'Props', slate, None, e).modifiers.new('Thick', 'SOLIDIFY').thickness = .0018
    add('Elastic', slab('Elastic', .0055, bd+.0012, bh+.0012, r=.0004, bevel=.0002, seg=1), 'Props', simple('Elastic band', (.022, .026, .034), rough=.7), T((bw/2-.017, 0, -bh/2-.0006)), e)
    e = empty('Booklet', 'Props', pose('booklet')); w2, d2, h2 = MATCH['objects']['booklet']['extra']
    add('Booklet pages', slab('Booklet pages', w2-.002, d2-.002, h2-.0012, r=.001, bevel=.0003), 'Props', paper, T((0, 0, -h2/2+.0004)), e)
    add('Booklet cover', slab('Booklet cover', w2, d2, .0008, r=.0012, bevel=.0002), 'Props', booklet_cover(), T((0, 0, h2/2-.0008)), e)
    add('Booklet back', slab('Booklet back', w2, d2, .0006, r=.0012, bevel=.0002), 'Props', slate, T((0, 0, -h2/2-.0002)), e)

    # ---- folding glasses case: navy outside, tan suede inside (panels traced from the reference) ----
    navy = simple('Navy leather', (.030, .038, .066), rough=.48, bump=.5, scale=260)
    tan = simple('Tan suede', (.50, .29, .17), rough=.85, noise=.15, scale=500); tan2 = simple('Tan suede dark', (.20, .115, .075), rough=.85)
    e = empty('Glasses case', 'Props', Matrix.Translation(ray(236, 155, 3.42))); inv = e.matrix_world.inverted()
    def panel(nm, pts, mat, t=.0022):
        me = mesh(nm, [inv @ ray(*p) for p in pts], [tuple(range(len(pts)))], 0)
        add(nm, me, 'Props', mat, None, e).modifiers.new('Thick', 'SOLIDIFY').thickness = t
    panel('Case front', [(218, 153.8, 3.42), (221.2, 162.8, 3.38), (238.4, 158.6, 3.38), (240.5, 153.2, 3.41)], navy)
    panel('Case lid', [(218, 153.8, 3.425), (240.5, 153.2, 3.415), (249.7, 147.6, 3.46), (228, 149.4, 3.48)], tan2)
    panel('Case side', [(238.6, 158.8, 3.378), (249.8, 147.4, 3.44), (255.2, 158.6, 3.40), (246.5, 158.2, 3.385)], tan)
    panel('Case floor', [(221.2, 163.2, 3.385), (238.6, 159, 3.383), (255.2, 158.8, 3.405), (236, 157, 3.47)], navy)
    add('Case snap', lathe('Case snap', [(0, .0012), (.0022, .0008), (.0026, 0)], 20), 'Props', alu, inv @ T(ray(236.6, 154.6, 3.39)) @ Rx(80), e)

    # ---- pen holder ----
    e = empty('Pen holder', 'Props', place(270, 160, 3.55, lean=-7, tilt=-6))
    add('Holder', lathe('Holder', [(0, 0), (.0305, 0), (.0320, .0012), (.0320, .0125), (.0310, .0135), (.0310, .0145), (.0335, .0155), (.0335, .0835), (.0328, .0845), (.0308, .0845), (.0302, .0835), (.0302, .006), (0, .006)]), 'Props', white, None, e)
    add('Ruler', slab('Ruler', .028, .180, .0022, r=.001, bevel=.0004), 'Props', white, T((-.0135, .012, .100)) @ Rx(-6, 'Y') @ Rx(90) @ T((0, 0, 0)), e)
    wd = simple('Pencil wood', (.50, .25, .12), rough=.55); bk = simple('Black pen', (.02, .02, .022), rough=.3); wp = simple('White pen', (.78, .77, .74), rough=.3)
    def stick(nm, x, y, lean, tilt, ln, r, body, cap, capl):
        M = T((x, y, .008)) @ Rx(lean, 'Y') @ Rx(-tilt)
        add(nm, lathe(nm, [(0, 0), (r, .001), (r, ln-capl)], 20), 'Props', body, M, e)
        add(nm+' cap', lathe(nm+' cap', [(r, ln-capl), (r*1.12, ln-capl+.0005), (r*1.12, ln-.003), (r*.6, ln), (0, ln)], 20), 'Props', cap, M, e)
    stick('Pen A', .008, -.006, 4, 6, .134, .0042, wp, bk, .030); stick('Pen B', .015, .006, 9, -2, .138, .0040, bk, wp, .022)
    stick('Pencil', .001, .010, 0, 8, .120, .0036, wd, bk, .012); stick('Pen C', -.004, -.012, -14, 2, .118, .0044, wp, wd, .028)
    ring = lambda a, b: [(a*math.cos(t*math.pi/8), 0, b*math.sin(t*math.pi/8)) for t in range(17)]
    for s in (-1, 1):
        M = T((-.030+s*.0085, -.006, .113+s*.004)) @ Rx(-22+s*8, 'Y')
        tube(f'Scissor loop {s}', ring(.0082, .0125), .0026, .0026, 'Props', orange if s < 0 else wd, e, M)
        add(f'Scissor blade {s}', slab('Blade', .0060, .095, .0014, r=.001, bevel=.0003), 'Props', alu, T((-.0185+s*.002, -.006, .060)) @ Rx(-13+s*3, 'Y') @ Rx(90), e)

    # ---- cactus pot ----
    e = empty('Cactus', 'Props', place(311.5, 170.5, 3.45, lean=9, tilt=-20, yaw=22))
    def sq_lathe(nm, prof, p=3.2, n=96):
        me = lathe(nm, prof, n)
        for q in me.vertices:
            r = math.hypot(q.co.x, q.co.y)
            if r > 1e-6:
                c, s = q.co.x/r, q.co.y/r; k = (abs(c)**p + abs(s)**p)**(-1/p); q.co.x *= k; q.co.y *= k
        me.update(); return me
    pink = simple('Blush ceramic', (.72, .53, .47), rough=.55, noise=.05, scale=300, bump=.15)
    soil = simple('Potting soil', (.055, .036, .024), rough=.95, noise=.5, scale=300, bump=1)
    add('Cactus pot', sq_lathe('Cactus pot', [(0, 0), (.021, 0), (.0245, .002), (.0275, .010), (.0375, .070), (.0385, .086), (.0378, .0875), (.0352, .0875), (.0345, .086), (.0325, .060), (0, .060)]), 'Props', pink, None, e)
    add('Cactus soil', sq_lathe('Cactus soil', [(0, .074), (.02, .0745), (.0335, .073)]), 'Props', soil, None, e)
    green = simple('Cactus skin', (.20, .29, .085), rough=.5, noise=.25, scale=120, trans=.12)
    spines = []
    for i, (cx, cy, h, r, ln, tl) in enumerate(((-.017, -.006, .078, .0085, -4, 0), (.003, .008, .105, .0100, 3, 4), (.019, -.004, .088, .0080, 9, -3), (.004, -.018, .046, .0075, 2, -8), (-.010, .016, .060, .0070, -8, 6))):
        prof = [(r*.75, 0), (r, h*.15), (r*1.04, h*.5), (r, h*.82)] + [(r*math.cos(t*math.pi/12), h*.82 + h*.0 + r*1.3*math.sin(t*math.pi/12)) for t in range(1, 6)] + [(0, h*.82+r*1.3)]
        M = T((cx, cy, .070)) @ Rx(ln, 'Y') @ Rx(-tl)
        add(f'Cactus {i}', lathe(f'Cactus {i}', prof, 96, ribs=9, amp=.10, angle=80), 'Props', green, M, e)
        for k in range(9):
            a = 2*math.pi*k/9
            for j in range(int(h/.0055)):
                z = .006 + j*.0055
                for _ in range(4):
                    b = a + rng.uniform(-.5, .5); p0 = Vector((r*1.13*math.cos(a), r*1.13*math.sin(a), z)); d = Vector((math.cos(b), math.sin(b), rng.uniform(-.5, .7))).normalized()*rng.uniform(.0025, .0045)
                    spines.append((M @ p0, M @ (p0 + d)))
    c = bpy.data.hair_curves.new('Spines'); c.add_curves([2]*len(spines))
    c.attributes['position'].data.foreach_set('vector', np.array([list(p) for s in spines for p in s], 'f').ravel())
    c.attributes.new('radius', 'FLOAT', 'POINT').data.foreach_set('value', np.tile([.00034, .00010], len(spines)).astype('f'))
    add('Cactus spines', c, 'Props', simple('Spines', (.86, .78, .42), rough=.5), None, e)

    # ---- monstera ----
    e = empty('Monstera', 'Props', place(479.5, 163, 3.45, lean=8, tilt=-12))
    add('Monstera pot', lathe('Monstera pot', [(0, 0), (.0335, 0), (.0355, .0018), (.0465, .084), (.0462, .0862), (.0440, .0868), (.0425, .0855), (.0400, .065), (0, .065)]), 'Props', simple('Matte pink-white ceramic', (.70, .585, .545), rough=.55, bump=.1, scale=200), None, e)
    me = lathe('Monstera soil', [(0, .0765), (.01, .0768), (.02, .0762), (.03, .0766), (.0418, .0752)], 80)
    for q in me.vertices: q.co.z += rng.uniform(-.0014, .0014)
    add('Monstera soil', me, 'Props', soil, None, e)
    peb = simple('Pale grit', (.55, .47, .38), rough=.8)
    for i in range(46):
        r, a = .036*math.sqrt(rng.random()), rng.uniform(0, 6.28); s = rng.uniform(.0014, .0034)
        add(f'Grit {i}', lathe('Grit', [(0, -s*.6), (s*.8, -s*.3), (s, .1*s), (s*.7, s*.5), (0, s*.7)], 8, angle=20), 'Props', peb, T((r*math.cos(a), r*math.sin(a), .0775)) @ Rx(rng.uniform(0, 90)), e)
    m, n, out = material('Monstera leaf')
    uv = n('Attribute', _set=dict(attribute_name='leaf')).outputs['Vector']; q = n('SeparateXYZ', Vector=uv)
    vein = n.math('LESS_THAN', q.outputs[1], .035)
    col = n.mix(n('TexNoise', Scale=90.0, Detail=4.0).outputs[0], (.28, .42, .040), (.46, .60, .080))
    col = n.mix(vein, col, (.34, .42, .13))
    b = n('BsdfPrincipled', Base_Color=col, Roughness=.34, Coat_Weight=.15); tl = n('BsdfTranslucent', Color=n.mix(.75, col, (.95, .95, .14)))
    n.t.links.new(n('MixShader', i0=.52, i1=b.outputs[0], i2=tl.outputs[0]).outputs[0], out.inputs[0]); leafmat = m
    def leaf(nm, size, notches=5, droop=.35, curl=.25):
        """Heart-shaped blade with deep side splits, stem at origin, tip along +Y."""
        V, Fc, A = [], [], []; nv, nq = 150, 14
        for s in (-1, 1):
            base = len(V)
            for i in range(nv+1):
                t = i/nv; half = .60*(math.sin(math.pi*t**.58)**.72)*(1-.12*t)
                cut = max(math.exp(-((t-(.24+.50*k/(notches-1)))/.013)**4) for k in range(notches))
                half *= 1 - .56*cut
                ang = math.radians(6 + 38*t)
                for j in range(nq+1):
                    u = j/nq; d = half*u
                    x, y = s*d*math.cos(ang), t + d*math.sin(ang) - .16*(1-t)**6*u
                    z = -droop*y*y*.5 - curl*x*x + .018*math.cos(t*9)*u
                    V.append((x*size, y*size, z*size)); A.append((t, u, 0))
            for i in range(nv):
                for j in range(nq):
                    a = base+i*(nq+1)+j; f = (a, a+1, a+nq+2, a+nq+1); Fc.append(f if s > 0 else f[::-1])
        me = mesh(nm, V, Fc, 0); me.shade_smooth(); at = me.attributes.new('leaf', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', np.array(A, 'f').ravel()); return me
    stem = simple('Monstera stem', (.12, .20, .045), rough=.45, trans=.1); root = ray(483, 139, 3.45)
    # (attach px, tip px, size, facing roll, depth at tip)
    for i, (ax, ay, tx, ty, size, roll, dz, nt) in enumerate((
            (493.5, 109, 501.5, 124.5, .064, 12, -.03, 4), (484, 97.5, 489.5, 109, .047, -18, .00, 3), (510.5, 133.5, 517.5, 153, .068, 16, -.04, 4),
            (505, 121, 516, 132, .050, 66, -.02, 3), (482.5, 113.5, 471, 118.5, .044, 58, .03, 3), (494.5, 100.5, 498, 107, .030, 48, .03, 3))):
        A = ray(ax, ay, 3.45+dz*.5); B = ray(tx, ty, 3.45+dz); y = (B-A).normalized(); view = (CAM-A).normalized()
        face = view*.62 + Vector((.80, .05, .45))*.62; zc = (face - y*face.dot(y)).normalized(); zc = Matrix.Rotation(math.radians(roll), 3, y) @ zc; xc = y.cross(zc)
        M = Matrix((xc, y, zc)).transposed().to_4x4(); M.translation = A
        o = add(f'Leaf {i}', leaf(f'Leaf {i}', size, nt), 'Props', leafmat, M)
        mid = root.lerp(A, .55) + Vector((-.008 if ax < 500 else -.022, 0, .016 if ax < 500 else .030))
        tube(f'Stem {i}', [root + Vector((rng.uniform(-.006, .006), rng.uniform(-.006, .006), -.012)), root.lerp(mid, .5) + Vector((0, 0, .006)), mid, A], .0019, .0011, 'Props', stem)

    # ---- travel cup ----
    e = empty('Cup', 'Props', place(535.5, 149.5, 3.70, lean=13, tilt=24) @ Matrix.Scale(3.70/3.40, 4))
    cream = simple('Cream cup', (.78, .69, .57), rough=.5, bump=.06, scale=250); taupe = simple('Taupe lid', (.43, .345, .30), rough=.45)
    add('Cup base', lathe('Cup base', [(0, .002), (.0235, .002), (.0255, 0), (.0280, .0010), (.0290, .004), (.0325, .0560)]), 'Props', simple('Cup base warm', (.80, .66, .50), rough=.5), None, e)
    add('Cup body', lathe('Cup body', [(.0325, .0560), (.0322, .0567), (.0330, .0575), (.0403, .1500), (.0403, .152)]), 'Props', cream, None, e)
    add('Cup sleeve', lathe('Cup sleeve', [(.0345, .0660), (.0352, .0664), (.0393, .1215), (.0386, .1220)]), 'Props', simple('Mauve sleeve', (.50, .43, .43), rough=.6), None, e)
    add('Cup lid', lathe('Cup lid', [(.0400, .1490), (.0440, .1492), (.0448, .1505), (.0448, .1570), (.0438, .1585), (.0425, .1590), (.0410, .1690), (.0395, .1705), (.0360, .1705), (.0350, .1680), (0, .1680)]), 'Props', taupe, None, e)

    # ---- glass bubbles ----
    g = glass()
    def bubble(nm, px, py, rpx, depth, shape=None, M=None):
        r = rpx*depth/F; me = bpy.data.meshes.new(nm); bm = bmesh.new()
        for k in (1.0, .986):
            res = bmesh.ops.create_uvsphere(bm, u_segments=128, v_segments=64, radius=r*k)
            if k < 1: bmesh.ops.reverse_faces(bm, faces=list({f for q in res['verts'] for f in q.link_faces}))
        for q in bm.verts:
            if shape: q.co = shape(q.co/r)*r
        bm.to_mesh(me); bm.free(); me.shade_smooth(); return add(nm, me, 'Glass', g, (M or T(ray(px, py, depth))))
    bubble('Bubble A', 413, 145.7, 14.6, 3.42); bubble('Bubble B', 309, 195, 14.2, 3.38); bubble('Bubble C', 607, 141.5, 7.0, 3.6); bubble('Bubble D', 519.5, 203, 14.5, 3.55)
    def wobble(p):
        k = 1 + .10*math.sin(2.1*p.x+.6)*math.cos(1.7*p.z) + .06*math.sin(3.3*p.z+1.1*p.y); return Vector((p.x*1.16*k, p.y*k, p.z*.86*k))
    bubble('Bubble big', 220.5, 143, 25, 3.62, wobble, T(ray(220.5, 143, 3.62)) @ Rx(48, 'Y'))
