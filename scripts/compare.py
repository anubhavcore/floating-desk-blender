"""Needs your own reference picture at prompts/reference.jpg (not included here).
Side-by-side of a render and the reference: compare.py render.png out.png [x0 y0 x1 y1 in 736-space]"""
import sys, cv2, numpy as np, os
R = cv2.imread(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'prompts', 'reference.jpg')); I = cv2.imread(sys.argv[1])
b = list(map(int, sys.argv[3:7])) or [0, 0, 736, 414]; k = I.shape[1]/736
c = I[int(b[1]*k):int(b[3]*k), int(b[0]*k):int(b[2]*k)]; r = R[b[1]:b[3], b[0]:b[2]]
w = 1400 if b[2]-b[0] > 1.2*(b[3]-b[1]) else 900; h = round(w*(b[3]-b[1])/(b[2]-b[0])); f = lambda im: cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA if im.shape[1] > w else cv2.INTER_CUBIC)
cv2.imwrite(sys.argv[2], np.vstack([f(r), f(c)]) if w == 1400 else np.hstack([f(r), f(c)]))
