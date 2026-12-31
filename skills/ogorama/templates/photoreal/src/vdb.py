"""Boxes of numbers into volumes Blender can read. blender -b -P vdb.py -- <raw dir> <out dir>"""
import sys, os, glob, numpy as np, openvdb
raw, out = sys.argv[-2:]; os.makedirs(out, exist_ok=True); n = 0; SCALE = dict(rear=34., over=95., run=26.)
for p in sorted(glob.glob(raw + '/*.npz')):
    d = np.load(p); name = os.path.basename(p)[:-4]; D = d['d'].astype('f4').transpose(2, 1, 0) * SCALE[name.split('-')[0]]; h, lo = float(d['h']), d['lo']; g = openvdb.FloatGrid(); g.copyFromArray(np.ascontiguousarray(np.where(D < .05, 0, D)), tolerance=1e-3); g.name = 'density'; g.gridClass = openvdb.GridClass.FOG_VOLUME; g.saveFloatAsHalf = True; g.transform = openvdb.createLinearTransform([[h, 0, 0, 0], [0, h, 0, 0], [0, 0, h, 0], [*(lo + h / 2), 1]]); openvdb.write(out + '/' + name + '.vdb', grids=[g]); d.close(); os.remove(p); n += 1
print('VDB OK', n)
