"""Vertical comparison cut (1080x1920): final render on top, mesh preview below, always the same moment of the same shot.
Pass 1 plays the shot clean. Pass 2 replays it while sweeps build the top half: wireframe > clay > plain colours > final. Then it holds.
compare_cut.py crops | video out.mp4 | still T out.png"""
import sys, os, json, math, subprocess, numpy as np, cv2
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from post import tone, srgb, ROOT
C = os.path.join(ROOT, 'renders', 'compare'); FIN = os.path.join(ROOT, 'renders', 'final_png'); CROPS = os.path.join(C, 'crops'); FPS, W, H = 24, 1080, 960
FONT = os.environ.get('LABEL_FONT', '')        # make.py points this at the Inter font that ships with Blender
LOOP, WIPE, HOLD = 110, 18, 30                                   # pass 2 starts at timeline frame 110 behind an 18-frame wipe
SW = dict(clay=(39, 55), flat=(61, 77), final=(83, 99))          # shot frames where each sweep starts and ends
TOTAL = LOOP - 1 + 120 + HOLD
def bez(t, x1=.65, x2=.35):
    t = min(max(t, 0), 1); lo, hi = 0., 1.
    for _ in range(30):
        s = (lo+hi)/2; x = 3*(1-s)**2*s*x1 + 3*(1-s)*s*s*x2 + s**3; lo, hi = (s, hi) if x < t else (lo, s)
    return 3*(1-s)*s*s + s**3
