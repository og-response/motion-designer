"""The beast itself, sculpted part by part as a field of distances and turned into meshes: cache/beast.blend. blender -b -P beast.py -- [coarse]
   Units and axes are the rig's: a part runs along +Y from its joint, its back is +Z. Another beast: other sculptures under the same names."""
import bpy, os, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import numpy as np, openvdb, rig
from noise3 import value, fbm, cells
COARSE="coarse" in sys.argv; R=np.random.default_rng(8); A=lambda *v:np.array(v,np.float32)

class Sculpt:
    """Shapes flow into each other over k; each is worked out only in the box it is in."""
    def __init__(s,lo,hi,vox): s.v=vox*(2.2 if COARSE else 1); s.lo=np.float32(lo); s.n=np.ceil((np.float32(hi)-s.lo)/s.v).astype(int); s.D=np.full(s.n,9.,np.float32); s.spikes=[]
    def box(s,lo,hi): a=np.clip(np.floor((np.float32(lo)-s.lo)/s.v).astype(int),0,s.n); b=np.clip(np.ceil((np.float32(hi)-s.lo)/s.v).astype(int),0,s.n); return tuple(slice(p,q) for p,q in zip(a,b))
    def grid(s,b): return np.meshgrid(*[np.float32(np.arange(q.start,q.stop))*s.v+l for q,l in zip(b,s.lo)],indexing="ij",sparse=True)
    def join(s,b,d,k,cut=False):
        o=s.D[b]
        if cut: h=np.clip(.5-.5*(o+d)/k,0,1); s.D[b]=o*(1-h)-d*h+k*h*(1-h)
        else: h=np.clip(.5+.5*(o-d)/k,0,1); s.D[b]=o*(1-h)+d*h-k*h*(1-h)
    def cone(s,a,b,ra,rb,k=.15,cut=False,flat=1.,up=None):
        """A round cone; flat squeezes it along `up`."""
        a,b=A(*a),A(*b); m=max(ra,rb)+k+.1; q=s.box(np.minimum(a,b)-m,np.maximum(a,b)+m); x,y,z=s.grid(q); d=b-a; t=np.clip(((x-a[0])*d[0]+(y-a[1])*d[1]+(z-a[2])*d[2])/max(d@d,1e-9),0,1); e=[x-a[0]-t*d[0],y-a[1]-t*d[1],z-a[2]-t*d[2]]
        if flat!=1: u=A(*up); u/=np.linalg.norm(u); w=e[0]*u[0]+e[1]*u[1]+e[2]*u[2]; e=[c+w*(1/flat-1)*v for c,v in zip(e,u)]
        g=(np.sqrt(e[0]**2+e[1]**2+e[2]**2)-(ra+(rb-ra)*t))*min(flat,1); s.join(q,g,k,cut)
    def ball(s,c,r,k=.3,cut=False): c,r=A(*c),A(*r); q=s.box(c-r-k-.2,c+r+k+.2); x,y,z=s.grid(q); p=[(x-c[0]),(y-c[1]),(z-c[2])]; k0=np.sqrt(sum((v/w)**2 for v,w in zip(p,r))); k1=np.sqrt(sum((v/w**2)**2 for v,w in zip(p,r))); s.join(q,k0*(k0-1)/np.maximum(k1,1e-5),k,cut)
    def spike(s,a,way,long,r,bend=(0,0,0),k=.12,n=5,tip=.012):
        """A horn: thick at its root, bent on the way. Where it is, the surface is horn."""
        p=A(*a); d=A(*way); d/=np.linalg.norm(d); b=A(*bend)
        for i in range(n): q=p+d*long/n; t0,t1=i/n,(i+1)/n; w=lambda t:r*(1-t)**.8+tip; s.cone(p,q,w(t0),w(t1),k if i==0 else .03); s.spikes.append((p.copy(),q.copy(),w(t0),w(t1),t0,t1)); p=q; d=d+b/n; d/=np.linalg.norm(d)
    def warp(s,f): """The whole field, changed where the surface is near."""; i=np.where(np.abs(s.D)<.5); P=np.stack(i,1)*s.v+s.lo; s.D[i]+=np.float32(f(np.float32(P)))
    def mesh(s,name,rough=1.,maw=None):
        g=openvdb.FloatGrid(9.); g.copyFromArray(s.D); v,t,q=g.convertToPolygons(0.,0.); v=np.float32(v)*s.v+s.lo; f=np.concatenate([q,np.c_[t,t[:,-1:]]]) if len(t) else q
        if len(t): raise SystemExit("triangles in "+name)
        def normals(v): a=np.cross(v[f[:,2]]-v[f[:,0]],v[f[:,3]]-v[f[:,1]]); n=np.zeros_like(v); [np.add.at(n,f[:,i],a) for i in range(4)]; return n/np.maximum(np.linalg.norm(n,axis=1),1e-9)[:,None]
        vol=(v[f[:,0]]*np.cross(v[f[:,1]],v[f[:,2]])).sum()+(v[f[:,0]]*np.cross(v[f[:,2]],v[f[:,3]])).sum()
        if vol<0: f=f[:,::-1]
        n=normals(v); horn=np.zeros(len(v),np.float32)
        for a,b,ra,rb,t0,t1 in s.spikes:
            near=np.where((np.abs(v-(a+b)/2)<np.linalg.norm(b-a)/2+ra*1.6).all(1))[0]; d=b-a; t=np.clip((v[near]-a)@d/max(d@d,1e-9),0,1); r=np.linalg.norm(v[near]-a-t[:,None]*d,axis=1); w=ra+(rb-ra)*t; horn[near]=np.maximum(horn[near],np.clip((1.35-r/w)/.3,0,1)*np.clip((t0+(t1-t0)*t)*1.6+.05,0,1))
        # hide: big dents, then plates with seams, then grain; horns have rings instead
        big=fbm(v*1.1,4)*.055; c1,e1=cells(v*A(3.4,3.4,3.4)+.35*np.stack([value(v*2),value(v*2+9),value(v*2+31)],1)); c2,e2=cells(v*9.); scale=np.clip(e1/.16,0,1)**.6; lump=(scale-1)*.045+(.5-c1)*.05+(np.clip(e2/.2,0,1)-1)*.010*scale; scars=-np.clip(fbm(v*A(1.3,3.1,1.3)+40,5,ridged=True)-.52,0,1)*.28; grain=fbm(v*16,3)*.008
        rings=np.zeros(len(v),np.float32)
        h=(1-horn)*(lump+scars)+big*(1-horn*.7)+grain+horn*(fbm(v*A(7,7,7),4)*.016)+rings; v=v+n*(h*rough)[:,None].astype(np.float32); v=v*(rig.BIG if name in("head","jaw","fangl","fangr") else 1); me=bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co",v.ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index",f.ravel().astype(np.int32)); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start",np.arange(0,f.size,4,dtype=np.int32)); me.polygons.foreach_set("use_smooth",np.ones(len(f),bool)); me.update(calc_edges=True)
        n=normals(v); top=np.clip(n[:,2]*.8+.25*fbm(v*2.3+5,4)+.2*(h/.06).clip(-1,0),-1,1); put=lambda k,a:me.attributes.new(k,"FLOAT","POINT").data.foreach_set("value",np.float32(a)); put("horn",horn); put("high",np.clip(h*8+.5,0,1)); put("seam",1-scale*(1-horn)-horn); put("top",top); put("maw",np.zeros(len(v)) if maw is None else maw(v/rig.BIG)); me.materials.append(HIDE); ob=bpy.data.objects.new(name,me); S.collection.objects.link(ob); ob["part"]=name; print(name,len(v)); return ob

bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; HIDE=bpy.data.materials.new("hide"); EYE=bpy.data.materials.new("eye")
def both(f): f(-1); f(1)
def shield():
    s=Sculpt((-5.9,-5.2,-2.6),(5.9,5.0,4.9),.036); s.ball((0,-.4,.1),(4.0,3.9,2.3)); s.ball((0,.9,.9),(3.3,2.6,2.0),.6); both(lambda m:s.ball((m*2.3,1.9,.1),(1.9,1.7,1.5),.5)); s.ball((0,-.1,-.95),(2.75,3.3,1.25),.5); s.ball((0,-.3,.12),(4.55,4.25,.62),.35); s.ball((0,2.2,.25),(3.1,2.0,.75),.35); both(lambda m:s.cone((m*1.2,2.4,1.6),(m*1.7,-3.2,1.5),.62,.35,.5))
    def plates(p):                                                      # four plates one over another, each with a lip
        y=p[:,1]+.10*p[:,0]**2+.12*value(p*1.5); w=((y+4.2)/1.75)%1; lip=np.clip(w*1.12,0,1)**2.2*(1-np.clip((w-.93)/.07,0,1)); up=np.clip((p[:,2]+.2)/.8,0,1); return -(lip*.34-.08)*up-.16*(1-up)*np.clip(1.6-np.abs(p[:,0])*.5,0,1)*np.clip(((y*1.1)%1)*1.1,0,1)**2
    s.warp(plates)
    for i,(y,l) in enumerate(((3.0,1.5),(1.9,2.1),(.6,2.5),(-.7,2.2),(-1.9,1.7),(-2.9,1.1))):       # two rows along the back, and a smaller one between
        both(lambda m:s.spike((m*(1.45-.07*i),y,2.25-.10*abs(i-2)),(m*.38,-.45,1),l*R.uniform(.9,1.1),.34,(m*.1,-.9,.1),.35,7)); s.spike((0,y-.5,2.75-.13*abs(i-2)**1.5),(0,-.6,1),l*.42,.22,(0,-.6,0),.25)
    for i,a in enumerate(np.linspace(-35,200,11)):
        if 60<a<120: continue
        r=np.radians(a); both(lambda m:s.spike((m*3.7*np.cos(r)*1.0,3.3*np.sin(r)-.5,.15),(m*np.cos(r),np.sin(r)*.8,.22),R.uniform(.9,1.5),.30,(0,-.5,.35),.3)) if np.cos(r)>-.05 else None
    for m,x,l in ((-1,1.3,2.6),(1,1.3,2.6),(-1,2.4,1.9),(1,2.4,1.9)): s.spike((m*x,3.2,1.25),(m*.35,1,.55),l,.36,(m*.15,-.3,.9),.4,8)          # the frill over the head
    for _ in range(90): a=R.uniform(0,6.28); q=R.uniform(.3,1)**.6; x,y=3.7*q*np.cos(a),3.4*q*np.sin(a)-.4; z=.25+2.5*np.sqrt(max(1-(x/4.1)**2-((y+.4)/4)**2,0)); s.spike((x,y,z),(x*.2,y*.2-.3,1),R.uniform(.12,.34),R.uniform(.07,.14),(0,-.4,0),.14,3)
    return s.mesh("shield")
