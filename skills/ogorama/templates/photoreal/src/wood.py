"""The scene. blender -b -P wood.py -- save | blender -b cache/wood-fast.blend -P wood.py -- frames 0,30,60 [scale] [spp] [out dir]"""
import sys, os, math, time, bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from mathutils import Vector, Matrix, Euler
import look as L, nature as W, dusting as D, shot as S
CACHE = os.path.join(HERE, '..', 'cache'); a = sys.argv[sys.argv.index('--') + 1:]

def append(file, pick):
    with bpy.data.libraries.load(file, link=False) as (src, dst): dst.objects = [n for n in src.objects if pick(n)]
    return [o for o in dst.objects if o]

def backdrop(turn, power, r=30., h=1.6):
    """The photographed wood on a dome of finite size: only the lens sees it, and it shifts a little as the lens moves."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=r, location=(0, 0, h)); o = bpy.context.object; o.name = 'Backdrop'; m = bpy.data.materials.new('Backdrop'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); out = t.nodes.new('ShaderNodeOutputMaterial'); e = t.nodes.new('ShaderNodeEmission'); i = t.nodes.new('ShaderNodeTexEnvironment'); i.image = bpy.data.images.load(os.path.join(L.ASSETS, 'forest', 'snowy_forest_path_01_16k.hdr'), check_existing=True); tc = t.nodes.new('ShaderNodeTexCoord'); mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = math.radians(turn)
    t.links.new(tc.outputs['Object'], mp.inputs[0]); t.links.new(mp.outputs[0], i.inputs[0]); t.links.new(i.outputs[0], e.inputs[0]); e.inputs[1].default_value = power; t.links.new(e.outputs[0], out.inputs[0]); o.data.materials.append(m); o.data.shade_smooth()
    for k in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter', 'visible_shadow'): setattr(o, k, False)
    return o

def snowy(m):
    """Snow on the photographed firs: whatever faces up turns white."""
    t = m.node_tree; o = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output); old = o.inputs[0].links[0].from_socket; g = W.node(m, 'ShaderNodeNewGeometry'); s = W.node(m, 'ShaderNodeSeparateXYZ'); t.links.new(g.outputs['Normal'], s.inputs[0]); n = W.node(m, 'ShaderNodeTexNoise', Scale=2.6, Detail=5., Roughness=.62); t.links.new(g.outputs['Position'], n.inputs['Vector']); M = lambda *k: L._m(m, *k); up = M('ABSOLUTE', s.outputs[2]); k = M('ADD', M('MULTIPLY', up, .75), M('MULTIPLY', M('SUBTRACT', n.outputs[0], .5), 2.6)); mr = W.node(m, 'ShaderNodeMapRange'); mr.inputs[1].default_value, mr.inputs[2].default_value = .10, .42; t.links.new(k, mr.inputs[0])
    b = W.node(m, 'ShaderNodeBsdfDiffuse', Color=(.88, .885, .89, 1)); tl = W.node(m, 'ShaderNodeBsdfTranslucent', Color=(.86, .87, .88, 1)); mx = W.node(m, 'ShaderNodeMixShader'); mx.inputs[0].default_value = .35; t.links.new(b.outputs[0], mx.inputs[1]); t.links.new(tl.outputs[0], mx.inputs[2])
    x = W.node(m, 'ShaderNodeMixShader'); t.links.new(mr.outputs[0], x.inputs[0]); t.links.new(old, x.inputs[1]); alpha = next((q for q in t.nodes if q.type == 'BSDF_PRINCIPLED'), None); src = mx.outputs[0]
    if alpha and alpha.inputs['Alpha'].is_linked: tr = W.node(m, 'ShaderNodeBsdfTransparent'); y = W.node(m, 'ShaderNodeMixShader'); t.links.new(alpha.inputs['Alpha'].links[0].from_socket, y.inputs[0]); t.links.new(tr.outputs[0], y.inputs[1]); t.links.new(src, y.inputs[2]); src = y.outputs[0]
    t.links.new(src, x.inputs[2]); t.links.new(x.outputs[0], o.inputs[0])

def make():
    t0 = time.time(); say = lambda s: print('%5.1f %s' % (time.time() - t0, s), flush=True); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r = np.random.default_rng(21)
    L.sky(sc, os.path.join(L.ASSETS, 'forest', 'forest_8k.hdr'), S.TURN, S.SKY); sc.world.cycles.sampling_method = 'MANUAL'; sc.world.cycles.sample_map_resolution = 1024; backdrop(S.TURN, S.SKY); S.sun(sc)
    snow, bark = W.snow_material(), W.bark_material(); area = (-7.6, 10.6, -3.2, 4.4); kw = dict(area=area, tracks=.815, pile=False); g = W.Ground(S.WALKS, S.BARE, front=1.45, **kw); say('ground %d' % g.H.size); g.track(W.Ground(S.WALKS, S.BARE, front=30., **kw)); g.build(); i, q = g.sx.shape, np.arange(g.sx.size, dtype='i4').reshape(g.sx.shape); W.fast_mesh('Track', np.stack([g.sx, g.sy, g.s0], -1).reshape(-1, 3), np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4), [bpy.data.objects['Snowfield'].data.materials[0]], dict(mud=g.sm.ravel())); np.savez_compressed(os.path.join(CACHE, 'track.npz'), X=g.sx.astype('f4'), Y=g.sy.astype('f4'), clean=g.s0.astype('f4'), rut=g.s1.astype('f4')); say('track')
    # crumbs of snow by the ruts and prints
    P, Z = [], []
    for x, y, s, n in g.crumbs: k = max(1, int(n * r.uniform(.5, 1.6))); q = np.stack([x + r.normal(0, s, k), y + r.normal(0, s, k)], 1); P.append(q); Z.append(.004 + .022 * r.random(k) ** 5)
    k = 9000; q = np.stack([r.uniform(-7, 8.5, k), r.uniform(-4, 6, k)], 1); keep = g.rough[np.searchsorted(g.x, q[:, 0]), np.searchsorted(g.y, q[:, 1])] > r.random(k); P.append(q[keep]); Z.append(.003 + .024 * r.random(keep.sum()) ** 5); k = 60000; q = np.stack([r.uniform(-6.5, 7.2, k), r.uniform(-2.2, 4.2, k)], 1); keep = np.clip(.5 + .5 * W.noise(q[:, 0], q[:, 1], .8, 77), .06, 1) ** 2 > r.random(k); P.append(q[keep]); Z.append(.0025 + .009 * r.random(keep.sum()) ** 4)
    P, Z = np.concatenate(P), np.concatenate(Z); inside = (np.abs(P[:, 1]) < .95) & (P[:, 0] > -2.3) & (P[:, 0] < 2.4); P, Z = P[~inside], Z[~inside]; tmp = bpy.data.collections.new('protos'); sc.collection.children.link(tmp)
    W.scatter('Crumbs', np.column_stack([P, g.at(P[:, 0], P[:, 1]) + Z * .22]), Z, W.lumps(tmp, snow, 6), seed=1)
    lf = np.stack([r.uniform(-7, 8.5, 150), r.uniform(-4, 6, 150)], 1); lf = lf[(np.abs(lf[:, 1]) > 1.7) & (lf[:, 0] > -2.4) & ~((lf[:, 0] > 2.2) & (np.abs(lf[:, 1]) < 4.5))]; zz = r.uniform(.035, .085, len(lf)); W.scatter('Leaves', np.column_stack([lf, g.at(lf[:, 0], lf[:, 1]) + .004]), zz, W.leaves(tmp), rot=np.column_stack([r.normal(0, .35, len(lf)), r.normal(0, .35, len(lf)), r.uniform(0, 6.3, len(lf))]), seed=2); say('crumbs %d' % len(P))
    # trees
    kinds = [W.tree(100 + i, bark, snow, height=[14, 16, 12.5, 15, 11][i], girth=[.17, .24, .12, .20, .085][i], col=tmp) for i in range(5)]
    for i, (x, y, k, s, turn) in enumerate(S.TREES):
        for o in kinds[k]: c = bpy.data.objects.new(o.name, o.data); sc.collection.objects.link(c); c.location = (x, y, float(g.at(np.array([x]), np.array([y]))[0]) - .04); c.scale = (s,) * 3; c.rotation_euler = (0, 0, turn)
    for pair in kinds:
        for o in pair: o.hide_render = True; o.hide_viewport = True
    say('trees'); firs = append(os.path.join(L.ASSETS, 'fir', 'fir_sapling_medium_2k.blend'), lambda n: n.endswith('_LOD0') and n[19:20] in 'abc' and n[20:21] == '_'); print([o.name for o in firs])
    for m in {m for o in firs for m in o.data.materials}: snowy(m)
    for x, y, k, s, turn in S.FIRS: o = firs[k % len(firs)]; c = bpy.data.objects.new('Fir', o.data); sc.collection.objects.link(c); c.location = (x, y, float(g.at(np.array([x]), np.array([y]))[0]) - .05); c.scale = (s,) * 3; c.rotation_euler = (0, 0, turn)
    say('firs'); car = append(os.path.join(CACHE, 'coupe.blend'), lambda n: True)
    for o in car: sc.collection.objects.link(o)
    root, body = (next(o for o in car if o.name == n) for n in ('Coupe', 'Sprung')); bpy.context.view_layer.update(); dark = ('void', 'cabin', 'suede', 'screen', 'lamp', 'lampline', 'dash', 'leather', 'tail', 'tailcore', 'tailname', 'bowl', 'disc', 'caliper', 'frit', 'glass', 'smoke', 'clear')
    skin = [o for o in car if o.type == 'MESH' and o.get('mat') not in dark and o.parent == body and not o.name.startswith(('Seat', 'Rear bench', 'Headrest', 'Floor', 'Dash', 'Column', 'Wheel', 'Pipe', 'Console', 'Black panel'))]; D.crust(body, snow, os.path.join(CACHE, 'body.npz'), S.CRUST, S.DEEP); D.crumbs(skin, body, W.lumps(tmp, snow, 5, 60, 1), S.GRAINS); fine = W.lumps(tmp, snow, 5, 80, 1); say('snow on the car')
    for i, h in enumerate(o for o in car if o.name.startswith('Spin')): D.stuck([o for o in car if o.type == 'MESH' and o.parent == h and o.get('mat') in ('rubber', 'rim', 'black', 'gloss', 'wire', 'yellow')], h, fine, 22000, 9 + i)
    say('car')
    for o in list(tmp.objects):
        if o.name.startswith(('Crumb', 'Leaf')): pass
    sc.collection.children.unlink(tmp); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(CACHE, 'wood.blend')), compress=False); say('saved')

def frames(which, scale=1., spp=96, out='frames', noise=.015):
    sc = bpy.context.scene; L.gpu(sc, spp, noise); S.setup(sc); S.finish(sc, scale); sc.render.use_persistent_data = not os.environ.get('FRESH'); d = os.path.abspath(os.path.join(HERE, '..', out)); os.makedirs(d, exist_ok=True); p = bpy.context.preferences.addons['cycles'].preferences; print('CARD', p.compute_device_type, [q.name for q in p.devices if q.use], flush=True)
    for f in which:
        t = time.time(); p = os.path.join(d, '%04d.png' % f)
        if 'frames' in out and os.path.exists(p): continue
        S.pose(sc, f); sc.render.filepath = p + '.part.png'; bpy.ops.render.render(write_still=True); os.replace(p + '.part.png', p); print('frame %d %.1f s' % (f, time.time() - t), flush=True)
    print('DONE', len(which), flush=True)

def clay(which, out='clay2'):
    """The same shot the way the modeller sees it: the solid view, no light and no materials."""
    sc = bpy.context.scene; S.setup(sc); S.finish(sc, 1.); r = sc.render; r.engine = 'BLENDER_WORKBENCH'; r.use_motion_blur = False; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0; sc.view_settings.use_white_balance = False; d = sc.display; d.render_aa = '16'; h = d.shading; h.light = 'STUDIO'; h.color_type = 'SINGLE'; h.single_color = (.62, .62, .62); h.show_cavity = True; h.cavity_type = 'BOTH'; h.show_shadows = True; h.shadow_intensity = .35; h.background_type = 'VIEWPORT'; h.background_color = (.052, .052, .052); d.light_direction = (-.45, .35, .82); h.use_dof = False
    for o in sc.objects:
        if o.name.startswith(('Backdrop', 'Grains', 'Crust', 'Tree snow')): o.hide_render = True
    p = os.path.abspath(os.path.join(HERE, '..', out)); os.makedirs(p, exist_ok=True)
    for f in which: S.pose(sc, f); r.filepath = os.path.join(p, '%04d.png' % f); bpy.ops.render.render(write_still=True)
    print('clay done', flush=True)

def numbers(w): return [int(q) for q in w.split(',') if q] if ',' in w or w.isdigit() else list(range(*[int(q) for q in w.split(':')]))
if a[0] == 'save': make()
elif a[0] == 'clay': clay(numbers(a[1]))
elif a[0] == 'frames':
    w = a[1]; w = [int(q) for q in w.split(',') if q] if ',' in w or w.isdigit() else list(range(*[int(q) for q in w.split(':')])); frames(w, float(a[2]) if len(a) > 2 else 1., int(a[3]) if len(a) > 3 else 96, a[4] if len(a) > 4 else 'frames')
