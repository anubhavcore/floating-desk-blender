"""Needs your own reference picture at prompts/reference.jpg (not included here).
Mean sRGB per region, reference vs render(s): stats.py a.png [b.png ...]"""
import cv2, sys, os
R = cv2.imread(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'prompts', 'reference.jpg'))
B = dict(sky_top=(20,5,300,25), sky_mid=(20,40,300,60), sky_low=(100,68,300,80), sky_right=(600,20,730,60), grass_farL=(20,100,180,150), grass_farR=(560,100,730,170), grass_right=(560,190,730,300), grass_front=(220,260,420,330), grass_botL=(20,340,150,405), grass_botR=(420,330,730,405),
         board=(215,198,300,212), board_mid=(320,205,390,225), deck=(350,125,375,138), screen=(335,55,395,85), clock_face=(463,193,470,207), clock_side=(512,182,517,196), holder=(262,142,276,156), cup=(536,130,548,142), potR=(486,146,494,158))
print('%-12s %-18s' % ('region', 'reference') + ''.join('%-18s' % os.path.basename(p) for p in sys.argv[1:]))
I = [cv2.imread(p) for p in sys.argv[1:]]
for k, (a, b, c, d) in B.items():
    row = [R[b:d, a:c]] + [im[int(b*im.shape[1]/736):int(d*im.shape[1]/736), int(a*im.shape[1]/736):int(c*im.shape[1]/736)] for im in I]
    print('%-12s' % k + ''.join(' %-17s' % ('%3d %3d %3d ±%d' % (*q.reshape(-1, 3).mean(0)[::-1], q.mean(-1).std())) for q in row))
