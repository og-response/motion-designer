"""Ground, noise, stones and scattering."""
import bpy, math, numpy as np
from mats import node, principled
rng = np.random.default_rng(7); TAU = 2 * math.pi
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
_N = {}
def field(beta):
    if beta not in _N:
        n = 1024; r = np.random.default_rng(int(beta * 100)); k = np.fft.fftfreq(n) * n; K = np.hypot(k[:, None], k[None]); K[0, 0] = 1; f = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) * np.where(K < 16, 0, K ** -beta)).real; _N[beta] = (f / f.std()).astype('f4')
    return _N[beta]
def noise(x, y, size, seed=0, beta=1.9):
    """About -2..2; size: metres across the largest lumps. Smooth (bicubic-like), wraps after size * 16."""
    F = field(beta); n = len(F); u = np.asarray(x) / size * n / 16 + seed * 131.7; v = np.asarray(y) / size * n / 16 + seed * 71.3; i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = u - i, v - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); i0, i1, j0, j1 = i % n, (i + 1) % n, j % n, (j + 1) % n
    return (F[i0, j0] * (1 - a) + F[i1, j0] * a) * (1 - b) + (F[i0, j1] * (1 - a) + F[i1, j1] * a) * b


def fast_mesh(name, v, quads, mats, attrs={}, smooth=True, col=None, uv=None):
    me = bpy.data.meshes.new(name); v = np.asarray(v, 'f4'); q = np.asarray(quads, 'i4'); k = q.shape[1]; me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.ravel()); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', np.arange(0, q.size, k, dtype='i4')); me.update(calc_edges=True)
    if smooth: me.shade_smooth()
    for n, a in attrs.items():
        a = np.asarray(a, 'f4'); t = me.attributes.new(n, 'FLOAT' if a.ndim == 1 else 'FLOAT_VECTOR', 'POINT'); t.data.foreach_set('value' if a.ndim == 1 else 'vector', a.ravel())
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); (col or bpy.context.scene.collection).objects.link(o); return o



def lumps(col, m, n=6, seed=3, detail=2):
    import bmesh; out = []
    for i in range(n):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=.5); r = np.random.default_rng(seed + i); a = r.normal(size=(7, 3)) * 3.2; p = r.uniform(0, TAU, 7); s = r.uniform(.65, 1., 3)
        for v in bm.verts: c = np.array(v.co[:]); v.co = c * s * (1 + .16 * np.sin(a @ c * 1.6 + p).sum() / 2.2)
        me = bpy.data.meshes.new('Crumb'); bm.to_mesh(me); bm.free(); me.materials.append(m); me.shade_smooth(); o = bpy.data.objects.new('Crumb', me); col.objects.link(o); out.append(o)
    return out

def scatter(name, points, sizes, protos, rot=None, seed=0, where=None):
    """One object of protos on every point. rot: (n, 3) euler angles, random when left out."""
    pts = np.asarray(points, 'f4'); r = np.random.default_rng(seed); me = bpy.data.meshes.new(name); me.vertices.add(len(pts)); me.vertices.foreach_set('co', pts.ravel()); rot = r.uniform(0, TAU, pts.shape) if rot is None else rot
    a = me.attributes.new('size', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(sizes, 'f4')); a = me.attributes.new('turn', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.asarray(rot, 'f4').ravel()); a = me.attributes.new('kind', 'INT', 'POINT'); a.data.foreach_set('value', r.integers(0, len(protos), len(pts)).astype('i4'))
    col = bpy.data.collections.new(name + ' kinds')
    for p in protos:
        for c in p.users_collection: c.objects.unlink(p)
        col.objects.link(p)
    o = bpy.data.objects.new(name, me); (where or bpy.context.scene.collection).objects.link(o); g = bpy.data.node_groups.new(name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N = g.nodes.new; k = g.links.new
    i, e, mp, ci, iop = N('NodeGroupInput'), N('NodeGroupOutput'), N('GeometryNodeMeshToPoints'), N('GeometryNodeCollectionInfo'), N('GeometryNodeInstanceOnPoints'); ci.inputs['Collection'].default_value = col; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True; iop.inputs['Pick Instance'].default_value = True
    def at(n, t): q = N('GeometryNodeInputNamedAttribute'); q.data_type = t; q.inputs['Name'].default_value = n; return next(x for x in q.outputs if x.enabled and x.name == 'Attribute')
    er = N('FunctionNodeEulerToRotation'); k(at('turn', 'FLOAT_VECTOR'), er.inputs[0]); k(i.outputs[0], mp.inputs['Mesh']); k(mp.outputs[0], iop.inputs['Points']); k(ci.outputs[0], iop.inputs['Instance']); k(at('kind', 'INT'), iop.inputs['Instance Index']); k(er.outputs[0], iop.inputs['Rotation']); k(at('size', 'FLOAT'), iop.inputs['Scale']); k(iop.outputs[0], e.inputs[0]); md = o.modifiers.new('scatter', 'NODES'); md.node_group = g; return o

