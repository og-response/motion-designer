"""The air of every world: the sky at an hour, its sun or moon, and the distance that fades into it. desert.py, sea.py and city.py stand in it; so can a world of your own:

    class Hall(World):
        def __init__(s, n, run=None, hour="night"): super().__init__(hour); ...; s.slide(run, n)          # run(t): metres the world has slid back under a hero who stays at the origin
"""
from kit import *

# "afterglow" is the one that looks filmed: the sun is down, colours are quiet, everything against the sky is nearly a silhouette. grey: how much colour the ground and the haze lose in that light; haze: how bright the air in front of far things is, 1 for as bright as the sky.
HOURS = {   # the sky from the horizon (0) up (1), towards the sun and away from it; the glow round the sun: (tightness, colour); the lamp; what lit dust gives back; how much light comes up out of deep water
    "dusk": dict(sun=(-.84, .54, .075), hot=((0, (.98, .43, .115)), (.055, (.92, .47, .165)), (.15, (.60, .36, .215)), (.32, (.23, .205, .235)), (.75, (.060, .078, .13))), cool=((0, (.27, .165, .145)), (.06, (.25, .18, .175)), (.18, (.155, .148, .175)), (.42, (.075, .088, .13)), (.85, (.034, .046, .08))),
                 glow=((14, (.42, .17, .045)), (110, (1.1, .50, .15)), (1500, (5, 2.6, 1)), (16000, (60, 36, 17))), watts=4.2, color=(1, .50, .20), soft=.02, dust=((1, .47, .19), .030), water=1.1, stars=0),
    "afterglow": dict(sun=(-.25, .97, -.05), lamp=(-.25, .97, .16), hot=((0, (.46, .237, .126)), (.02, (.444, .256, .14)), (.047, (.46, .318, .180)), (.075, (.46, .360, .232)), (.11, (.445, .348, .278)), (.147, (.372, .322, .286)), (.20, (.272, .258, .256)), (.27, (.176, .180, .190)), (.34, (.108, .113, .134)), (.6, (.061, .068, .089)), (1, (.045, .052, .072))),
                      cool=((0, (.150, .118, .124)), (.06, (.165, .138, .150)), (.14, (.140, .132, .152)), (.27, (.100, .103, .125)), (.5, (.062, .069, .090)), (1, (.045, .052, .072))), glow=((9, (.05, .024, .006)),), watts=.22, color=(1, .62, .36), soft=.9, dust=((.60, .52, .46), .011, (.84, .78, .72)), water=.35, stars=0, grey=.70, haze=.50),
    "day": dict(sun=(-.62, .50, .55), hot=((0, (.80, .72, .60)), (.08, (.62, .66, .70)), (.25, (.34, .48, .70)), (.6, (.14, .27, .56)), (1, (.08, .18, .46))), cool=((0, (.62, .60, .56)), (.08, (.50, .57, .66)), (.25, (.28, .42, .64)), (.6, (.12, .24, .52)), (1, (.08, .17, .44))),
                glow=((30, (.25, .22, .16)), (900, (2, 1.8, 1.5)), (16000, (60, 56, 48))), watts=5.0, color=(1, .92, .78), soft=.01, dust=((1, .86, .66), .045), water=.6, stars=0),
    "rain": dict(sun=(-1, .1, .5), hot=((0, (.34, .27, .235)), (.10, (.26, .215, .20)), (.30, (.15, .135, .140)), (.6, (.085, .082, .094)), (1, (.055, .056, .068))), cool=((0, (.34, .27, .235)), (.10, (.26, .215, .20)), (.30, (.15, .135, .140)), (.6, (.085, .082, .094)), (1, (.055, .056, .068))),      # a town under low cloud, which gives back its lamps
                 glow=(), watts=.02, color=(.6, .7, 1), soft=.9, dust=((.75, .72, .70), .010, (.80, .84, .90)), water=.12, stars=0, haze=1.),
    "night": dict(sun=(-.70, .52, .34), hot=((0, (.040, .056, .092)), (.10, (.026, .040, .074)), (.35, (.010, .017, .038)), (1, (.003, .006, .016))), cool=((0, (.018, .024, .042)), (.12, (.012, .018, .036)), (.4, (.005, .009, .022)), (1, (.002, .004, .012))),
                  glow=((40, (.020, .028, .045)), (600, (.10, .13, .18)), (30000, (9, 10, 12))), watts=.85, color=(.56, .70, 1), soft=.01, dust=((.35, .52, 1), .004), water=.10, stars=1),
}


class Graph:
    """Expressions over shader nodes: x.m("ADD", a, b), x.v("SCALE", a), x.mix(f, a, b), x.ramp(f, [(0, colour), (1, colour)])."""
    def __init__(s, tree): s.t = tree
    def n(s, k, *a, out=0, **kw):
        n = s.t.nodes.new(k)
        for q, v in kw.items(): setattr(n, q, v)
        for i, v in enumerate(a): s.put(n.inputs[i], v)
        return n if out is None else n.outputs[out]
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif v is not None: sock.default_value = v
    def m(s, op, a, b=None, c=None): return s.n("ShaderNodeMath", a, b, c, operation=op)
    def v(s, op, a, b=None, out=0): return s.n("ShaderNodeVectorMath", a, b, operation=op, out=out)
    def scale(s, a, k): q = s.v("SCALE", a, out=0); s.put(q.node.inputs[3], k); return q
    def mix(s, f, a, b): n = s.n("ShaderNodeMix", out=None, data_type="RGBA"); s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]
    def ramp(s, f, stops, kind="LINEAR"):
        n = s.n("ShaderNodeValToRGB", f, out=None); n.color_ramp.interpolation = kind; e = n.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1) if len(c) == 3 else c
        return n.outputs[0]


