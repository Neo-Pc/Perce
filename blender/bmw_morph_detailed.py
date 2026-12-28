"""Original procedural M3-inspired E36/E46 coupe transformation. No external meshes/logos.
Units in metres, car points along -X. Every panel morph uses matching vertices.
"""
import argparse, math, sys, json
from pathlib import Path
import bpy
from mathutils import Vector

def arg():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--frames",type=int,default=120)
    p.add_argument("--width",type=int,default=640)
    p.add_argument("--height",type=int,default=360)
    p.add_argument("--samples",type=int,default=12)
    return p.parse_args(sys.argv[sys.argv.index("--")+1:])

def mat(name,c,rough=.35,metal=0,emit=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*c,1)
    b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    if emit: b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=emit
    return m

def key(obj,prop,start,end,v1,v2):
    setattr(obj,prop,v1);obj.keyframe_insert(data_path=prop,frame=1)
    obj.keyframe_insert(data_path=prop,frame=start)
    setattr(obj,prop,v2);obj.keyframe_insert(data_path=prop,frame=end)
    obj.keyframe_insert(data_path=prop,frame=N)

def timing(delay=0):
    return max(2,round(N*(.20+delay))),min(N-1,round(N*(.75+delay/2)))

def morph(name,a,b,faces,material,smooth=False,delay=0,solid=0,bevel=0):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(a,[],faces);mesh.update()
    o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);o.data.materials.append(material)
    if smooth:
        for p in mesh.polygons:p.use_smooth=True
    if a!=b:
        o.shape_key_add(name="E36");k=o.shape_key_add(name="E46")
        for i,v in enumerate(b):k.data[i].co=v
        start,end=timing(delay)
        k.value=0;k.keyframe_insert(data_path="value",frame=1);k.keyframe_insert(data_path="value",frame=start)
        k.value=1;k.keyframe_insert(data_path="value",frame=end);k.keyframe_insert(data_path="value",frame=N)
    if solid:
        s=o.modifiers.new("Panel thickness","SOLIDIFY");s.thickness=solid
    if bevel:
        s=o.modifiers.new("Edge rounding","BEVEL");s.width=bevel;s.segments=2
    return o

def patch(name,a,b,material,delay=0,solid=.01,bevel=.012):
    return morph(name,a,b,[tuple(range(len(a)))],material,False,delay,solid,bevel)

def profile(points,x):
    if x<=points[0][0]:return points[0][1]
    if x>=points[-1][0]:return points[-1][1]
    for (a,v),(b,w) in zip(points,points[1:]):
        if a<=x<=b:return v+(w-v)*(x-a)/(b-a)
    raise RuntimeError(x)

def sideprofile(g,x,z):
    return .86 + (0.03 if g else 0) + (0.048 if g else .018)*max(math.exp(-((x+1.35)/.48)**2),math.exp(-((x-1.37)/.48)**2))

def body(g):
    # Dense longitudinal sections include wheel-arch boundary points.
    top=[(-2.20,.82),(-2.10,.88),(-1.83,.93),(-1.32,.96),(-.78,1.00),(-.35,1.01),(.40,.98),(1.05,.94),(1.80,.91),(2.12,.87),(2.19,.76)]
    if g:top=[(-2.26,.82),(-2.15,.86),(-1.9,.92),(-1.35,1.00),(-.72,1.03),(-.35,1.02),(.4,1.00),(1.1,.98),(1.84,.93),(2.14,.86),(2.23,.75)]
    out=[];steps=88
    xmin,xmax=top[0][0],top[-1][0]
    for i in range(steps+1):
        x=xmin+(xmax-xmin)*i/steps;z=profile(top,x)
        w=sideprofile(g,x,z)
        taper=1-.12*(max(0,abs(x)-1.77)/.50)**(1.3 if g else 2.0)
        w*=max(.82,taper)
        if abs(x)>2.04:z-=.015
        arch=.20
        for c in (-1.35,1.37):
            r=.375+(.026 if g else 0)
            dx=x-c
            if abs(dx)<r:arch=max(arch,.33+math.sqrt(max(0,r*r-dx*dx)))
        # shoulder, vertical flank, inward underside, symmetric opposite.
        shoulder=z-.08 if g else z-.065
        hump=(.055 if g else 0)*math.exp(-((x+1.22)/.63)**4)
        section=[(0,z+hump),(.44*w,z+.006+hump*.30),(.80*w,z-.014),(.955*w,shoulder), (w,max(arch+.022,z-.24)),(.975*w,max(arch,z-.40)),(.91*w,arch),(.76*w,.20),(0,.19),(-.76*w,.20),(-.91*w,arch),(-.975*w,max(arch,z-.40)),(-w,max(arch+.022,z-.24)),(-.955*w,shoulder),(-.80*w,z-.014),(-.44*w,z+.006+hump*.30)]
        out.extend((x,y,zz) for y,zz in section)
    faces=[];m=16
    for i in range(steps):
        for j in range(m):faces.append((i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j))
    faces.extend([tuple(reversed(range(m))),tuple(steps*m+j for j in range(m))])
    return out,faces

