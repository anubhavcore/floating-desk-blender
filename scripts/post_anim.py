"""Finish the animation: raw .npz frames -> graded PNGs -> MP4.   post_anim.py rawdir pngdir out.mp4 [--look glow|natural|plain]
Glitter is a small number of dust motes fixed in the 3-D world and drifting on the breeze, so they move correctly with the
camera, blur with distance and pass behind objects. No sparkle is attached to grass, which would flicker."""
import sys, os, glob, json, subprocess, numpy as np, cv2
from post import finish, stamp, disc, BGR, ROOT, cam
FPS, MOTES = 24, 46
TR = json.load(open(os.path.join(ROOT, 'assets', 'camera_track.json')))
def basis(q):
    w, x, y, z = q; return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
g = np.random.default_rng(8); P0 = np.c_[g.uniform(-2.2, 2.6, MOTES), g.uniform(1.1, 6.2, MOTES), .18+1.0*g.beta(1.5, 2.2, MOTES)]
SZ, EN, PH, WARM = .0011*g.lognormal(0, .4, MOTES), g.lognormal(-.35, .6, MOTES), g.uniform(0, 6.28, (MOTES, 3)), g.random(MOTES)
HIDE = {36, 45}            # specks that drift across the dark laptop screen and read as dead pixels
def motes(f, z):
    h, w = z.shape; s, k = w/1920, w/36*cam['lens']; t = f/FPS; c = TR[f-1]; R = basis(c['q']); out = np.zeros((h, w, 3), np.float32)
    P = P0 + np.c_[.055*t+.05*np.sin(.7*t+PH[:, 0]), .03*np.sin(.5*t+PH[:, 1]), .015*t+.035*np.sin(.9*t+PH[:, 2])]; q = (P-np.array(c['loc'])) @ R
    for i in range(MOTES):
        d = -q[i, 2]
        if d < .30 or i in HIDE: continue
        X, Y = w/2+k*q[i, 0]/d, h/2-k*q[i, 1]/d
        if not (-60*s < X < w+60*s and -60*s < Y < h+60*s): continue
        xi, yi = int(np.clip(X, 0, w-1)), int(np.clip(Y, 0, h-1)); vis = np.clip((z[yi, xi]-d)/.05, 0, 1)*np.clip((d-.30)/.35, 0, 1)
        if vis <= 0: continue
        coc = .5*(cam['lens']/1000/c['fstop'])*(cam['lens']/1000)*abs(d-c['focus'])/(d*c['focus'])/.036*w; size = SZ[i]/d*k; r = min(max(coc, size, .8*s), 46*s)
        e = EN[i]*(.25 if z[yi, xi] > 50 else 1)*(.75+.25*np.sin(2.1*t+PH[i, 0]*3))*vis; col = BGR(1, .72, .34)*(1-WARM[i])+BGR(1, .90, .74)*WARM[i]
        stamp(out, X, Y, disc(r), col*float(np.clip(1.1*e*(size/r)**1.25, .003, 1.4)))
    return out
def one(a):
    p, dst, look = a; f = int(os.path.basename(p)[2:6]); n = np.load(p); z = np.nan_to_num(n['z'].astype(np.float32), posinf=1e3)
    cv2.imwrite(dst, finish(n['rgb'], z, look, motes(f, z) if look == 'glow' else None, TR[f-1]['loc'][1], seed=f)); return f
if __name__ == '__main__':
    raw, png, mp4 = sys.argv[1:4]; look = sys.argv[sys.argv.index('--look')+1] if '--look' in sys.argv else 'glow'; os.makedirs(png, exist_ok=True); fs = sorted(glob.glob(raw+'/f_????.npz'))
    from multiprocessing import Pool                                     # CPU-only image work; Blender is not involved
    with Pool(4, initializer=cv2.setNumThreads, initargs=(2,)) as pool: pool.map(one, [(p, f'{png}/f_{i+1:04d}.png', look) for i, p in enumerate(fs)], chunksize=4)
    if mp4 != '-': subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{png}/f_%04d.png', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-movflags', '+faststart', mp4], check=True)
    print('finished', len(fs), 'frames', mp4)
