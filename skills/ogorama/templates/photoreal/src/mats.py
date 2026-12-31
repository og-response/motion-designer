import bpy


def principled(name, color=(.5, .5, .5), rough=.5, metal=0., coat=0., trans=0., emit=None, strength=0., ior=1.5, coat_rough=.03, alpha=1., sss=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; I = b.inputs
    for k, v in {'Base Color': (*color, 1), 'Roughness': rough, 'Metallic': metal, 'Coat Weight': coat, 'Coat Roughness': coat_rough, 'Transmission Weight': trans, 'IOR': ior, 'Alpha': alpha, 'Subsurface Weight': sss}.items(): I[k].default_value = v
    if emit: I['Emission Color'].default_value = (*emit, 1); I['Emission Strength'].default_value = strength
    return m


def node(m, kind, **kw):
    n = m.node_tree.nodes.new(kind)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n


def paint(name, color, flake=.35, rough=.28):
    """Metallic base under clear lacquer, with fine flakes breaking up the highlight."""
    m = principled(name, color, rough, .85, 1.); t = m.node_tree; b = t.nodes['Principled BSDF']; tc = node(m, 'ShaderNodeTexCoord'); v = node(m, 'ShaderNodeTexVoronoi', Scale=900.); bp = node(m, 'ShaderNodeBump', Strength=flake * .12, Distance=.0004)
    t.links.new(tc.outputs['Object'], v.inputs['Vector']); t.links.new(v.outputs['Color'], bp.inputs['Height']); t.links.new(bp.outputs['Normal'], b.inputs['Normal']); return m


def glass(name, tint=(.10, .11, .12), rough=.0):
    """Thin tinted glass: reflects like a window, lets the light behind it through, never refracts the cabin away."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = node(m, 'ShaderNodeOutputMaterial'); a = node(m, 'ShaderNodeBsdfTransparent', Color=(*tint, 1)); g = node(m, 'ShaderNodeBsdfGlossy', Roughness=rough + .01); f = node(m, 'ShaderNodeFresnel', IOR=1.52); x = node(m, 'ShaderNodeMixShader')
    t.links.new(f.outputs[0], x.inputs[0]); t.links.new(a.outputs[0], x.inputs[1]); t.links.new(g.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], o.inputs['Surface']); return m