def rounded_rect(cy,cz,w,h,x,r=.035,slant=0):
    pts=[]
    for y,z,angle in [(cy+w/2-r,cz+h/2-r,0),(cy-w/2+r,cz+h/2-r,90),(cy-w/2+r,cz-h/2+r,180),(cy+w/2-r,cz-h/2+r,270)]:
        for k in range(5):
            a=math.radians(angle+k*90/4);yy=y+r*math.cos(a);zz=z+r*math.sin(a)
            pts.append((x+slant*abs(yy),yy,zz))
    return pts

def cylinder(name,loc,radius,depth,material,axis='Y',vertices=56):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=radius,depth=depth,location=loc, rotation=(math.pi/2,0,0) if axis=='Y' else (0,math.pi/2,0))
    o=bpy.context.object;o.name=name;o.data.materials.append(material)
    for p in o.data.polygons:p.use_smooth=True
    b=o.modifiers.new('Small chamfer','BEVEL');b.width=.009;b.segments=2
    o.modifiers.new('Normals','WEIGHTED_NORMAL')
    return o

def torus(name,loc,major,minor,material,axis='Y'):
    bpy.ops.mesh.primitive_torus_add(major_segments=64,minor_segments=16,major_radius=major,minor_radius=minor,location=loc,rotation=(math.pi/2,0,0) if axis=='Y' else (0,math.pi/2,0))
    o=bpy.context.object;o.name=name;o.data.materials.append(material)
    for p in o.data.polygons:p.use_smooth=True
    return o

def panel_box(name,loc,scale,material,loc2=None,scale2=None,delay=0,rounding=.02):
    bpy.ops.mesh.primitive_cube_add(size=2,location=loc)
    o=bpy.context.object;o.name=name;o.scale=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(material)
    b=o.modifiers.new("Round edges","BEVEL");b.width=rounding;b.segments=3
    o.modifiers.new("Normals","WEIGHTED_NORMAL")
    start,end=timing(delay)
    if loc2:key(o,"location",start,end,loc,loc2)
    if scale2:key(o,"scale",start,end,(1,1,1),tuple(b/a for a,b in zip(scale,scale2)))
    return o

def cabin_points(g):
    if not g:return [(-.83,.77,.99),(-.49,.625,1.31),(-.28,.605,1.39),(.48,.60,1.39),(.75,.615,1.32),(1.25,.78,.96)]
    return [(-.80,.79,1.02),(-.47,.65,1.32),(-.22,.62,1.41),(.45,.62,1.41),(.76,.65,1.32),(1.25,.79,.99)]

def cabin_mesh(g):
    sections=cabin_points(g);v=[]
    for x,w,z in sections:
        belt=.96 if not g else .99
        v.extend([(x,-w,belt),(x,-w*.95,z-.04),(x,-w*.81,z),(x,0,z+.025),(x,w*.81,z),(x,w*.95,z-.04),(x,w,belt)])
    faces=[]
    for i in range(len(sections)-1):
        for j in range(6):faces.append((i*7+j,i*7+j+1,(i+1)*7+j+1,(i+1)*7+j))
    faces.append(tuple(range(7)));faces.append(tuple(reversed(range(35,42))))
    return v,faces

def window_side(g,s,which):
    # Dark glazing overlays cabin sides; body-colored B- and C-pillars remain.
    if not g:
        if which==0:p=[(-.745,.775,1.005),(-.46,.60,1.305),(.15,.59,1.324),(.15,.72,1.007)]
        else:p=[(.20,.72,1.007),(.20,.59,1.324),(.63,.60,1.29),(1.09,.765,1.004)]
    else:
        if which==0:p=[(-.72,.80,1.034),(-.44,.63,1.32),(.11,.62,1.345),(.11,.75,1.034)]
        else:p=[(.17,.75,1.034),(.17,.62,1.345),(.63,.64,1.30),(1.10,.785,1.033)]
    # place on outside along sloping cabin.
    return [(x,s*(abs(y)+.008),z) for x,y,z in p]

