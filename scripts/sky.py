"""Paints the background sky plate (camera only) from the reference's measured colours. Plain Python."""
import numpy as np, cv2, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W, H = 2560, 1440; rng = np.random.default_rng(4)
def fbm(w, h, sx, sy, oct=6):
    out = np.zeros((h, w), np.float32); a = 1; tot = 0
    for o in range(oct):
        gw, gh = max(2, int(w/sx*2**o)+2), max(2, int(h/sy*2**o)+2)
        out += a*cv2.resize(rng.standard_normal((gh, gw)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC); tot += a*a; a *= .52
    return out/np.sqrt(tot)
s = W/736; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)/s
rows = [0, 25, 50, 72, 90, 110, 414]
cols = np.array([[176, 188, 192], [184, 192, 193], [196, 195, 189], [206, 196, 186], [208, 194, 184], [202, 190, 183], [190, 182, 178]], np.float32)
y2 = yy + 5*fbm(W, H, 900, 500, 3)
img = np.stack([np.interp(y2, rows, cols[:, c]) for c in range(3)], -1).astype(np.float32)
img += (np.array([-9, -3, 3], np.float32)*np.clip((xx-300)/436, 0, 1)[..., None]*np.clip((60-yy)/60, 0, 1)[..., None])
veil = np.clip(fbm(W, H, 700, 90, 6)*.5+.1, 0, 1); img += veil[..., None]*np.array([9, 6, 3], np.float32)
shade = np.clip(fbm(W, H, 520, 60, 6)*.6-.25, 0, 1); img -= shade[..., None]*np.array([20, 15, 10], np.float32)
n = fbm(W, H, 90, 26, 6)
for cx, cy, rx, ry, k in ((510, 42, 34, 9, 52), (396, 17, 20, 4, 40), (388, 34, 34, 4.5, 42), (443, 51, 18, 3.5, 48), (452, 41, 12, 2.5, 30), (90, 22, 60, 5, 12), (640, 26, 60, 5, 12), (215, 52, 40, 4, 9), (310, 95, 45, 3, 14)):
    d = ((xx-cx)/rx)**2+((yy-cy+.05*(xx-cx))/ry)**2; m = np.clip(np.exp(-d*1.1)*(1.15+.75*n)-.22, 0, 1); img -= (m*k)[..., None]*np.array([1, .86, .72], np.float32)
img = cv2.GaussianBlur(np.clip(img, 0, 255), (0, 0), 2.2) + rng.normal(0, .6, (H, W, 1))
cv2.imwrite(os.path.join(ROOT, 'assets', 'sky_plate.png'), np.clip(img, 0, 255).astype(np.uint8)[..., ::-1]); print('sky ok')