def maw(v): return np.float32(np.clip((.9-np.sqrt((v[:,0]/.95)**2+((v[:,2]+.45)/.42)**2))/.25,0,1)*np.clip((3.1-v[:,1])/.3,0,1))
def head():
    s=Sculpt((-2.5,-1.4,-1.6),(2.5,4.3,3.1),.022); s.ball((0,.2,.15),(1.45,1.5,1.05)); s.cone((0,.5,.1),(0,2.55,-.12),1.15,.52,.35,flat=.72,up=(0,0,1)); both(lambda m:s.cone((m*.75,.2,.35),(m*.42,2.3,.12),.52,.22,.25)); both(lambda m:s.cone((m*1.05,-.2,.1),(m*1.0,1.1,-.45),.62,.34,.25))
    both(lambda m:s.cone((m*.50,1.25,.72),(m*1.18,.35,.95),.30,.36,.18)); both(lambda m:s.ball((m*.86,1.25,.34),(.30,.34,.20),.12,True)); both(lambda m:s.ball((m*1.05,.72,.18),(.20,.22,.15),.10,True)); both(lambda m:s.ball((m*.24,2.72,.16),(.09,.2,.07),.08,True))
    s.cone((0,.2,-.72),(0,3.2,-.66),.74,.42,.12,True,flat=.55,up=(0,0,1))      # the mouth
    both(lambda m:s.cone((m*.66,1.52,.50),(m*1.02,1.02,.50),.10,.12,.08)); both(lambda m:s.cone((m*.72,1.54,.14),(m*1.04,1.04,.10),.09,.10,.08))          # lids
    for i in range(9): y=2.72-.23*i; x=.34+.055*i+.012*i*i*.4; both(lambda m:s.spike((m*x,y,-.36-.012*i),(m*.10,.12,-1),(.62 if i in(1,4) else R.uniform(.26,.42)),.085,(-m*.2,-.25,0),.05,4))
    both(lambda m:s.spike((m*.95,-.1,.95),(m*.55,-.7,.75),2.9,.34,(m*.15,-.2,1.2),.3,9)); both(lambda m:s.spike((m*1.25,.1,.45),(m*1,-.55,.25),1.8,.26,(-m*.2,.3,.9),.25,7)); both(lambda m:s.spike((m*1.3,.3,-.15),(m*1,-.4,-.2),1.1,.2,(-m*.2,.5,.3),.2,6)); s.spike((0,2.35,.42),(0,.2,1),.95,.2,(0,-.9,.1),.2,6); s.spike((0,1.5,.78),(0,-.1,1),.5,.16,(0,-.8,0),.18)
    for _ in range(50): a=R.uniform(-1.2,1.2); y=R.uniform(-.6,2.2); w=1.15-.27*y; s.spike((w*np.sin(a),y,.1+.85*np.cos(a)*(1-.2*y)),(np.sin(a),-.3,np.cos(a)),R.uniform(.06,.2),R.uniform(.04,.09),(0,-.5,0),.08,3)
    o=s.mesh("head",.55,maw)
    for m in(-1,1):
        for c,r in(((.80,1.28,.31),.145),((1.0,.76,.16),.09)): bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=r*rig.BIG,location=[q*rig.BIG for q in(m*c[0],c[1],c[2])]); e=bpy.context.object; bpy.ops.object.shade_smooth(); e.data.materials.append(EYE); e["part"]="head"; e.name="eye"
