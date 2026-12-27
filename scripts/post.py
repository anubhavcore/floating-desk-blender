"""Finishing: linear .npy from shoot.py -> PNG.   post.py in.npy out.png [--look natural|glow|plain]
natural: tone curve, light grade, lens softness, grain - stays close to the reference.
glow:    natural + golden split-tone, bloom, warm haze, floating glitter and glints placed in 3-D using the depth pass."""
import sys, os, json, cv2, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cam = json.load(open(os.path.join(ROOT, 'assets', 'match.json')))['camera']; F = 736*cam['lens']/cam['sensor']; FOCUS, FSTOP = 3.70, 4.0
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s) if s < 25 else cv2.resize(cv2.GaussianBlur(cv2.resize(a, None, fx=.125, fy=.125, interpolation=cv2.INTER_AREA), (0, 0), s/8), a.shape[1::-1], interpolation=cv2.INTER_CUBIC)
lum = lambda a: (a @ np.array([.0722, .7152, .2126], np.float32))[..., None]          # arrays are BGR throughout
BGR = lambda r, g, b: np.array([b, g, r], np.float32)
def tone(x, k=.70): return np.where(x <= k, x, k + (1-k)*(1-np.exp(-(x-k)/(1-k))))     # smooth shoulder, no clipping
def srgb(x): return np.where(x <= .0031308, 12.92*x, 1.055*np.power(np.maximum(x, 1e-6), 1/2.4)-.055).astype(np.float32)

def stamp(img, x, y, k, col):
    """Add kernel k (h,w) centred at x,y."""
    h, w = k.shape; x0, y0 = int(round(x))-w//2, int(round(y))-h//2; H, W = img.shape[:2]
    a, b, c, d = max(x0, 0), max(y0, 0), min(x0+w, W), min(y0+h, H)
    if a < c and b < d: img[b:d, a:c] += k[b-y0:d-y0, a-x0:c-x0, None]*col
def disc(r):
    n = int(np.ceil(r))*2+5; yy, xx = np.mgrid[:n, :n]-n//2; d = np.hypot(xx, yy)
    return (np.clip(r+.7-d, 0, 1)*(.72+.28*np.clip(d/max(r, 1), 0, 1)**3)).astype(np.float32)
def star(r, thin, rot=0.):
    n = int(r)*2+3; yy, xx = np.mgrid[:n, :n]-n//2; c, s = np.cos(rot), np.sin(rot); u, v = xx*c+yy*s, -xx*s+yy*c
    ray = lambda p, q, L: np.exp(-np.abs(q)/thin)*np.clip(1-np.abs(p)/L, 0, 1)**2.6
    return (ray(u, v, r) + ray(v, u, r*.8) + 1.3*np.exp(-(xx**2+yy**2)/(2*(thin*1.7)**2))).astype(np.float32)

