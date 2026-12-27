"""No-render checks: do objects pass through each other or the desk, and is the camera move smooth?"""
import bpy, json, os, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from motion import ITEMS, BUBBLES, KICK, END, ROOT
def run():
    S = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); O = bpy.data.objects; skip = ('Key', 'Legend', 'Grit', 'Digits', 'Cactus spines')
    parts = {n: [o for o in O[n].children_recursive if o.type == 'MESH' and not o.name.startswith(skip)] for n in ITEMS}; parts['Desk'] = [O['Desk top']]
    for b in BUBBLES: parts[b] = [O[b]]
    local = {}
    for n, obs in parts.items():
        local[n] = []
        for o in obs:
            me = o.evaluated_get(dg).to_mesh(); v = np.array([q.co for q in me.vertices]); local[n].append((o, np.c_[v, np.ones(len(v))], [tuple(p.vertices) for p in me.polygons]))
    hits = {}
    for f in list(range(KICK-2, 62, 2)) + [80, END]:
        S.frame_set(f); T = {}
        for n, L in local.items():
            if n in BUBBLES and O[n].scale.x < .05: continue
            V, F, b = [], [], 0
            for o, v, p in L: V += (v @ np.array(o.matrix_world).T)[:, :3].tolist(); F += [tuple(i+b for i in q) for q in p]; b += len(v)
            T[n] = BVHTree.FromPolygons(V, F)
        ns = list(T)
        for i, a in enumerate(ns):
            for c in ns[i+1:]:
                k = len(T[a].overlap(T[c]))
                if k: hits.setdefault((a, c), []).append((f, k))
    print('OVERLAPS', 'none' if not hits else ''); [print('  ', k, v) for k, v in hits.items()]
    t = json.load(open(os.path.join(ROOT, 'assets', 'camera_track.json'))); from motion import basis_np; F_ = 50/36; L = O['Laptop']; B = [Vector(v) for v in ((-.156, -.221, 0), (.156, -.221, 0))]; lid = O['Lid'].matrix_local
    pts = B + [lid @ Vector(v) for v in ((-.156, .221, 0), (.156, .221, 0))]; rows = []
    for f in range(1, END+1):
        S.frame_set(f); R = basis_np(t[f-1]['q']); q = (np.array([L.matrix_world @ p for p in pts])-np.array(t[f-1]['loc'])) @ R; rows.append(np.c_[.5+F_*q[:, 0]/-q[:, 2], .5-F_*16/9*q[:, 1]/-q[:, 2]])
    rows = np.array(rows); w = rows[:, :, 0].max(1)-rows[:, :, 0].min(1); g = 100*(w[1:]/w[:-1]-1); cy = rows[:, :, 1].mean(1); cx = rows[:, :, 0].mean(1)
    for f in (1, 6, 10, 14, 18, 22, 26, 30, 36, 44, 54, 66, 80, 100, 119): print('  f%-3d laptop width %2.0f%% of frame, grows %5.2f%%/frame, centre (%.2f, %.2f)' % (f, 100*w[f-1], g[min(f-1, len(g)-1)], cx[f-1], cy[f-1]))
    print('END corners inside frame:', bool(((rows[-1] > .02) & (rows[-1] < .98)).all()), np.round(rows[-1], 2).tolist(), '| always in frame:', bool(((rows > 0) & (rows < 1)).all()))