def glass_front(g,rear=False):
    p=cabin_points(g)
    if rear:
        a,b=p[4],p[5]
        return [(a[0]+.018,-a[1]*.83,a[2]-.01),(a[0]+.018,a[1]*.83,a[2]-.01),(b[0]+.012,b[1]*.86,b[2]+.025),(b[0]+.012,-b[1]*.86,b[2]+.025)]
    a,b=p[0],p[1]
    return [(a[0]-.009,-a[1]*.89,a[2]+.026),(a[0]-.009,a[1]*.89,a[2]+.026),(b[0]-.012,b[1]*.85,b[2]+.011),(b[0]-.012,-b[1]*.85,b[2]+.011)]

def wheel(x,s):
    y=s*.856;oldR=.323;newR=.331;start,end=timing(.045)
    # Rounded tire with sidewalls and cylindrical tread.
    tire=torus("Tire",(x,y,oldR),.242,.081,rubber)
    key(tire,"location",start,end,(x,y,oldR),(x,s*.91,newR))
    key(tire,"scale",start,end,(1,1,1),(1.025,1.17,1.025))
    outer=y+s*.081
    rim=cylinder("Alloy rim",(x,outer,oldR),.238,.035,alloy)
    key(rim,"location",start,end,(x,outer,oldR),(x,s*.997,newR))
    # Dark recessed center and brake disc.
    dark=cylinder("Rim inset",(x,outer+s*.021,oldR),.215,.008,black)
    key(dark,"location",start,end,(x,outer+s*.021,oldR),(x,s*1.018,newR))
    disc=cylinder("Brake disc",(x,outer+s*.026,oldR),.165,.009,steel)
    key(disc,"location",start,end,(x,outer+s*.026,oldR),(x,s*1.023,newR))
    ring=torus("Rim lip",(x,outer+s*.030,oldR),.221,.013,chrome)
    key(ring,"location",start,end,(x,outer+s*.030,oldR),(x,s*1.027,newR))
    hub=cylinder("Hub",(x,outer+s*.043,oldR),.062,.018,alloy)
    key(hub,"location",start,end,(x,outer+s*.043,oldR),(x,s*1.04,newR))
    for j in range(5):
        for d in (-1,1):
            angle=2*math.pi*j/5+d*.09
            # Geometry of five split spokes, widening into ten distinct E46 spokes.
            def spoke(g):
                R=.211 if not g else .214; r=.052; a=2*math.pi*j/5+d*(.105 if not g else .17)
                oo=(outer+s*.041) if not g else s*1.036
                zz=oldR if not g else newR
                return [(x+rr*math.cos(a+off),oo,zz+rr*math.sin(a+off)) for rr,off in [(r,-.15),(R,-.052),(R,.052),(r,.15)]]
            patch("Forged spoke",spoke(0),spoke(1),alloy,.045,.013,.004)
    # brake caliper and five wheel bolts.
    cal=panel_box("Caliper",(x+.12,outer+s*.034,oldR+.07),(.045,.018,.080),caliper,(x+.12,s*1.030,newR+.07),rounding=.017,delay=.045)
    for j in range(5):
        a=j*2*math.pi/5
        bolt=cylinder("Lug bolt",(x+.043*math.cos(a),outer+s*.058,oldR+.043*math.sin(a)),.009,.008,chrome,vertices=12)
        key(bolt,"location",start,end,tuple(bolt.location),(x+.043*math.cos(a),s*1.055,newR+.043*math.sin(a)))

