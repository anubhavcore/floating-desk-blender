"""Blender-side helper: multilayer EXR -> <name>.npy (linear RGB, float16) and <name>_z.npy (metres)."""
import sys, numpy as np, OpenEXR
def read(path):
    with OpenEXR.File(path, separate_channels=True) as f:
        ch = {k: v.pixels for p in f.parts for k, v in p.channels.items()}      # 5.3 stores one part per pass
    pick = lambda *ends: next(ch[k] for k in ch if k.endswith(ends))
    return np.stack([pick('Combined.' + c) for c in 'RGB'], -1).astype(np.float16), np.minimum(pick('Depth.Z', 'Depth.V'), 1e3).astype(np.float32)
def convert(path):
    rgb, z = read(path); np.save(path[:-4] + '.npy', rgb); np.save(path[:-4] + '_z.npy', z)
if __name__ == '__main__': convert(sys.argv[sys.argv.index('--')+1])