def jaw():
    s=Sculpt((-1.5,-.9,-1.0),(1.5,2.9,1.0),.020); both(lambda m:s.cone((m*.95,0,.05),(m*.34,2.15,0),.30,.20,.15)); s.cone((0,.3,-.12),(0,2.1,-.10),.72,.34,.25,flat=.45,up=(0,0,1)); s.cone((0,.2,.24),(0,2.0,.16),.52,.24,.15,True,flat=.6,up=(0,0,1))
    for i in range(8): y=2.28-.25*i; x=.16+.08*i; both(lambda m:s.spike((m*x,y,.14),(m*.12,.1,1),(.58 if i in(0,3) else R.uniform(.22,.38)),.08,(-m*.2,-.25,0),.05,4))
    for i in range(5): both(lambda m:s.spike((m*(.35+.14*i),1.9-.42*i,-.16),(m*.4,-.3,-1),R.uniform(.2,.5),.11,(0,-.8,.2),.1,4))
    s.cone((0,.2,.06),(0,1.75,.17),.34,.16,.1,flat=.5,up=(0,0,1)); return s.mesh("jaw",.5,lambda v:np.float32(np.clip((.62-.2*v[:,1]-np.abs(v[:,0]))/.15,0,1)*np.clip((v[:,2]+.06)/.1,0,1)))
def fang(m,name): s=Sculpt((-1.5,-.6,-1.1),(1.5,2.9,.8),.018); s.ball((0,0,0),(.42,.5,.38)); s.spike((0,.1,0),(m*.55,1,-.12),2.5,.30,(-m*2.3,.1,-.35),.2,10,.03); [s.spike((m*(.42-.09*i*i*.25),.55+.34*i,-.1),(-m*1,.4,-.1),.2,.07,(0,0,0),.05,3) for i in range(4)]; return s.mesh(name,.5)
def limb(name,l,a,b,mid,spikes,vox=.022,end=None):
    """A leg's or an arm's segment: a knuckle at each end, a swell between, ridges and thorns along the back."""
    s=Sculpt((-1.9,-1.1,-1.7),(1.9,l+1.1,2.3),vox); s.ball((0,0,0),(a*.92,a*.95,a*.92)); s.cone((0,.15,0),(0,l*.42,.06),a*.66,mid,.3); s.cone((0,l*.42,.06),(0,l-.1,0),mid,b*.72,.3)
    if end is None: s.ball((0,l,0),(b*1.0,b*.9,b*.95),.2); s.cone((-b*.95,l,0),(b*.95,l,0),b*.42,b*.42,.1)
    for x in(-.55,.55): s.cone((x*a,.3,a*.45),(x*b,l-.4,b*.55),a*.20,b*.20,.16)
    for i in range(spikes): t=(i+.6)/spikes; w=mid*(1.05-.3*abs(t-.4)); s.spike((R.uniform(-.12,.12),l*t,w*.85),(R.uniform(-.2,.2),.45,1),R.uniform(.45,.95)*mid*1.5,mid*.24,(0,.6,0),.15); both(lambda m:s.spike((m*w*.8,l*(t+.04),.05),(m,.5,.15),R.uniform(.25,.5)*mid*1.3,mid*.16,(0,.5,0),.12,4))
    if end: end(s)
    return s.mesh(name,.8)
