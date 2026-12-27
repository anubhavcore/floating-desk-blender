"""Objective checks on the audio as it is inside the finished video."""
import sys, subprocess, json, numpy as np, cv2
v, cues, png = sys.argv[1:4]; SR = 48000; x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', v, '-map', '0:a', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, 'f4').reshape(-1, 2).astype(float); m = x.mean(1); n = len(m)
S = np.abs(np.fft.rfft(m))**2; f = np.fft.rfftfreq(n, 1/SR); b = lambda a, c: 100*S[(f >= a) & (f < c)].sum()/S.sum(); print('length %.2fs | energy: <150Hz %.0f%%, 150-600 %.0f%%, 600-2.5k %.1f%%, harsh 2.5-6k %.2f%%, >6k %.3f%%' % (n/SR, b(0, 150), b(150, 600), b(600, 2500), b(2500, 6000), b(6000, 24000)))
r = lambda q, w=.03: 20*np.log10(np.sqrt(np.convolve(q**2, np.ones(int(w*SR))/int(w*SR), 'same'))+1e-7)
def bp(lo, hi): X = np.fft.rfft(m); return np.fft.irfft(X*((f >= lo) & (f < hi)), n)
full, mid = r(m), r(bp(500, 5000)); rise = max(((full[i+int(.03*SR)]-full[i]), i/SR) for i in range(int(.3*SR), n-SR//2, 480)); print('biggest level rise in 30 ms: %.1f dB at %.2fs | clicks (sample jumps > 0.12): %d | left/right correlation %.2f | starts %.0f dB, ends %.0f dB' % (*rise, int((np.abs(np.diff(m)) > .12).sum()), np.corrcoef(x[:, 0], x[:, 1])[0, 1], full[200], full[-200]))
e = [20*np.log10(np.sqrt((m[i:i+SR//4]**2).mean())+1e-7) for i in range(0, n-SR//4, SR//4)]; print('level each 0.25s:', np.round(e).astype(int).tolist())
print('how far each touch rises above what is around it (500-5000 Hz; full band):')
for t, name in json.load(open(cues)):
    i = int(t*SR); w = slice(max(i, 0), i+int(.16*SR)); q = slice(max(0, i-int(.14*SR)), max(1, i-int(.02*SR))); print('  %.2fs %-16s %+5.1f %+5.1f dB' % (t, name, mid[w].max()-np.median(mid[q]), full[w].max()-np.median(full[q])))
N, H, W, hgt = 4096, 0, 1500, 420; hop = (n-N)//W; F = np.array([np.abs(np.fft.rfft(m[i*hop:i*hop+N]*np.hanning(N))) for i in range(W)]).T; ff = np.fft.rfftfreq(N, 1/SR); D = 20*np.log10(F[np.clip(np.searchsorted(ff, np.geomspace(40, 14000, hgt)), 0, len(ff)-1)][::-1]+1e-5); im = cv2.applyColorMap((np.clip((D-D.max()+80)/80, 0, 1)*255).astype('u1'), cv2.COLORMAP_INFERNO)
for hz in (150, 500, 2500, 6000): y = int(hgt*(1-np.log(hz/40)/np.log(14000/40))); cv2.putText(im, f'{hz}', (4, y), 0, .45, (255, 255, 255), 1)
for t in range(int(n/SR)+1): cv2.putText(im, f'{t}s', (int(t*SR/hop), hgt-5), 0, .45, (0, 255, 255), 1)
cv2.imwrite(png, im)
