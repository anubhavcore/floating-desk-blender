"""Larger sky for the moving camera: same look as sky.py, extended upward and sideways, projected from the still's camera."""
import numpy as np, cv2, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); X0, X1, Y0, Y1 = -800, 1536, -1300, 260; s = 1.75; W, H = int((X1-X0)*s), int((Y1-Y0)*s); rng = np.random.default_rng(4)
def fbm(sx, sy, oct=6):
    out = np.zeros((H, W), np.float32); a = 1; tot = 0
    for o in range(oct):
        g = rng.standard_normal((max(2, int((Y1-Y0)/sy*2**o))+2, max(2, int((X1-X0)/sx*2**o))+2)).astype(np.float32); out += a*cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC); tot += a*a; a *= .52
    return out/np.sqrt(tot)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)/s; yy += Y0; xx += X0
rows = [-1300, -600, -250, 0, 25, 50, 72, 90, 110, 260]; cols = np.array([[140, 160, 178], [152, 170, 184], [165, 180, 189], [176, 188, 192], [184, 192, 193], [196, 195, 189], [206, 196, 186], [208, 194, 184], [202, 190, 183], [190, 182, 178]], np.float32)
y2 = yy + 8*fbm(300, 160, 3); img = np.stack([np.interp(y2, rows, cols[:, c]) for c in range(3)], -1).astype(np.float32); up = np.clip((60-yy)/300, 0, 1)
v = np.clip(fbm(620, 210, 5)*.5+.35, 0, 1)*up + np.clip(fbm(230, 34)*.5+.05, 0, 1)*(1-up); img += v[..., None]*(1+1.6*up[..., None])*np.array([14, 10, 6], np.float32)
v = np.clip(fbm(180, 22)*.6-.22, 0, 1)*(1-up) + np.clip(fbm(480, 150, 5)*.5-.1, 0, 1)*up*.6; img -= v[..., None]*np.array([20, 15, 10], np.float32); n = fbm(46, 11); warp = 9*fbm(60, 24, 4)
for cx, cy, rx, ry, k in ((510, 42, 34, 9, 52), (396, 17, 20, 4, 40), (388, 34, 34, 4.5, 42), (443, 51, 18, 3.5, 48), (452, 41, 12, 2.5, 30), (90, 22, 60, 5, 12), (640, 26, 60, 5, 12), (215, 52, 40, 4, 9)):
    d = ((xx-cx+warp)/(rx*1.25))**2+((yy-cy+.05*(xx-cx)+.35*warp)/(ry*1.15))**2; m = np.clip(np.exp(-d*.9)*(.72+.95*n)-.12, 0, 1)*.85; img -= (m*k)[..., None]*np.array([1, .86, .72], np.float32)
img = cv2.GaussianBlur(np.clip(img, 0, 255), (0, 0), 1.6) + rng.normal(0, .5, (H, W, 1)); cv2.imwrite(os.path.join(ROOT, 'assets', 'sky_wide.png'), np.clip(img, 0, 255).astype(np.uint8)[..., ::-1]); print('wide sky', W, H)