def sky_group(h):
    """The sky as a function of direction: the world uses it, and so does the fog, so far things fade into exactly what is behind them."""
    sun = np.array(h["sun"], float); sun /= np.linalg.norm(sun); g = bpy.data.node_groups.new("Sky", "ShaderNodeTree"); g.interface.new_socket("Dir", in_out="INPUT", socket_type="NodeSocketVector"); g.interface.new_socket("Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    x = Graph(g); d = x.v("NORMALIZE", x.n("NodeGroupInput")); sp = x.n("ShaderNodeSeparateXYZ", d, out=None); up = x.m("MAXIMUM", sp.outputs[2], 0.); flat_ = x.v("NORMALIZE", x.n("ShaderNodeCombineXYZ", sp.outputs[0], sp.outputs[1], 0.)); side = sun * [1, 1, 0]; side /= np.linalg.norm(side)
    toward = x.n("ShaderNodeMapRange", x.v("DOT_PRODUCT", flat_, tuple(side), out=1), -.55, 1., 0., 1., interpolation_type="SMOOTHSTEP"); c = x.mix(toward, x.ramp(up, h["cool"], "B_SPLINE"), x.ramp(up, h["hot"], "B_SPLINE")); near = x.m("MAXIMUM", x.v("DOT_PRODUCT", d, tuple(sun), out=1), 0.)
    for tight, color in h["glow"]: q = x.v("SCALE", color); x.put(q.node.inputs[3], x.m("POWER", near, float(tight))); c = x.v("ADD", c, q)
    if h["stars"]: cell = x.n("ShaderNodeTexVoronoi", d, out=None); cell.inputs["Scale"].default_value = 170; q = x.v("SCALE", (.8, .9, 1)); x.put(q.node.inputs[3], x.m("MULTIPLY", x.m("LESS_THAN", cell.outputs["Distance"], .045), x.m("MULTIPLY", x.m("POWER", up, .5), h["stars"]))); c = x.v("ADD", c, q)
    x.n("NodeGroupOutput", c, out=None); return g


class World:
    low = False                                           # True: the haze is dust over the ground, so what stands in it takes the colour of the horizon at any height
    def __init__(s, hour, sun=None, power=1.):
        """sun: a direction, when the hour's own does not suit the shot. power: how bright the sky and the lamp are."""
        h = s.hour = {**HOURS[hour], **({"sun": sun} if sun else {})}; sc = bpy.context.scene; s.power = power; s.sky = sky_group(h); s.sun = np.array(h["sun"], float); s.sun /= np.linalg.norm(s.sun); s.dust = dict(zip(("glow", "light", "color"), h["dust"])); s.moving = []
        w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True; x = Graph(w.node_tree); q = x.n("ShaderNodeGroup", out=None); q.node_tree = s.sky; x.put(q.inputs[0], x.n("ShaderNodeTexCoord", out=None).outputs["Generated"]); x.put(w.node_tree.nodes["Background"].inputs[0], q.outputs[0]); w.node_tree.nodes["Background"].inputs[1].default_value = power
        l = bpy.data.lights.new("Sun", "SUN"); l.energy, l.color, l.angle = h["watts"] * power, h["color"], h["soft"]; o = put(bpy.data.objects.new("Sun", l)); o.rotation_euler = Vector([-q for q in h.get("lamp", h["sun"])]).to_track_quat("-Z", "Y").to_euler()

    def slide(s, run, n, first=0, ground=()):
        """Moves s.moving, and the pattern of the ground materials made with s.under(), by -run(t)."""
        if not run: return
        for m in ground: vary(m.node_tree.nodes["Run"].outputs[0], "default_value", run, n, first)
        for o in s.moving: vary(o, "location", lambda t: -run(t), n, first, 0)

    @staticmethod
    def under(m):
        """For a ground without end: (graph, position, position that slides with the world)."""
        x = Graph(m.node_tree); pos = x.n("ShaderNodeNewGeometry", out=None).outputs["Position"]; run = x.n("ShaderNodeValue", out=None); run.name = run.label = "Run"; return x, pos, x.v("ADD", pos, x.n("ShaderNodeCombineXYZ", run.outputs[0], 0., 0.))

    def fog(s, m, k=.0042, p=1.25, limit=1.):
        """k: how soon it thickens with distance; limit: the most of it, .16 for a hero who must stay solid."""
        t = m.node_tree; x = Graph(t); out = next(q for q in t.nodes if q.type == "OUTPUT_MATERIAL"); src = out.inputs["Surface"].links[0].from_socket; sp = x.n("ShaderNodeSeparateXYZ", x.scale(x.n("ShaderNodeNewGeometry", out=None).outputs["Incoming"], -1), out=None); g = x.n("ShaderNodeGroup", out=None); g.node_tree = s.sky; x.put(g.inputs[0], x.n("ShaderNodeCombineXYZ", sp.outputs[0], sp.outputs[1], .012 if s.low else x.m("MAXIMUM", sp.outputs[2], .012)))
        far = x.m("POWER", x.m("MULTIPLY", x.n("ShaderNodeCameraData", out=None).outputs[2], k), p); f = x.m("MULTIPLY", x.m("SUBTRACT", 1., x.m("EXPONENT", x.m("MULTIPLY", far, -1.))), limit); t.links.new(x.n("ShaderNodeMixShader", f, src, x.n("ShaderNodeEmission", x.n("ShaderNodeHueSaturation", None, 1 - .42 * s.hour.get("grey", 0), None, None, g.outputs[0]), s.hour.get("haze", .93) * s.power)), out.inputs["Surface"]); return m
