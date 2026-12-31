"""Build the coupe once and keep it: blender -b -P makecar.py -- <res>. Also saves the body grid, which the snow on it needs."""
import sys, os, bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import coupe
HERE = os.path.dirname(os.path.abspath(__file__)); res = float(sys.argv[-1]); bpy.ops.wm.read_factory_settings(use_empty=True); c = coupe.build(res=res); out = os.path.join(HERE, '..', 'cache'); f = c['f']
np.savez_compressed(out + '/body.npz', P=c['P'].astype('f4'), N=c['N'].astype('f4'), holes=np.maximum(-np.minimum.reduce([f[k] for k in ('arch', 'slot', 'mouth', 'duct', 'lamp', 'vent', 'gill', 'cut', 'tray', 'plate')]), -f['sill']).astype('f4'))
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out + '/coupe.blend'), compress=True); print('OK car')
