"""Solve object poses from pixel measurements in prompts/reference.jpg (736x414).
Writes assets/match.json: camera + a 4x4 world matrix and fitted size per hero object."""
import json, os, numpy as np
from lm import rodrigues, euler_xyz, to_euler, rotvec, solve
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
W, H, LENS, SENSOR = 736, 414, 50.0, 36.0
F = W * LENS / SENSOR
PITCH = np.radians(15.5); CAM = np.array([0, 0, 1.26])
# camera basis in world: looks +Y, tilted down by PITCH
right = np.array([1.0, 0, 0]); fwd = np.array([0, np.cos(PITCH), -np.sin(PITCH)]); up = np.cross(right, fwd)
def proj(P):
    d = P - CAM; z = d @ fwd
    return np.stack([W/2 + F*(d @ right)/z, H/2 - F*(d @ up)/z], -1)
def ray(px, py, depth):
    return CAM + depth*(fwd + right*(px-W/2)/F - up*(py-H/2)/F)
def fit(model, n_extra, extra0, prior, pts2, depth, rot0, name):
    """model(extra)->Nx3 local points; prior pulls sizes to real-world dimensions."""
    pts2 = np.array(pts2, float); c = pts2.mean(0); best = None
    for r0 in rot0:
        x0 = np.concatenate([ray(*c, depth), rotvec(euler_xyz(r0)), extra0])
        def res(x):
            P = model(x[6:]) @ rodrigues(x[3:6]).T + x[:3]
            return np.concatenate([(proj(P)-pts2).ravel(), (x[6:]-extra0)*prior, [((x[:3]-CAM)@fwd-depth)*15]])
        s = solve(res, x0)
        if best is None or s[1] < best[1]: best = s
    x = best[0]; M = np.eye(4); M[:3,:3] = rodrigues(x[3:6]); M[:3,3] = x[:3]
    P = model(x[6:]) @ M[:3,:3].T + x[:3]
    err = np.linalg.norm(proj(P)-pts2, axis=1)
    print(f"{name:7s} err px mean {err.mean():.2f} max {err.max():.2f} loc {np.round(x[:3],3)} eul {np.round(to_euler(M[:3,:3]),1)} extra {np.round(x[6:],3)}")
    return dict(matrix=M.tolist(), extra=x[6:].tolist())
out = dict(camera=dict(loc=CAM.tolist(), pitch_deg=15.5, lens=LENS, sensor=SENSOR), objects={})
rots = [(a,b,c) for a in (-30,0,30,60) for b in (-30,0,30) for c in (-40,0,40)]
# laptop: origin at hinge centre, base extends to -Y, lid opens by angle a (deg/100)
def laptop(e):
    w, d, a = .312, .221, e[0]*100*np.pi/180
    lid = lambda s: [s*w/2, -d*np.cos(a), d*np.sin(a)]
    return np.array([lid(-1), lid(1), [-w/2,0,0], [w/2,0,0], [-w/2,-d,0], [w/2,-d,0]])
out['objects']['laptop'] = fit(laptop, 1, np.array([1.1]), 2, [(316.6,57),(403.6,37),(333,115),(418,95.5),(327,148),(417,129.6)], 3.45, rots, 'laptop')
def box(e):  # front(-Y) TL TR BR BL, then right-back top, right-back bottom
    w,d,h = e
    return np.array([[-w/2,-d/2,h/2],[w/2,-d/2,h/2],[w/2,-d/2,-h/2],[-w/2,-d/2,-h/2],[w/2,d/2,h/2],[w/2,d/2,-h/2]])
out['objects']['clock'] = fit(box, 3, np.array([.17,.08,.09]), 60, [(460,189),(508,179.3),(511,207.6),(465.8,212.5),(513.3,176.5),(519,201.7)], 3.4, rots, 'clock')
def book(e):  # top cover BL BR TR TL, bottom BL BR, bottom TR
    w,d,h = e
    return np.array([[-w/2,-d/2,h/2],[w/2,-d/2,h/2],[w/2,d/2,h/2],[-w/2,d/2,h/2],[-w/2,-d/2,-h/2],[w/2,-d/2,-h/2],[w/2,d/2,-h/2]])
out['objects']['book'] = fit(book, 3, np.array([.13,.19,.018]), 60, [(229,192.4),(261,194),(278.4,178),(249,176.6),(229.6,197),(261,199),(279.4,182.4)], 3.5, rots, 'book')
def booklet(e):  # top BL BR TR TL, bottom BL BR
    w,d,h = e
    return np.array([[-w/2,-d/2,h/2],[w/2,-d/2,h/2],[w/2,d/2,h/2],[-w/2,d/2,h/2],[-w/2,-d/2,-h/2],[w/2,-d/2,-h/2]])
out['objects']['booklet'] = fit(booklet, 3, np.array([.11,.12,.007]), 60, [(224,181),(254,179),(236,167),(210,168),(224,183),(254,181.5)], 3.55, rots, 'booklet')
def board(e):  # top: front-left, back-left, point along front, point along back
    w,a,b = e
    return np.array([[0,0,0],[0,w,0],[a,0,0],[b,w,0]])
out['objects']['board'] = fit(board, 3, np.array([.44,.85,1.0]), 1, [(153,217.5),(198,185),(380,241),(480,212)], 3.6, [(0,0,-20),(0,0,0)], 'board')
json.dump(out, open(os.path.join(ROOT,'assets','match.json'),'w'), indent=1)
