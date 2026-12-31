"""Build the racer once and keep it: blender -b -P makecar.py -- <res>. Also saves the body grid, which the snow on it needs."""
import sys, os, bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import racer
res = float(sys.argv[-1]); bpy.ops.wm.read_factory_settings(use_empty=True); c = racer.build(res=res); out = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cache')); os.makedirs(out, exist_ok=True)
np.savez_compressed(out + '/body.npz', P=c['P'].astype('f4'), N=c['N'].astype('f4'), holes=np.maximum.reduce([-np.minimum.reduce([c['f'][k] for k in ('arch','mouth','duct','lamp','vent','slots','gill','scoop','cutout','tray','grid','louvre')]), -c['f']['sill']]).astype('f4'))
bpy.ops.wm.save_as_mainfile(filepath=out + '/racer.blend', compress=True)