def front():
    for s in (-1,1):
        # double kidney grilles and inset slats.
        cy=s*.175
        a=rounded_rect(cy,.745,.285,.205,-2.208,.028,.03)
        b=rounded_rect(s*.183,.755,.31,.215,-2.268,.038,.045)
        patch("Kidney chrome outer",a,b,chrome,-.02,.022,.006)
        a=rounded_rect(cy,.745,.245,.166,-2.225,.021,.03)
        b=rounded_rect(s*.183,.755,.267,.177,-2.286,.028,.045)
        patch("Kidney recessed grille",a,b,black,-.02,.012,.004)
        for j in range(9):
            ya=cy-.108+j*.027;yb=s*.183-.118+j*.0295
            patch("Vertical kidney slat",[(-2.238,ya,.667),(-2.238,ya+.009,.667),(-2.225,ya+.009,.823),(-2.225,ya,.823)],[(-2.301,yb,.672),(-2.301,yb+.010,.672),(-2.288,yb+.010,.838),(-2.288,yb,.838)],steel,-.02,.006,.003)
        # lamp housings: rectangular E36, sweeping curved polygon E46.
        def hp(g):
            if not g: yz=[(.36,.837),(.77,.837),(.81,.80),(.80,.675),(.38,.675),(.36,.71)]
            else: yz=[(.36,.845),(.81,.865),(.86,.81),(.81,.67),(.60,.664),(.36,.72)]
            return [((-2.242 if not g else -2.306)+.018*(abs(y)/.86)**2,s*y,z) for y,z in yz]
        patch("Headlamp housing",hp(0),hp(1),black,-.015,.028,.012)
        for j in range(2):
            a=.47+j*.205;b=.48+j*.22
            lens=cylinder("Projector lens",(-2.277+.018*(a/.86)**2,s*a,.755),.068,.022,lensmat,axis='X',vertices=40)
            start,end=timing(-.015)
            key(lens,"location",start,end,tuple(lens.location),(-2.342+.018*(b/.86)**2,s*b,.758))
            ring=torus("Projector chrome",(-2.290+.018*(a/.86)**2,s*a,.755),.068,.008,chrome,axis='X')
            key(ring,"location",start,end,tuple(ring.location),(-2.354+.018*(b/.86)**2,s*b,.758))
        # Thin optical cover sits ahead of lens assembly, not an exposed pair of circular lamps.
        aa=hp(0);bb=hp(1)
        patch("Headlamp optical glass",[(x-.065,y,z) for x,y,z in aa],[(x-.065,y,z) for x,y,z in bb],cover,-.015,.002,.003)
        patch("Clear headlamp lip", [(-2.271+.018*(y/.86)**2,s*y,z) for y,z in [(.37,.833),(.77,.833),(.795,.807),(.79,.792),(.37,.799)]],[(-2.332+.018*(y/.86)**2,s*y,z) for y,z in [(.37,.842),(.81,.862),(.85,.823),(.79,.804),(.37,.812)]],lensmat,-.01,.006,.004)
        # Amber indicator corner goes white on later car via narrow chrome detail, no fake text/logo.
        patch("Turn indicator",[(-2.253,s*.78,.835),(-2.243,s*.825,.816),(-2.243,s*.83,.693),(-2.253,s*.78,.695)],[(-2.322,s*.81,.86),(-2.297,s*.87,.819),(-2.296,s*.86,.691),(-2.323,s*.81,.682)],amber,-.02,.014,.006)
        # Side lower intakes and fog lamps.
        patch("Side intake",rounded_rect(s*.67,.39,.29,.19,-2.255,.025,.03),rounded_rect(s*.67,.40,.34,.23,-2.319,.032,.03),black,.025,.012,.006)
        fog=cylinder("Fog lens",(-2.25,s*.70,.39),.057,.025,lensmat,axis='X')
        start,end=timing(.025);key(fog,"location",start,end,tuple(fog.location),(-2.315,s*.72,.40))
    patch("Central lower intake",rounded_rect(0,.37,.87,.20,-2.215,.025,0),rounded_rect(0,.38,1.07,.26,-2.28,.04,0),black,.026,.015,.006)
    for j in range(4):
        panel_box("Lower intake horizontal slat",(-2.232,0,.303+j*.045),(.008,.410,.006),steel,(-2.294,0,.29+j*.063),(.008,.50,.006),.026,rounding=.003)