def hand():
    s=Sculpt((-2.0,-.9,-1.7),(2.0,5.4,2.0),.026); s.ball((0,0,0),(.66,.7,.62)); s.ball((0,1.35,.05),(1.15,1.5,.98),.45); s.ball((0,1.9,-.25),(.95,1.2,.75),.4)
    P=[(0,1.9,-.42),(0,2.9,-.62),(0,3.8,-.48),(0,4.55,-.08),(0,4.95,.30)]; r=[.70,.55,.40,.22,.03]; [s.cone(P[i],P[i+1],r[i],r[i+1],.2,flat=.8,up=(1,0,0)) for i in range(4)]; s.spikes.append((A(*P[3]),A(*P[4]),.25,.05,.5,1))
    for i in range(9): t=i/8; y=2.3+2.15*t; z=-.10+(-.12 if .1<t<.6 else .05)*1+.30*t**3; s.spike((R.uniform(-.05,.05),y,z),(0,.1,1),R.uniform(.22,.40)*(1.2-.5*t),.15*(1.1-.4*t),(0,-.2,0),.08,3)
    for i in range(6): t=i/5; s.spike((0,.3+2.6*t,-1.0+.25*abs(t-.5)),(0,-.35,-1),.6*R.uniform(.7,1.2),.2,(0,-.6,0),.2,5); both(lambda m:s.spike((m*(1.0-.25*abs(t-.4)),.5+1.7*t,.25),(m,-.3,.5),.5*R.uniform(.6,1.3),.17,(0,-.5,.2),.18,5))
    both(lambda m:s.spike((m*.55,.75,.85),(m*.4,-.5,1),1.1,.24,(0,-.7,0),.25,6)); s.ball((0,1.62,.80),(.5,.42,.35),.12,True); return s.mesh("hand")
def thumb():
    s=Sculpt((-.9,-.8,-1.0),(.9,3.7,1.1),.018); s.ball((0,0,0),(.50,.48,.44)); P=[(0,.1,.05),(0,1.1,.34),(0,2.05,.28),(0,2.8,-.08),(0,3.12,-.42)]; r=[.46,.42,.30,.16,.02]; [s.cone(P[i],P[i+1],r[i],r[i+1],.18,flat=.8,up=(1,0,0)) for i in range(4)]; s.spikes.append((A(*P[3]),A(*P[4]),.2,.04,.5,1))
    for i in range(7): t=i/6; s.spike((0,.75+1.85*t,-.02+.12*np.sin(t*3)-.25*t**3),(0,0,-1),R.uniform(.2,.34)*(1.2-.5*t),.12*(1.1-.4*t),(0,-.2,0),.06,3)
    for i in range(4): s.spike((0,.3+.6*i,.55+.08*np.sin(i)),(0,-.4,1),R.uniform(.3,.55),.14,(0,-.5,0),.14,4)
    return s.mesh("thumb",.7)
def tail(i):
    w=1-.22*i; s=Sculpt((-4.2*w,-2.6,-2.1),(4.2*w,1.2,3.6),.04); s.ball((0,-.6,0),(2.9*w,1.5,1.7*w)); s.ball((0,-.9,.5*w),(2.3*w,1.25,1.6*w),.3); both(lambda m:s.spike((m*2.6*w,-.9,0),(m,-.7,.1),1.3*w,.3,(0,-.6,.2),.3)); both(lambda m:s.spike((m*.9*w,-.9,1.7*w),(m*.35,-.6,1),1.5*w,.28,(0,-.8,0),.3,6)); return s.mesh(f"tail{i}")
shield(); head(); jaw(); fang(-1,"fangl"); fang(1,"fangr"); hand(); thumb(); [tail(i) for i in range(3)]
limb("arm",rig.ARM,.80,.72,.74,4); limb("fore",rig.FORE,.72,.66,.92,5); limb("thigh",rig.THIGH,.62,.5,.56,4)
def claw(s): s.spike((0,rig.SHIN-2.2,0),(0,1,0),2.25,.30,(0,0,-.10),.2,8,.03); both(lambda m:s.spike((m*.18,rig.SHIN-1.9,.1),(m*.5,1,.2),.8,.13,(0,.3,-.4),.12,5))
limb("shin",rig.SHIN,.5,.34,.44,6,end=claw)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("cache/beast.blend")); print("DONE",sum(len(o.data.vertices) for o in S.objects),"points")
