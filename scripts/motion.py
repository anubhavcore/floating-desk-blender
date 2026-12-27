"""All animation: desk kick, objects jumping to their floating poses, bubbles, camera push. Keys are written into Blender.
Curves come from the ae-motion-graphs library: springs for physical objects, cubic-bezier for the camera."""
from common import *
from mathutils import Quaternion
FPS, END, START, KICK = 24, 120, 5, 18      # camera leaves first (5), desk kicks at 18, laptop is in the air at 20
CAM_CURVE = (.10, 0, .10, 1)                # "Fast start, long smooth settle"
D1 = 1.13                                   # final distance in metres: whole laptop in frame, screen and keyboard

def bez(t, c=CAM_CURVE):
    """CSS-style cubic-bezier(x1, y1, x2, y2) evaluated at time t."""
    t = min(max(t, 0), 1); x1, y1, x2, y2 = c; lo, hi = 0., 1.
    for _ in range(40):
        s = (lo+hi)/2; x = 3*(1-s)**2*s*x1 + 3*(1-s)*s*s*x2 + s**3
        lo, hi = (s, hi) if x < t else (lo, s)
    return 3*(1-s)**2*s*y1 + 3*(1-s)*s*s*y2 + s**3
def push(f):
    """0 -> 1 camera progress: quick at the start, then a long glide."""
    return bez((f-START)/(END-4-START))
def spring(t, w, z, v0=0.):
    """0 -> 1 underdamped spring with launch velocity v0 (per second)."""
    if t <= 0: return 0.
    wd = w*math.sqrt(1-z*z); return 1 - math.exp(-z*w*t)*(math.cos(wd*t) + (z*w-v0)/wd*math.sin(wd*t))
def desk_offset(f):
    """Anticipation dip, kick, ring-down (metres)."""
    if f < 11: return 0.
    if f < KICK-1: return -.010*bez((f-11)/(KICK-12), (.65, 0, .35, 1))
    t = (f-(KICK-1))/FPS; return -.010*math.exp(-7*t)*math.cos(2*math.pi*4.2*t) if t > 0 else -.010

# name: (u, v, yaw, bottom offset) on the desk | delay frames, spring w, damping | tumble axis, degrees | hover mm, deg, period s
ITEMS = {
    'Laptop':       ((.735, .335, 0, .0125),  2, 5.6, .66, (1, 0, 0),   9,  3.0, .45, 4.6),
    'Clock':        ((1.02, .150, 7, .0436),  3, 6.4, .56, (0, 1, .4), -22, 6, 1.6, 3.4),
    'Book':         ((.165, .200, 8, .0105),  1, 6.2, .60, (1, .3, 0),  20, 5, 1.5, 3.9),
    'Booklet':      ((.172, .205, 2, .0255),  0, 6.8, .52, (.4, 1, 0), -34, 6, 2.4, 3.1),
    'Glasses case': ((.325, .140, 0, 0),      1, 7.4, .50, (1, .2, .3), 40, 6, 2.4, 2.9),
    'Pen holder':   ((.415, .320, 0, 0),      3, 6.6, .56, (.3, 1, 0),  14, 6, 1.6, 3.6),
    'Cactus':       ((.520, .215, 14, 0),     4, 6.0, .60, (.2, 1, 0), -13, 5, 1.4, 4.1),
    'Monstera':     ((1.005, .335, 0, 0),     5, 5.8, .60, (1, .5, 0),  11, 5, 1.5, 4.3),
    'Cup':          ((1.170, .270, 0, 0),     6, 7.0, .54, (.4, 1, 0),  26, 7, 2.0, 3.2),
}
# delay, spring w, push away from camera along its own sight line (same place on screen, but clear of its neighbours)
BUBBLES = {'Bubble big': (15, 3.8, 1.055), 'Bubble B': (11, 4.0, 1), 'Bubble A': (13, 3.7, 1.075), 'Bubble D': (12, 4.2, 1.02), 'Bubble C': (17, 3.4, 1)}
NUDGE = {'Book': (0, 0, -.011), 'Booklet': (-.004, .006, .013)}      # opens the gap between the two books so they never touch
PHASE = {'Booklet': ('Book', 2)}                                     # floats in step with the book