def trim():
    for s in (-1,1):
        for j in (0,1):
            patch("Side window",window_side(0,s,j),window_side(1,s,j),glass,-.02,.009,.009)
        # door lower cutline and handle, slight flare curve.
        panel_box("Door sill",(.05,s*.855,.29),(.77,.029,.035),paint,(.05,s*.907,.28),(.79,.034,.045),.024)
        panel_box("Belt trim E36→E46",(.12,s*.884,.70),(.88,.017,.024),rubber,(.12,s*.925,.71),(.88,.014,.010),.025,rounding=.012)
        panel_box("Door handle",(.52,s*.876,.883),(.095,.018,.022),rubber,(.56,s*.908,.913),(.085,.021,.022),.02,rounding=.012)
        # Fine door seams and front panel break define separate body components.
        for x in (-.58,.81):
            aa=[(x,s*.885,.88),(x+.008,s*.885,.88),(x+.008,s*.883,.38),(x,s*.883,.38)]
            bb=[(x+.035,s*.918,.92),(x+.043,s*.918,.92),(x+.043,s*.919,.37),(x+.035,s*.919,.37)]
            patch("Door panel gap",aa,bb,rubber,.02,.004,0)
        panel_box("Mirror mount",(-.57,s*.76,1.08),(.092,.075,.035),rubber,(-.54,s*.779,1.09),rounding=.02)
        panel_box("Mirror shell",(-.58,s*.98,1.10),(.125,.121,.075),paint,(-.53,s*1.015,1.12),(.135,.115,.070),.015,rounding=.055)
        # Fender vents reveal via scale animation using same location.
        gill=panel_box("Fender gill",(-.95,s*.890,.83),(.07,.012,.035),black,(-.91,s*.95,.85),rounding=.014); k1,k2=timing(.03); key(gill,"scale",k1,k2,(.001,.001,.001),(1.6,1.05,1.3))
        for j in range(3):
            fin=panel_box("Fender vent fin",(-.985+j*.055,s*.905,.83),(.009,.010,.023),chrome,(-.975+j*.055,s*.966,.85),rounding=.005); key(fin,"scale",k1,k2,(.001,.001,.001),(1,1,1.3))
        # rear lamp red/silver panels.
        patch("Tail lamp",[(2.13,s*.40,.82),(2.10,s*.79,.82),(2.10,s*.79,.64),(2.13,s*.40,.64)],[(2.23,s*.40,.85),(2.16,s*.84,.84),(2.16,s*.84,.64),(2.23,s*.42,.65)],red,.018,.02,.018)
        patch("Tail reverse light",[(2.15,s*.42,.72),(2.12,s*.67,.72),(2.12,s*.67,.68),(2.15,s*.42,.68)],[(2.25,s*.43,.745),(2.18,s*.74,.745),(2.18,s*.74,.695),(2.25,s*.43,.695)],lensmat,.018,.012,.006)
        for d in (-1,1):
            pipe=cylinder("Exhaust tip",(2.22,s*.58+d*.064,.31),.052,.17,chrome,axis='X')
            inner=cylinder("Exhaust opening",(2.313,s*.58+d*.064,.31),.039,.009,black,axis='X')
            start,end=timing(.04)
            if s==1:
                key(pipe,"scale",start,end,(.001,.001,.001),(1,1,1));key(inner,"scale",start,end,(.001,.001,.001),(1,1,1))
            else:
                key(pipe,"location",start,end,tuple(pipe.location),(2.27,s*.59+d*.064,.31));key(inner,"location",start,end,tuple(inner.location),(2.363,s*.59+d*.064,.31))
    patch("Windscreen",glass_front(0),glass_front(1),glass,-.02,.009,.008)
    patch("Rear windscreen",glass_front(0,True),glass_front(1,True),glass,-.02,.009,.008)

def area(name,location,power,size,color,target=(0,0,.6),shape='DISK',size_y=None):
    data=bpy.data.lights.new(name,"AREA");data.energy=power;data.shape=shape;data.size=size;data.color=color
    if size_y is not None:data.size_y=size_y
    o=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(o);o.location=location;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    return o