def lens(y):          # same barrel distortion the final got, so every layer registers
    h, w = y.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); u, v = (xx-w/2)/(w/2), (yy-h/2)/(w/2); r2 = u*u+v*v; f = (1+.010*r2)/(1+.010*1.316)
    return cv2.remap(y, u*f*(w/2)+w/2, v*f*(w/2)+h/2, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
def crop(a):
    kind, f = a; dst = f'{CROPS}/{kind}_{f:04d}.png'
    if os.path.exists(dst): return
    if kind == 'final': y = cv2.imread(f'{FIN}/f_{f:04d}.png')
    else:
        x = np.maximum(np.load(f'{C}/{kind}/f_{f:04d}.npz')['rgb'].astype(np.float32)[..., ::-1], 0).copy(); y = (np.clip(lens(srgb(x if kind == 'wire' else tone(x))), 0, 1)*255+.5).astype(np.uint8)
    x0 = round(.495*1920-607.5); cv2.imwrite(dst, cv2.resize(y[:, x0:x0+1215], (W, H), interpolation=cv2.INTER_AREA))
def crops():
    os.makedirs(CROPS, exist_ok=True); jobs = [('final', f) for f in range(1, 121)] + [('mesh', f) for f in range(1, 121)] + [('wire', f) for f in range(1, 56)] + [('clay', f) for f in range(39, 78)] + [('flat', f) for f in range(61, 100)]
    with Pool(4) as p: p.map(crop, jobs, chunksize=8)
    print('crops', len(os.listdir(CROPS)))
TR = json.load(open(os.path.join(ROOT, 'assets', 'camera_track.json'))); AIM = np.array([.027, 3.545, .69]); DIST = [np.linalg.norm(np.array(t['loc'])-AIM) for t in TR]
def layer(kind, f):
    """Frame f of the shot. Past 120 the last second plays backwards so grass and hover stay alive, rescaled so the camera keeps easing in."""
    if f <= 120: return cv2.imread(f'{CROPS}/{kind}_{f:04d}.png').astype(np.float32)
    k = f-120; g = 120-k; y = cv2.imread(f'{CROPS}/{kind}_{g:04d}.png').astype(np.float32); s = DIST[g-1]/DIST[119]*(1+.0004*k)
    return cv2.warpAffine(y, np.float32([[s, 0, (1-s)*.49*W], [0, s, (1-s)*.47*H]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
XX = np.arange(W, dtype=np.float32)[None, :, None]
def sweep(old, new, t, line=True):
    """New layer enters from the left. line: bright scan line; otherwise a soft edge."""
    x = -90 + (W+180)*bez(t); m = np.clip((x-XX)/(1.5 if line else 46)+.5, 0, 1); y = new*m + old*(1-m)
    if line:
        d = np.abs(XX-x); glow = 255*np.exp(-(d/1.7)**2) + 105*np.exp(-d/9) + 38*np.exp(-d/46); y = y + glow*np.array([.80, .93, 1.0], np.float32)
    return y
def label(text):
    s = 3; a, b = ImageFont.truetype(FONT, 32*s), ImageFont.truetype(FONT, 26*s); 
    for f_, v_ in ((a, 'SemiBold'), (b, 'Medium')):
        try: f_.set_variation_by_name(v_)
        except OSError: pass                                      # not a variable font
    T = 'Claude Opus 5.6 + Blender'
    wa, wb = a.getlength(T), b.getlength(text); pad, logo, gap = 28*s, 40*s, 17*s; w = int(pad+logo+gap+wa+24*s+24*s+wb+pad); h = 68*s; m = 24*s
    im = Image.new('RGBA', (w+2*m, h+2*m)); sh = Image.new('RGBA', im.size); ImageDraw.Draw(sh).rounded_rectangle((m, m+4*s, m+w, m+h+4*s), 14*s, fill=(0, 0, 0, 120)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8*s)))
    d = ImageDraw.Draw(im); d.rounded_rectangle((m, m, m+w, m+h), 14*s, fill=(33, 31, 29, 240), outline=(150, 98, 70, 255), width=round(1.4*s)); cx, cy = m+pad+logo/2, m+h/2
    for i in range(12):                                            # orange burst
        t = 2*math.pi*i/12+.13; r = logo/2*(1 if i % 2 == 0 else .90); c, n = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t)); w0, w1 = 1.3*s, 2.1*s
        d.polygon([(cx+n[0]*w0, cy+n[1]*w0), (cx+c[0]*r+n[0]*w1, cy+c[1]*r+n[1]*w1), (cx+c[0]*r-n[0]*w1, cy+c[1]*r-n[1]*w1), (cx-n[0]*w0, cy-n[1]*w0)], fill=(222, 115, 86, 255))
    x = m+pad+logo+gap; d.text((x, cy), T, font=a, fill=(247, 245, 241, 255), anchor='lm'); x += wa+24*s; d.line((x, cy-17*s, x, cy+17*s), fill=(105, 96, 88, 255), width=round(1.3*s)); d.text((x+24*s, cy), text, font=b, fill=(231, 196, 143, 255), anchor='lm')
    im = im.resize((im.width//s, im.height//s), Image.LANCZOS); return np.array(im).astype(np.float32)[..., [2, 1, 0, 3]]
LAB = None
def put(y, lab, top):
    h, w = lab.shape[:2]; x0 = (W-w)//2; y0 = top; a = lab[..., 3:]/255; y[y0:y0+h, x0:x0+w] = y[y0:y0+h, x0:x0+w]*(1-a)+lab[..., :3]*a
def frame(T):
    global LAB
    if LAB is None: LAB = (label('Final Render'), label('Mesh Preview'))
    f = T-LOOP+1
    if f < 1: top, bot = layer('final', T), layer('mesh', T)
    else:
        if f < SW['clay'][1]: top = layer('wire', f)
        elif f < SW['flat'][1]: top = layer('clay', f)
        elif f < SW['final'][1]: top = layer('flat', f)
        else: top = layer('final', f)
        for k, (a, b) in SW.items():
            if a <= f < b: top = sweep(top, layer(k, f), (f-a+.5)/(b-a), line=k == 'final')
        bot = layer('mesh', f)
        if f <= WIPE: t = (f-.5)/WIPE; top = sweep(layer('final', T), top, t); bot = sweep(layer('mesh', T), bot, t, line=False)
    y = np.vstack([top, bot]); y[H-1:H+1] = np.array([70, 84, 96], np.float32); put(y, LAB[0], 0); put(y, LAB[1], H); return np.clip(y+.5, 0, 255).astype(np.uint8)
if __name__ == '__main__':
    if sys.argv[1] == 'crops': crops()
    elif sys.argv[1] == 'still': cv2.imwrite(sys.argv[3], frame(int(sys.argv[2])))
    else:
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{2*H}', '-r', str(FPS), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15',
                              '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', sys.argv[2]], stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for y in pool.imap(frame, range(1, TOTAL+1), chunksize=4): p.stdin.write(y.tobytes())
        p.stdin.close(); assert p.wait() == 0; print('video', TOTAL, 'frames', round(TOTAL/FPS, 2), 's')
