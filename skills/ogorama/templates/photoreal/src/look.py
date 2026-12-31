"""Materials, light, lens and grade. One place, so the car, the wood and the snow are lit by the same sky."""
import bpy, math, os
from mats import principled, node, glass
HERE = os.path.dirname(os.path.abspath(__file__)); ASSETS = os.path.join(HERE, '..', 'assets')
if os.environ.get('PHOTOREAL_ASSETS'): ASSETS = os.environ['PHOTOREAL_ASSETS']            # one copy of the photographs for all films


def lacquer(name, color, rough=.32, metal=.0, peel=.05):
    """Paint under clear lacquer. The lacquer is never quite flat: that faint ripple is what makes a reflection look real."""
    m = principled(name, color, rough, metal, 1., coat_rough=.012); t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = .15; tc = node(m, 'ShaderNodeTexCoord')
    n1 = node(m, 'ShaderNodeTexNoise', Scale=150., Detail=0.); n2 = node(m, 'ShaderNodeTexNoise', Scale=5., Detail=2.); a = node(m, 'ShaderNodeMath', operation='MULTIPLY'); a.inputs[1].default_value = 22.; s = node(m, 'ShaderNodeMath', operation='ADD')
    for n in (n1, n2): t.links.new(tc.outputs['Object'], n.inputs['Vector'])
    t.links.new(n2.outputs[0], a.inputs[0]); t.links.new(n1.outputs[0], s.inputs[0]); t.links.new(a.outputs[0], s.inputs[1]); bp = node(m, 'ShaderNodeBump', Strength=peel, Distance=.0004); t.links.new(s.outputs[0], bp.inputs['Height']); t.links.new(bp.outputs['Normal'], b.inputs['Coat Normal']); return m


def carbon(name, size=.0045):
    """2 x 2 twill under lacquer: threads that catch the light in turn."""
    m = principled(name, (.012, .012, .013), .34, .35, 1., coat_rough=.03); t = m.node_tree; b = t.nodes['Principled BSDF']; tc = node(m, 'ShaderNodeTexCoord'); sx = node(m, 'ShaderNodeSeparateXYZ'); t.links.new(tc.outputs['Object'], sx.inputs[0])
    M = lambda op, a, c=None: _m(m, op, a, c); g = node(m, 'ShaderNodeNewGeometry'); ns = node(m, 'ShaderNodeSeparateXYZ'); t.links.new(g.outputs['True Normal'], ns.inputs[0]); flat = M('GREATER_THAN', M('ABSOLUTE', ns.outputs[2]), .5); face = M('GREATER_THAN', M('ABSOLUTE', ns.outputs[0]), .6)
    u = M('ADD', M('MULTIPLY', sx.outputs[0], M('SUBTRACT', 1., face)), M('MULTIPLY', sx.outputs[1], face)); v = M('ADD', M('MULTIPLY', sx.outputs[1], flat), M('MULTIPLY', sx.outputs[2], M('SUBTRACT', 1., flat)))
    iu, iv = M('FLOOR', M('DIVIDE', u, size)), M('FLOOR', M('DIVIDE', v, size)); over = M('LESS_THAN', M('FLOORED_MODULO', M('ADD', iu, iv), 4.), 2.)
    mix = node(m, 'ShaderNodeMix', data_type='RGBA'); t.links.new(over, mix.inputs[0]); mix.inputs[6].default_value = (.006, .006, .0065, 1); mix.inputs[7].default_value = (.026, .026, .028, 1); t.links.new(mix.outputs[2], b.inputs['Base Color']); return m


def _m(m, op, a, b=None, c=None):
    n = m.node_tree.nodes.new('ShaderNodeMath'); n.operation = op
    for i, k in enumerate((a, b, c)):
        if k is None: continue
        if isinstance(k, (int, float)): n.inputs[i].default_value = k
        else: m.node_tree.links.new(k, n.inputs[i])
    return n.outputs[0]


def rubber(name):
    m = principled(name, (.013, .013, .0135), .72); t = m.node_tree; b = t.nodes['Principled BSDF']; n = node(m, 'ShaderNodeTexNoise', Scale=45., Detail=5.); tc = node(m, 'ShaderNodeTexCoord'); t.links.new(tc.outputs['Object'], n.inputs['Vector']); r = node(m, 'ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = .3, .7, .55, .85; t.links.new(n.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], b.inputs['Roughness']); return m


def car_materials(paint=(.0035, .0038, .0042)):
    P = principled; return dict(paint=lacquer('Paint', paint), carbon=carbon('Carbon'), black=P('Black', (.006,) * 3, .55), void=P('Void', (.0015,) * 3, 1.), glass=glass('Glass', (.62, .64, .65)), frit=P('Frit', (.002,) * 3, .25), rubber=rubber('Rubber'),
        rim=P('Rim', (.010, .010, .011), .30, .6, .6), machined=P('Machined', (.60, .61, .63), .22, 1.), steel=P('Exhaust steel', (.22, .20, .19), .30, 1.), disc=P('Disc', (.26, .26, .27), .32, 1.), caliper=P('Caliper', (.45, .012, .010), .32, 0, 1.), wire=P('Wire', (.010,) * 3, .45, .3), red=P('Red', (.50, .012, .012), .55), yellow=P('Tyre paint', (.62, .44, .03), .7), white=P('Vinyl', (.62, .64, .66), .38),
        bowl=P('Bowl', (.010, .010, .011), .18, .4, 1.), gloss=P('Gloss black', (.003,) * 3, .08), clear=glass('Lamp cover', (.94, .95, .96)), smoke=glass('Smoked cover', (.42, .30, .30)), chrome=P('Mirror', (.85, .86, .88), .02, 1.), lamp=P('Lamp', (0, 0, 0), .2, emit=(.90, .96, 1.), strength=7.), tail=P('Tail line', (0, 0, 0), .2, emit=(1., .018, .010), strength=3.4), tailcore=P('Tail core', (0, 0, 0), .2, emit=(1., .16, .10), strength=11.), tailname=P('Tail name', (0, 0, 0), .2, emit=(1., .018, .010), strength=1.9),
        cabin=P('Seat shell', (.012, .012, .013), .5), cage=P('Cage', (.09, .092, .095), .35, 0, .3), suede=P('Suede', (.010,) * 3, .95), screen=P('Display', (0, 0, 0), .1, emit=(.25, .55, .9), strength=.6))


def gpu(sc, spp=64, noise=.02):
    sc.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; kind = None
    for k in ('OPTIX', 'CUDA'):
        try: p.compute_device_type = k; p.get_devices()
        except Exception: continue
        if any(d.type == k for d in p.devices): kind = k; break
    for d in p.devices: d.use = d.type == kind
    c = sc.cycles; c.device = 'GPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = noise; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_use_gpu = True; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.max_bounces = 10; c.transparent_max_bounces = 24; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 8.
    sc.render.use_persistent_data = True


def sky(sc, file, turn=0., power=1.):
    w = bpy.data.worlds.new('Wood'); sc.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes['Background']; e = t.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(os.path.abspath(file), check_existing=True); mp = t.nodes.new('ShaderNodeMapping'); tc = t.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value[2] = math.radians(turn)
    t.links.new(tc.outputs['Generated'], mp.inputs[0]); t.links.new(mp.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = power; return w
