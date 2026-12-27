"""Tiny Levenberg-Marquardt + rotation helpers (NumPy only)."""
import numpy as np
def rodrigues(v):
    t = np.linalg.norm(v)
    if t < 1e-12: return np.eye(3)
    k = v/t; K = np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]])
    return np.eye(3) + np.sin(t)*K + (1-np.cos(t))*K@K
def euler_xyz(deg):
    a,b,c = np.radians(deg); ca,sa,cb,sb,cc,sc = np.cos(a),np.sin(a),np.cos(b),np.sin(b),np.cos(c),np.sin(c)
    X = np.array([[1,0,0],[0,ca,-sa],[0,sa,ca]]); Y = np.array([[cb,0,sb],[0,1,0],[-sb,0,cb]]); Z = np.array([[cc,-sc,0],[sc,cc,0],[0,0,1]])
    return Z@Y@X
def to_euler(M):
    return np.degrees([np.arctan2(M[2,1],M[2,2]), np.arcsin(np.clip(-M[2,0],-1,1)), np.arctan2(M[1,0],M[0,0])])
def rotvec(M):
    t = np.arccos(np.clip((np.trace(M)-1)/2,-1,1))
    if t < 1e-9: return np.zeros(3)
    return t/(2*np.sin(t))*np.array([M[2,1]-M[1,2],M[0,2]-M[2,0],M[1,0]-M[0,1]])
def solve(res, x, it=150):
    lam = 1e-2; r = res(x); c = r@r
    for _ in range(it):
        J = np.empty((len(r),len(x)))
        for i in range(len(x)):
            h = 1e-6*max(1,abs(x[i])); y = x.copy(); y[i] += h; J[:,i] = (res(y)-r)/h
        A = J.T@J; g = J.T@r
        for _ in range(8):
            d = np.linalg.solve(A+lam*np.diag(np.diag(A)+1e-9), -g); rn = res(x+d); cn = rn@rn
            if cn < c: break
            lam *= 5
        else: break
        done = c-cn < 1e-10*c; x, r, c, lam = x+d, rn, cn, lam*.3
        if done: break
    return x, c