def rest_pose(name, o, D):
    u, v, yaw, z = ITEMS[name][0]; M = D @ Matrix.Translation((u, v, z)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z')
    if name == 'Glasses case':                                  # its panels were traced in place, so lay the floor panel flat first
        q = [Vector(p.co) for c in o.children if c.name.startswith('Case floor') for p in c.data.vertices]
        n = (q[1]-q[0]).cross(q[2]-q[0]).normalized(); n = n if n.z > 0 else -n; R = n.rotation_difference(Vector((0, 0, 1))).to_matrix().to_4x4()
        low = min((R @ c.matrix_basis @ Vector(p.co)).z for c in o.children for p in c.data.vertices); M = M @ Matrix.Translation((0, 0, -low+.0015)) @ R
    return M

def rot_scaled(q0, q1, s):
    """Slerp that may run past 1, so rotations overshoot too."""
    d = q0.rotation_difference(q1); ax, an = d.to_axis_angle(); an = an-2*math.pi if an > math.pi else an
    return Quaternion(ax, an*s) @ q0

def key(o, f, *paths):
    for p in paths: o.keyframe_insert(p, frame=f)

def objects():
    S = bpy.context.scene; bpy.context.view_layer.update(); O = bpy.data.objects; D = O['Desk'].matrix_world.copy(); desk0 = O['Desk'].location.copy()
    mon = O['Monstera']; loose = [o for o in O if o.name.startswith(('Leaf ', 'Stem '))]
    for o in loose: o.parent = mon; o.matrix_parent_inverse = mon.matrix_world.inverted()
    for f in range(1, END+1): O['Desk'].location = desk0 + Vector((0, 0, desk_offset(f))); key(O['Desk'], f, 'location')
    for k, (name, (_, delay, w, z, axis, amp, hmm, hdeg, per)) in enumerate(ITEMS.items()):
        o = O[name]; A = rest_pose(name, o, D); B = o.matrix_world.copy(); p0, p1 = A.translation, B.translation + Vector(NUDGE.get(name, (0, 0, 0))); q0, q1 = A.to_quaternion(), B.to_quaternion(); q1 = q1 if q0.dot(q1) > 0 else -q1
        o.rotation_mode = 'QUATERNION'; ax = Vector(axis).normalized(); ph = k*1.9; prev = None
        if name in PHASE: ph = PHASE[name][1]*1.9; hmm, hdeg, per = ITEMS[PHASE[name][0]][6:]
        for f in range(1, END+1):
            t = (f-KICK-delay)/FPS
            sz = spring(t, w, z, 3.6); sx = spring(t-2/FPS, w*.86, min(z+.12, .9)); sr = spring(t-1/FPS, w*.90, z+.04)          # separate axes, offset 1-2 frames
            fade = bez((t-.35)/1.1, (.65, 0, .35, 1)) if t > 0 else 0; T = f/FPS
            bob = Vector((.45*math.sin(2*math.pi*T/(per*1.37)+ph), .35*math.sin(2*math.pi*T/(per*1.21)+2*ph), math.sin(2*math.pi*T/per+ph)))*hmm/1000*fade
            p = Vector((p0.x+(p1.x-p0.x)*sx, p0.y+(p1.y-p0.y)*sx, p0.z+(p1.z-p0.z)*sz)) + bob; p.z += desk_offset(f)*max(0, 1-sz*8)
            tum = math.radians(amp)*math.exp(-2.6*t)*math.sin(2*math.pi*.95*t) if t > 0 else 0
            q = Quaternion(ax, tum) @ rot_scaled(q0, q1, sr) @ Quaternion((.6, .5, .6), math.radians(hdeg)*fade*math.sin(2*math.pi*T/(per*1.13)+ph+1))
            if prev and prev.dot(q) < 0: q = -q
            prev = q.copy(); o.location, o.rotation_quaternion = p, q; key(o, f, 'location', 'rotation_quaternion')
    # leaves whip and settle, pens hop inside the holder
    for i, o in enumerate(x for x in loose if x.name.startswith('Leaf')):
        for f in range(1, END+1):
            t = (f-KICK-ITEMS['Monstera'][1]-1)/FPS; a = -20*math.exp(-2.7*t)*math.sin(2*math.pi*(1.5+.13*i)*t) if t > 0 else 0
            b = 2.2*math.sin(2*math.pi*f/FPS/(1.9+.23*i)+i*1.3); o.delta_rotation_euler = (math.radians(a+b), math.radians(.6*b), 0); key(o, f, 'delta_rotation_euler')
    for o in O['Pen holder'].children:
        if o.name.startswith('Holder'): continue
        g = 'Scissor' if o.name.startswith('Scissor') else o.name.replace(' cap', ''); i = sum(map(ord, g)) % 7
        for f in range(1, END+1):
            t = (f-KICK-ITEMS['Pen holder'][1]-3-i*.4)/FPS; tau = .20+.015*i; o.delta_location = (0, 0, (.010+.0025*i)*(t/tau)*math.exp(1-t/tau) if t > 0 else 0); key(o, f, 'delta_location')
    for k, (name, (delay, w, away)) in enumerate(BUBBLES.items()):
        o = O[name]; p1 = CAM + (o.location-CAM)*away; p0 = Vector((p1.x*.92, p1.y+.10, .30))
        for f in range(1, END+1):
            t = (f-KICK-delay)/FPS; s = spring(t, w, .72); g = spring(t, w*1.9, .50); wob = .10*math.exp(-2.2*t)*math.sin(2*math.pi*2.1*t) if t > 0 else 0; T = f/FPS
            o.location = p0.lerp(p1, s) + Vector((.007*math.sin(T*1.3+k), 0, .010*math.sin(T*1.7+k*2)))*min(max(s, 0), 1); o.scale = Vector((1+wob, 1+wob, 1-1.6*wob))*max(g*away, .0005); key(o, f, 'location', 'scale')

def camera(cam):
    """Fast push that settles on the whole laptop. The aim follows a smoothed copy of the laptop, so the jump never jerks the frame."""
    O = bpy.data.objects; S = bpy.context.scene; lap = O['Laptop']; aim_local = lap_lid() @ Vector((0, .048, 0))       # just above the hinge: screen and keys balance
    raw = []
    wind = [m for o in O for m in o.modifiers if m.name == 'Wind']                    # the camera only needs the laptop, so skip the grass here
    for m in wind: m.show_viewport = False
    for f in range(1, END+1): S.frame_set(f); raw.append(np.array(lap.matrix_world @ aim_local))
    for m in wind: m.show_viewport = True
    raw = np.array(raw); k = np.exp(-.5*(np.arange(-18, 19)/6.5)**2); k /= k.sum(); pad = np.concatenate([np.repeat(raw[:1], 18, 0), raw, np.repeat(raw[-1:], 18, 0)])
    aim = np.stack([np.convolve(pad[:, c], k, 'valid') for c in range(3)], 1)
    final = pose('laptop'); Sx = final @ lap_lid(); T = final @ aim_local; n = (Sx.to_3x3() @ Vector((0, 0, 1))).normalized(); upv = (Sx.to_3x3() @ Vector((0, 1, 0))).normalized()
    look = lambda d, u: Matrix((d.cross(u).normalized(), d.cross(u).normalized().cross(d), -d)).transposed().to_quaternion()
    q0 = Euler((math.radians(90)-PITCH, 0, 0)).to_quaternion(); Z = Vector((0, 0, 1)); o0 = (CAM-T).normalized(); d0 = (CAM-T).length
    n1 = o0.lerp(n, .30).normalized()                                                                        # stay a little above, so the keyboard shows
    r0 = look((Vector(aim[0])-CAM).normalized(), Z).inverted() @ q0; full = look(-n1, Z).inverted() @ look(-n1, upv); r1 = Quaternion().slerp(full, .62)
    track = []; cam.rotation_mode = 'QUATERNION'; cd = cam.data; prev = None
    for f in range(1, END+1):
        e, a, g = push(f), bez((f-START)/(END-8-START), (.22, 0, .20, 1)), bez((f-START-2)/(END-4-START), (.16, 0, .14, 1)); s = f/FPS     # push, framing and arc slightly offset
        d = d0*(D1/d0)**e*math.exp(-.050*(f-END)/END); o = o0.slerp(n1, g)
        sway = Vector((math.sin(s*1.1)+.5*math.sin(s*2.3+1), 0, .7*math.sin(s*.9+2)+.4*math.sin(s*2.1)))*.0010*d
        c = T + o*d + sway; A = Vector(aim[f-1]); q = look((A-c).normalized(), Z) @ r0.slerp(r1, a); q = q if prev is None or prev.dot(q) > 0 else -q; prev = q.copy()
        cam.location, cam.rotation_quaternion = c, q; dep = (A-c).dot(q @ Vector((0, 0, -1))); start = (Vector(aim[0])-CAM).dot(FWD)
        cd.dof.focus_distance = dep*(3.55/start)**(1-e); cd.dof.aperture_fstop = 4.0+.8*e; key(cam, f, 'location', 'rotation_quaternion'); cd.dof.keyframe_insert('focus_distance', frame=f); cd.dof.keyframe_insert('aperture_fstop', frame=f)
        track.append(dict(loc=list(c), q=list(q), focus=cd.dof.focus_distance, fstop=cd.dof.aperture_fstop))
    json.dump(track, open(os.path.join(ROOT, 'assets', 'camera_track.json'), 'w')); return track
def basis_np(q): return np.array(Quaternion(q).to_matrix())
def lap_lid(): return bpy.data.objects['Lid'].matrix_local.copy()

def apply(cam):
    S = bpy.context.scene; S.render.fps = FPS; S.frame_start, S.frame_end = 1, END; objects(); camera(cam)
