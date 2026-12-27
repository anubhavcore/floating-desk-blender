"""Soft sound design for the two finished videos, timed from motion.py's frames.   sound_mix.py comparison|final
Every source is a CC0 recording in assets/sfx (see CREDITS.md). Nothing bright: each touch is low-passed and its attack rounded.
Story: meadow + home chord -> muffled 'inside the computer' during the wireframe -> opens stage by stage -> home when the final sweeps in."""
import os, sys, math, json, subprocess, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SFX = os.path.join(ROOT, 'assets', 'sfx'); SR, FPS = 48000, 24; rng = np.random.default_rng(3); BED = 21.0
db = lambda x: 10**(x/20); at = lambda f: (f-1)/FPS
def load(name, start=0., dur=None):
    a = ['ffmpeg', '-v', 'error', '-ss', str(start)] + (['-t', str(dur)] if dur else []) + ['-i', f'{SFX}/{name}.mp3', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-']; return np.frombuffer(subprocess.run(a, capture_output=True, check=True).stdout, 'f4').reshape(-1, 2).astype(float).copy()
def filt(x, lp=None, hp=None, order=2):
    """Zero-phase, gentle-slope filter."""
    n = len(x); X = np.fft.rfft(x, n+SR//2, axis=0); f = np.fft.rfftfreq(n+SR//2, 1/SR)[:, None]; g = np.ones_like(f)
    if lp: g = g/np.sqrt(1+(f/lp)**(2*order))
    if hp: g = g*np.sqrt((f/hp)**(2*order)/(1+(f/hp)**(2*order)))
    return np.fft.irfft(X*g, n+SR//2, axis=0)[:n]
def pitch(x, semis): r = 2**(semis/12); i = np.arange(0, len(x)-1, r); return np.stack([np.interp(i, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
def curve(pts, n):
    """Smooth automation through (seconds, value) points."""
    t = np.arange(n)/SR; T, V = zip(*pts); y = np.interp(t, T, V); k = int(.18*SR); w = np.hanning(k); return np.convolve(np.pad(y, k//2, 'edge'), w/w.sum(), 'same')[k//2:k//2+n]
def rms(x): return np.sqrt((x**2).mean()+1e-12)
class Mix:
    def __init__(s, dur): s.n = int(dur*SR); s.dry = np.zeros((s.n, 2)); s.wet = np.zeros((s.n, 2)); s.cues = []
    def put(s, x, t, peak, pan=0., lp=None, hp=None, attack=.006, release=.12, send=.25, onset=True, tag=''):
        """Place a touch so its audible start lands on time t. peak in dBFS after filtering."""
        x = filt(x, lp, hp); e = np.sqrt(np.convolve((x**2).mean(1), np.ones(96)/96, 'same')); i0 = int(np.nonzero(e > .12*e.max())[0][0]) if onset else 0; i0 = max(0, i0-int(.004*SR)); x = x[i0:]
        a, r = max(2, int(attack*SR)), min(len(x)//2, int(release*SR)); x[:a] *= (.5-.5*np.cos(np.pi*np.arange(a)/a))[:, None]; x[-r:] *= (.5+.5*np.cos(np.pi*np.arange(r)/r))[:, None]
        m = x.mean(1); x = np.stack([m*math.cos((pan+1)*math.pi/4), m*math.sin((pan+1)*math.pi/4)], 1)*1.2; x *= db(peak)/np.abs(x).max(); k = int(t*SR); L = min(len(x), s.n-k)
        if L > 0: s.dry[k:k+L] += x[:L]; s.wet[k:k+L] += x[:L]*send; s.cues.append((round(t, 3), tag))
    def sweep(s, src, t0, t1, level, lp, pan=(-.7, .7), tag=''):
        """Air that swells and passes from side to side with the light line."""
        pre, post = .30, .55; n = int((t1-t0+pre+post)*SR); x = filt(src[:n], lp, 160).mean(1); u = np.arange(n)/SR; mid = pre+(t1-t0)/2; env = np.where(u < mid, .5-.5*np.cos(np.pi*np.clip(u/mid, 0, 1)), .5+.5*np.cos(np.pi*np.clip((u-mid)/(n/SR-mid), 0, 1)))**1.6
        p = np.clip((u-pre)/(t1-t0), 0, 1); p = pan[0]+(pan[1]-pan[0])*(p*p*(3-2*p)); y = np.stack([x*env*np.cos((p+1)*np.pi/4), x*env*np.sin((p+1)*np.pi/4)], 1); y *= db(level)/rms(y[int((mid-.15)*SR):int((mid+.15)*SR)]); k = int((t0-pre)*SR); a = max(0, -k); L = min(n-a, s.n-max(k, 0))
        s.dry[max(k, 0):max(k, 0)+L] += y[a:a+L]; s.wet[max(k, 0):max(k, 0)+L] += y[a:a+L]*.2; s.cues.append((round(t0+(t1-t0)/2, 3), tag))
def reverb(x, sec=1.1):
    n = int(sec*SR); t = np.arange(n)/SR; ir = filt(rng.standard_normal((n, 2))*np.exp(-t*5.2)[:, None], 3200, 220); ir[:int(.012*SR)] *= .1; ir /= np.sqrt((ir**2).sum(0)); N = len(x)+n; return np.fft.irfft(np.fft.rfft(x, N, axis=0)*np.fft.rfft(ir, N, axis=0), N, axis=0)[:len(x)]
def layers(x, cut):
    """Moving low-pass: blends four filtered copies so the tone opens and closes without zipper noise."""
    C = [420, 1000, 2600, 9000]; Y = [filt(x, c) for c in C]; p = np.interp(np.log(cut), np.log(C), range(4)); return sum(Y[i]*np.clip(1-np.abs(p-i), 0, 1)[:, None] for i in range(4))

def jump(m, base, soft=False):
    """The desk kick and every object leaving it. base = timeline frame where this pass starts; soft = heard from 'inside' the wireframe."""
    F = lambda f: at(base+f); g, c = (-5, 900) if soft else (0, 5200); lo = lambda v: min(v, c)
    m.put(load('wood_449955'), F(18), -13+g, 0, lo(900), 45, .010, .2, .30, tag='desk kick'); m.put(pitch(load('wood_449955'), 9), F(18), -20+g, 0, lo(1100), 110, .010, .15, .35, tag='kick body')
    m.put(load('cloth_334219'), F(20), -25+g, 0, lo(2200), 150, .05, .5, .3, onset=False, tag='laptop lifts')
    m.put(load('paper_429724'), F(18.6), -20.5+g, -.45, lo(4200), 200, .012, .2, .3, tag='booklet'); m.put(load('paper_573067', 0, .9), F(19.6), -21+g, -.38, lo(3600), 200, .012, .3, .3, tag='book')
    m.put(load('pencil_801972', 0, .5), F(21.4), -26+g, -.28, lo(3200), 300, .008, .2, .35, tag='pencils'); m.put(pitch(load('cer_368614'), -2), F(22.4), -22+g, -.16, lo(1800), 120, .009, .2, .35, tag='cactus pot')
    m.put(load('leaf_729440', .2, 1.1), F(23), -26+g, .32, lo(3400), 300, .09, .6, .3, onset=False, tag='leaves'); m.put(pitch(load('cer_404922'), 1), F(24.4), -21.5+g, .42, lo(2000), 120, .009, .25, .35, tag='cup')

def build(kind):
    comp = kind == 'comparison'; dur = (259 if comp else 120)/FPS; m = Mix(dur); n = m.n; gust = load('bed_215853', 8, 14); LOOP = 109
    # beds
    grass = filt(load('bed_215853', BED, dur+.1)[:n], 6000, 230); bed = grass/rms(grass)*db(-35)          # wind in dry grass only: no birds in this recording
    pad = load('pad_728183', 1, 31); home = pad[:n]; away = pitch(pad, -7)[:n]; home, away = (filt(v, 3000, 60)/rms(filt(v, 3000, 60)) for v in (home, away))
    if comp:
        cut = np.exp(curve([(0, math.log(9000)), (at(108), math.log(9000)), (at(120), math.log(420)), (at(150), math.log(430)), (at(160), math.log(1000)), (at(172), math.log(1050)), (at(182), math.log(2600)), (at(192), math.log(2700)), (at(206), math.log(9000)), (dur, math.log(9000))], n))
        a = curve([(0, 0), (at(110), 0), (at(126), 1), (at(192), 1), (at(207), 0), (dur, 0)], n)[:, None]; lvl = curve([(0, -46), (at(12), -41), (at(24), -35), (at(48), -30.5), (at(80), -32), (at(108), -34), (at(122), -34), (at(150), -33), (at(186), -33), (at(200), -29), (at(212), -26.5), (dur-1.2, -28), (dur, -31)], n)
        bedg = curve([(0, 0), (at(14), 2.5), (at(40), 0), (at(110), 0), (at(122), -3), (at(190), -2), (at(208), 2), (dur, 1)], n)
    else:
        cut = np.full(n, 9000.); a = np.zeros((n, 1)); lvl = curve([(0, -46), (at(12), -41), (at(24), -35), (at(50), -29.5), (dur-1.2, -29), (dur, -31)], n); bedg = curve([(0, 0), (at(14), 2.5), (at(40), 0), (dur, 0)], n)
    music = (home*np.cos(a*np.pi/2)+away*np.sin(a*np.pi/2))*db(lvl)[:, None]; m.dry += layers(bed*db(bedg)[:, None], cut) + layers(music, np.minimum(cut, 5000)); m.wet += music*.15
    # camera breath, then the jump
    slow = pitch(load('air_349698'), -4); m.put(slow, 0.02, -27, 0, 1800, 120, .25, .9, .3, onset=False, tag='camera breath'); m.sweep(gust, at(5), at(30), -36, 1700, (-.15, .15), 'camera air'); jump(m, 0)
    if comp:
        m.sweep(gust[SR*2:], at(110), at(128), -33, 1500, tag='wireframe sweep'); jump(m, LOOP, soft=True)
        m.sweep(gust[SR*4:], at(LOOP+39), at(LOOP+55), -36, 1100, tag='clay sweep'); m.sweep(gust[SR*6:], at(LOOP+61), at(LOOP+77), -35, 1700, tag='colour sweep')
        m.sweep(gust[SR*8:], at(LOOP+83), at(LOOP+99), -30.5, 2600, tag='final sweep'); m.put(filt(home[:int(2.6*SR)], 420, 70), at(LOOP+91), -24, 0, 420, 60, .35, 1.6, .4, onset=False, tag='home note')
    y = m.dry + reverb(m.wet)*.55; y = filt(y, 11000, 38)[:n]; fi, fo = int(.22*SR), int((.75 if comp else .9)*SR); y[:fi] *= (.5-.5*np.cos(np.pi*np.arange(fi)/fi))[:, None]; y[-fo:] *= (.5+.5*np.cos(np.pi*np.arange(fo)/fo))[:, None]
    return y, sorted(m.cues)
def loud(path): 
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; import re; return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1]), float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r)[-1])
def write(path, y): subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le', path], input=y.astype('f4').tobytes(), check=True)
if __name__ == '__main__':
    kind = sys.argv[1]; y, cues = build(kind); AU = os.path.join(ROOT, 'renders', 'audio'); os.makedirs(AU, exist_ok=True); wav = os.path.join(AU, f'{kind}.wav'); write(wav, y); I, _ = loud(wav); y *= db(-20.0-I); T = db(-5); y = np.where(np.abs(y) > T, np.sign(y)*(T+(db(-2.5)-T)*np.tanh((np.abs(y)-T)/(db(-2.5)-T))), y); write(wav, y); I, pk = loud(wav)
    json.dump(cues, open(os.path.join(AU, f'{kind}_cues.json'), 'w')); name = 'comparison' if kind == 'comparison' else 'floating_desk'; src = os.path.join(ROOT, 'renders', name+'.mp4'); out = os.path.join(ROOT, 'renders', name+'_sound.mp4')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', src, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', out], check=True); print(kind, 'loudness %.1f LUFS, true peak %.1f dB' % (I, pk), out); [print('  %.2fs' % t, n) for t, n in cues]