a=arg();N=a.frames
if N<3 or N>600 or a.width<64 or a.width>1920 or a.height<64 or a.height>1080 or a.width%2 or a.height%2:raise ValueError("Invalid resource limits")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
paint=mat("Titanium silver to deep silver-blue metallic",(.22,.31,.43),.24,.72)
bsdf=paint.node_tree.nodes.get('Principled BSDF');base=bsdf.inputs['Base Color'];base.default_value=(.24,.28,.34,1);base.keyframe_insert(data_path='default_value',frame=1);base.keyframe_insert(data_path='default_value',frame=round(N*.2));base.default_value=(.025,.15,.38,1);base.keyframe_insert(data_path='default_value',frame=round(N*.75));base.keyframe_insert(data_path='default_value',frame=N)
glass=mat("Deep tinted glazing",(.019,.032,.047),.16,.52)
rubber=mat("Tire compound",(.018,.021,.023),.60,.05)
black=mat("Intake black",(.008,.009,.011),.48,.10)
alloy=mat("Machined alloy",(.51,.58,.67),.24,.85)
chrome=mat("Polished metal",(.72,.76,.80),.16,.95)
steel=mat("Brushed steel",(.25,.28,.32),.34,.75)
caliper=mat("Brake caliper",(.39,.025,.035),.36,.40)
lensmat=mat("Headlamp clear",(.72,.80,.86),.14,.28,.17)
cover=bpy.data.materials.new("Headlamp clear optical cover");cover.use_nodes=True
nodes=cover.node_tree.nodes;links=cover.node_tree.links;nodes.clear()
out=nodes.new("ShaderNodeOutputMaterial");transparent=nodes.new("ShaderNodeBsdfTransparent");gloss=nodes.new("ShaderNodeBsdfGlossy");gloss.inputs["Color"].default_value=(.85,.94,1,1);gloss.inputs["Roughness"].default_value=.12
mix=nodes.new("ShaderNodeMixShader");mix.inputs[0].default_value=.12;links.new(transparent.outputs[0],mix.inputs[1]);links.new(gloss.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],out.inputs[0])
amber=mat("Indicator amber",(.68,.22,.025),.20,.2,.04)
red=mat("Rear red optics",(.49,.012,.016),.19,.30,.04)
v1,fac=body(0);v2,_=body(1)
morph("Continuous body shell",v1,v2,fac,paint,True,0)
v1,fac=cabin_mesh(0);v2,_=cabin_mesh(1)
morph("Roof and cabin frame",v1,v2,fac,paint,True,-.008)
for x in (-1.35,1.37):
    for s in (-1,1):wheel(x,s)
front();trim()
# floor studio and photometric softboxes
bpy.ops.mesh.primitive_plane_add(size=200)
ground=bpy.context.object;ground.name="Studio floor";ground.data.materials.append(mat("Graphite studio",(.027,.032,.045),.31,.14))
area("Large overhead softbox",(0,0,5),1100,5.5,(.90,.94,1),shape='RECTANGLE',size_y=3.0)
area("Front key",(-4,-4,3.8),1050,3.8,(.94,.97,1),target=(-1.0,0,.7),shape='RECTANGLE',size_y=2)
area("Long side strip",(0,-4,2.4),650,5,(.68,.78,1),shape='RECTANGLE',size_y=.65)
area("Warm rear rim",(2.5,3.2,3.3),950,3.4,(1,.79,.54),shape='RECTANGLE',size_y=1.5)
world=bpy.data.worlds.new("Soft studio ambient");world.use_nodes=True;world.node_tree.nodes["Background"].inputs[0].default_value=(.16,.18,.22,1);world.node_tree.nodes["Background"].inputs[1].default_value=.32;sc.world=world
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.lens=48;sc.camera=cam
for frame in range(1,N+1, max(1,N//30)):
    u=(frame-1)/max(1,N-1);angle=math.radians(-144+14*u);radius=7.6
    cam.location=(math.cos(angle)*radius,math.sin(angle)*radius,2.5+.22*math.sin(math.pi*u))
    cam.rotation_euler=(Vector((0,0,.70))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert(data_path="location",frame=frame);cam.keyframe_insert(data_path="rotation_euler",frame=frame)
cam.location=(math.cos(math.radians(-130))*7.6,math.sin(math.radians(-130))*7.6,2.5);cam.rotation_euler=(Vector((0,0,.70))-cam.location).to_track_quat('-Z','Y').to_euler();cam.keyframe_insert(data_path="location",frame=N);cam.keyframe_insert(data_path="rotation_euler",frame=N)
sc.render.engine="CYCLES";sc.cycles.device="CPU";sc.cycles.samples=a.samples;sc.cycles.use_denoising=False;sc.cycles.max_bounces=4;sc.cycles.diffuse_bounces=2;sc.cycles.glossy_bounces=2;sc.render.resolution_x=a.width;sc.render.resolution_y=a.height;sc.render.resolution_percentage=100;sc.render.fps=60;sc.frame_start=1;sc.frame_end=N;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB";sc.render.filepath="//frames/frame_";sc.frame_set(1)
a.out.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(a.out.resolve()));print("BMW_MORPH_SCENE_OK",len(sc.objects),N)
