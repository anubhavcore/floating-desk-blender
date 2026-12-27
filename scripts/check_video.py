import cv2, sys, numpy as np
c=cv2.VideoCapture(sys.argv[1]); F=[]
while True:
    ok,f=c.read()
    if not ok: break
    F.append(f)
m=np.array([cv2.resize(f,(160,90),interpolation=cv2.INTER_AREA).astype(float) for f in F]); lum=m.mean((1,2,3)); d=np.abs(np.diff(m,axis=0)).mean((1,2,3)); dd=np.abs(np.diff(lum))
print('frames',len(F),'brightness %.1f..%.1f'%(lum.min(),lum.max()),'largest frame-to-frame brightness jump %.2f at f%d'%(dd.max(),dd.argmax()+2))
r=d/np.maximum(np.array([np.median(d[max(0,i-3):i+4]) for i in range(len(d))]),.2); print('odd frames (change >1.8x neighbours):',[(i+2,round(r[i],2)) for i in np.nonzero(r>1.8)[0]]); print('near-black pixels max per frame',max(int((f.max(-1)==0).sum()) for f in F))
pick=[1,10,16,20,23,26,30,36,44,54,70,120]; T=[]
for p in pick:
    y=cv2.resize(F[p-1],(800,450),interpolation=cv2.INTER_AREA); cv2.putText(y,f'f{p}',(10,28),0,.8,(0,0,0),4); cv2.putText(y,f'f{p}',(10,28),0,.8,(255,255,255),2); T.append(y)
cv2.imwrite(sys.argv[2],np.vstack([np.hstack(T[i:i+3]) for i in range(0,12,3)]))