def glitter(x, z, s):
    """Light layer: drifting golden dust (3-D, occluded, defocused) + glints on real highlights."""
    h, w = x.shape[:2]; k = w/736; out = np.zeros_like(x); g = np.random.default_rng(21)
    gold, white = BGR(1.0, .70, .30), BGR(1.0, .90, .74)
    for _ in range(130):
        d = 1.15 + 4.6*g.random()**.8; px, py = g.uniform(-10, 746), 414*g.beta(2.0, 1.7)
        if py < 92 and g.random() < .93: continue
        X, Y = px*k, py*k; xi, yi = int(np.clip(X, 0, w-1)), int(np.clip(Y, 0, h-1))
        if z[yi, xi] < d: continue                                               # hidden behind something nearer
        coc = .5*(cam['lens']/1000/FSTOP)*(cam['lens']/1000)*abs(d-FOCUS)/(d*FOCUS)/(cam['sensor']/1000)*w
        r = max(coc, .55*s); size = .0013*g.lognormal(0, .45)/d*F*k; e = g.lognormal(0, .8)*(.55 + .75*px/736)     # brighter towards the sun
        col = gold + (white-gold)*g.random()
        if r < 1.8*s: stamp(out, X, Y, disc(max(size, .8*s)), col*min(1.5*e, 4))
        else: stamp(out, X, Y, disc(r), col*np.clip(.42*e*(size/r)**1.1, .010, .20))
        if r < 1.8*s and e > 2.6: stamp(out, X, Y, star(min(5+3.2*e, 17)*s, .62*s), white*.9)
    # glints: brightest local peaks on props and sunlit blade tips
    L = lum(x)[..., 0]; pk = L - blur(L, 2.5*s); c = max(4, int(6*s)); H, W = h//c*c, w//c*c
    B = pk[:H, :W].reshape(h//c, c, w//c, c).transpose(0, 2, 1, 3).reshape(h//c, w//c, -1); top, arg = B.max(-1), B.argmax(-1)
    gy, gx = np.nonzero((top > .16) & (np.arange(h//c)[:, None]*c > 80*k)); order = g.permutation(len(gx))[:0]
    for i in order:
        a = arg[gy[i], gx[i]]; X, Y = gx[i]*c+a % c, gy[i]*c+a//c; e = min(top[gy[i], gx[i]]*2.0, 1.3)*g.uniform(.4, 1.2)
        stamp(out, X, Y, star(g.uniform(4, 9)*s*(.6+e), .55*s, g.normal(0, .05)), white*e*.95)
    for px, py, r, e in ((417.6, 137.6, 15, .85), (243.5, 128, 12, .6)):   # just two soft glints, on bubbles
        stamp(out, px*k, py*k, star(r*s*2.0, .85*s, .06), white*e); stamp(out, px*k, py*k, disc(1.6*s), white*e)
    return out

def lens(y, s, vign, seed=1):
    h, w = y.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); u, v = (xx-w/2)/(w/2), (yy-h/2)/(w/2); r2 = u*u+v*v
    q = .010; f = (1+q*r2)/(1+q*1.316); y = cv2.remap(y, u*f*(w/2)+w/2, v*f*(w/2)+h/2, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    m = np.clip((r2-.45)/.8, 0, 1)[..., None]*.55; y = y*(1-m)+blur(y, 1.1*s)*m
    y = y*(1-vign*np.clip(r2/1.316, 0, 1)**1.4)[..., None]; g = np.random.default_rng(seed)
    n = g.normal(0, .8, (h, w, 1)).astype(np.float32) + g.normal(0, .3, (h, w, 3)).astype(np.float32)
    return y + cv2.GaussianBlur(n, (0, 0), .6)*(.0045+.006*(1-y.mean(-1, keepdims=True)))

def grade(y, contrast, sat, cool, warm):
    """Display-space grade: S-curve on luminance, split toning, green pulled away from acid yellow."""
    y = np.clip(y, 0, 1); L = lum(y); S = L + contrast*np.where(L < .40, L-.40, .22*(L-.40))*4*L*(1-L); y = y*(S/np.maximum(L, 1e-4)); L = S
    b, gr, r = y[..., :1], y[..., 1:2], y[..., 2:]; green = np.clip((gr-np.maximum(b, r*.92))*4.5, 0, 1)*np.clip(1.25-L*1.3, 0, 1)
    y = y*(1 + green*BGR(-.045, -.03, .34)); L = lum(y); y = L + (y-L)*(sat - .10*green)
    L = np.clip(L, 0, 1); return y + (1-L)**2.5*BGR(*cool) + L**1.5*BGR(*warm)

def main(src, dst, look='natural'):
    z = np.load(src[:-4]+'_z.npy').astype(np.float32) if look == 'glow' else None
    cv2.imwrite(dst, finish(np.load(src), z, look))

def finish(rgb, z, look='natural', light=None, cam_y=0., seed=1):
    """rgb linear RGB, z metres. light: optional glitter layer; cam_y: how far the camera has moved into the scene."""
    x = np.maximum(rgb.astype(np.float32)[..., ::-1], 0).copy(); h, w = x.shape[:2]; s = w/1920
    if look == 'plain': y = srgb(tone(x))
    else:
        hot = np.minimum(np.maximum(x-.72, 0), 2.5)
        if look == 'natural':
            x = x + .08*blur(hot, 6*s) + .04*blur(hot, 38*s); y = lens(grade(srgb(tone(x)), .34, 1.0, (-.004, .002, .010), (.012, .004, -.008)), s, .10, seed)
        else:
            x = x*1.07; z = cv2.medianBlur(z.astype(np.float32), 3); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); u, v = xx/w, yy/h
            G = glitter(x, z, s) if light is None else light
            sun = np.exp(-(((u-1.06)/.62)**2+((v-.10)/.55)**2)); far = np.clip((np.where(z > 50, 9, z+cam_y)-3.9)/4.2, 0, 1)
            haze = blur((far*(.035+.24*sun)).astype(np.float32), 3*s)[..., None]
            x = x*(1-.45*haze) + haze*BGR(1.0, .74, .44)                                              # sun-side golden air, behind the props
            hot = np.minimum(np.maximum(x-.60, 0), 2.5)*(1-.75*(z > 50))[..., None]                   # keep the sky from blooming
            x = x + .16*blur(hot, 5*s)*BGR(1, .95, .88) + .13*blur(hot, 20*s)*BGR(1, .88, .72) + .10*blur(hot, 70*s)*BGR(1, .80, .58)
            x = x + G + .70*blur(G, 3.5*s) + .80*blur(G, 13*s)*BGR(1, .85, .62)
            x = x + (sun**1.4*.085*(1-.75*min(cam_y/2.9, 1)))[..., None]*BGR(1, .72, .42)                                       # faint light leak from the sun side
            y = srgb(tone(x, .64)); soft = blur(y, 11*s); y = 1-(1-y)*(1-.13*np.clip(soft-.18, 0, 1))   # Orton softness
            y = lens(grade(y, .40, 1.10, (-.010, .004, .022), (.040, .012, -.030)), s, .17, seed)
    return (np.clip(y, 0, 1)*255+.5).astype(np.uint8)
if __name__ == '__main__': main(sys.argv[1], sys.argv[2], sys.argv[sys.argv.index('--look')+1] if '--look' in sys.argv else 'natural')
