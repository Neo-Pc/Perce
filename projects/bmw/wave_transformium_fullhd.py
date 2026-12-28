"""Original programmable-metal transformation study.
E36: whega / Thingiverse 5087425, CC BY 4.0.
E46: Lexyc16 / Sketchfab a067132c75f5456daa4f60c4001337d7, CC BY-NC 4.0.
Technique: surface-sampled matter, coherent cubic trajectories, sparse traveling filaments,
continuous front-to-rear conversion wave with local tumbling plates. No film assets or footage.
"""
import bpy,math,sys
import numpy as np
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT))
from e36_continuous_material import apply as finish_e36
sc=bpy.context.scene
params=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
N=int(params[0]) if params else 180
W=int(params[1]) if len(params)>1 else 960
H=int(params[2]) if len(params)>2 else 540
S=int(params[3]) if len(params)>3 else 10
COUNT=int(params[4]) if len(params)>4 else 22000
rng=np.random.default_rng(20261228)
E36=[o for o in sc.objects if o.type=='MESH' and o.name.startswith('E36_')]
E46=[o for o in sc.objects if o.type=='MESH' and o not in E36 and o.name!='Studio graphite']
for o in E36+E46:o.hide_render=False;o.hide_viewport=False
sc.frame_set(1);bpy.context.view_layer.update()
finish_e36(E36)
# Improve studio paint / glass and remove hard overexposure.
for m in bpy.data.materials:
    if not m.use_nodes:continue
    bs=m.node_tree.nodes.get('Principled BSDF')
    if not bs:continue
    if m.name=='Material_Studio':
        bs.inputs['Base Color'].default_value=(.025,.063,.17,1);bs.inputs['Metallic'].default_value=.60;bs.inputs['Roughness'].default_value=.30;bs.inputs['Coat Weight'].default_value=.15;bs.inputs['Coat Roughness'].default_value=.30
    elif m.name in ('Material.006_Studio','Material.007_Studio'):
        bs.inputs['Base Color'].default_value=(.014,.024,.036,1);bs.inputs['Metallic'].default_value=.05;bs.inputs['Roughness'].default_value=.38;bs.inputs['Specular IOR Level'].default_value=.24;bs.inputs['Coat Weight'].default_value=.03;bs.inputs['Transmission Weight'].default_value=.10
    elif m.name=='wheel metal.002_Studio':
        bs.inputs['Roughness'].default_value=.30;bs.inputs['Metallic'].default_value=.78
    elif m.name=='Studio graphite':
        bs.inputs['Base Color'].default_value=(.032,.036,.044,1);bs.inputs['Roughness'].default_value=.64
for o in sc.objects:
    if o.type=='LIGHT':o.data.energy*=.36 if 'overhead' in o.name.lower() else .72
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.045,.05,.06,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.58
wn=sc.world.node_tree.nodes;wl=sc.world.node_tree.links;original=wn['Background'];wo=wn.get('World Output');dark=wn.new('ShaderNodeBackground');dark.inputs[0].default_value=(.008,.009,.012,1);dark.inputs[1].default_value=.28
lightpath=wn.new('ShaderNodeLightPath');wmix=wn.new('ShaderNodeMixShader');wl.new(lightpath.outputs['Is Camera Ray'],wmix.inputs[0]);wl.new(original.outputs[0],wmix.inputs[1]);wl.new(dark.outputs[0],wmix.inputs[2]);wl.new(wmix.outputs[0],wo.inputs['Surface'])
# Retain intact endpoint surfaces. A small spatial noise modulation breaks
# the advancing disassembly/assembly fronts into fine irregular pieces.
def animate_progress(node,nt):
    for frame,t in [(1,0),(N,1)]:
        node.outputs[0].default_value=t;node.outputs[0].keyframe_insert(data_path='default_value',frame=frame)
    if nt.animation_data and nt.animation_data.action:
        for f in nt.animation_data.action.fcurves:
            for k in f.keyframe_points:k.interpolation='LINEAR'
def apply_clip(base,arrival):
    m=base.copy();m.name=('ASSEMBLY_' if arrival else 'DISASSEMBLY_')+base.name
    nt=m.node_tree;nd=nt.nodes;lk=nt.links
    output=next(n for n in nd if n.type=='OUTPUT_MATERIAL')
    old=output.inputs['Surface'].links[0].from_socket;lk.remove(output.inputs['Surface'].links[0])
    geom=nd.new('ShaderNodeNewGeometry');sep=nd.new('ShaderNodeSeparateXYZ');lk.new(geom.outputs['Position'],sep.inputs[0])
    val=nd.new('ShaderNodeValue');val.label='Timeline progress';animate_progress(val,nt)
    def f(op,a,b):
        n=nd.new('ShaderNodeMath');n.operation=op
        for i,v in enumerate((a,b)):
            if isinstance(v,(float,int)):n.inputs[i].default_value=v
            else:lk.new(v,n.inputs[i])
        return n.outputs[0]
    yy=f('MULTIPLY',f('ADD',sep.outputs['Y'],2.4),1/4.8)
    noise=nd.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=19;noise.inputs['Detail'].default_value=2;lk.new(geom.outputs['Position'],noise.inputs['Vector'])
    variation=f('MULTIPLY',f('SUBTRACT',noise.outputs['Fac'],.5),.036)
    deadline=f('ADD',f('ADD',f('MULTIPLY',yy,.57),.29 if arrival else .15),variation)
    visible=f('GREATER_THAN' if arrival else 'LESS_THAN',val.outputs[0],deadline)
    trans=nd.new('ShaderNodeBsdfTransparent')
    mix=nd.new('ShaderNodeMixShader');lk.new(visible,mix.inputs[0]);lk.new(trans.outputs[0],mix.inputs[1]);lk.new(old,mix.inputs[2]);lk.new(mix.outputs[0],output.inputs['Surface'])
    return m

# Surface sampling from actual geometry; retain area-weighted distribution.
def sample(objs,num):
    verts=[];areas=[];tris=[];iswheel=[]
    for o in objs:
        me=o.data;me.calc_loop_triangles()
        V=np.array([tuple(o.matrix_world@v.co) for v in me.vertices],dtype=np.float32)
        T=np.array([tuple(t.vertices) for t in me.loop_triangles],dtype=np.int32)
        if not len(T):continue
        tri=V[T];ar=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)*.5
        keep=ar>1e-10
        tris.append(tri[keep]);areas.append(ar[keep]);iswheel.append(np.full(keep.sum(),'wheel' in o.name.lower() or 'brake' in o.name.lower()))
    tris=np.concatenate(tris);areas=np.concatenate(areas);iswheel=np.concatenate(iswheel)
    idx=rng.choice(len(areas),size=num,p=areas/areas.sum())
    uu=rng.random(num);vv=rng.random(num);q=np.sqrt(uu)
    P=(1-q)[:,None]*tris[idx,0]+(q*(1-vv))[:,None]*tris[idx,1]+(q*vv)[:,None]*tris[idx,2]
    nor=np.cross(tris[idx,1]-tris[idx,0],tris[idx,2]-tris[idx,0]);nor/=np.maximum(np.linalg.norm(nor,axis=1)[:,None],1e-6)
    return P.astype(np.float32),nor.astype(np.float32),iswheel[idx]
def morton(P):
    K=np.clip(((P-np.array([-1.2,-2.5,0]))/np.array([2.4,5,1.7])*127).astype(np.int32),0,127)
    z=np.zeros(len(K),np.int64)
    for i in range(7):
        z|=((K[:,0]>>i)&1).astype(np.int64)<<(3*i)
        z|=((K[:,1]>>i)&1).astype(np.int64)<<(3*i+1)
        z|=((K[:,2]>>i)&1).astype(np.int64)<<(3*i+2)
    return np.argsort(z,kind='stable')
P0,N0,W0=sample(E36,COUNT);P3,N3,W3=sample(E46,COUNT)
# Match longitudinal bands, then azimuth around each cross-section. This keeps
# the animated matter in the same part of the car, not detached in the sky.
def longitudinal(P):
    inds=np.argsort(P[:,1],kind='stable'); result=[]
    for i in range(0,len(P),180):
        chunk=inds[i:i+180]; ang=np.arctan2((P[chunk,2]-.63)*1.25,P[chunk,0]); r=np.hypot(P[chunk,0],P[chunk,2]-.63)
        result.extend(chunk[np.argsort(ang+.025*r,kind='stable')])
    return np.array(result)
i0=longitudinal(P0);i3=longitudinal(P3);P0,N0,W0=P0[i0],N0[i0],W0[i0];P3,N3,W3=P3[i3],N3[i3],W3[i3]
y0=np.clip((P0[:,1]+2.4)/4.8,0,1);y3=np.clip((P3[:,1]+2.4)/4.8,0,1)
departure=.15+.57*y0+rng.uniform(-.012,.012,COUNT)
arrival=np.maximum(departure+.07,.29+.57*y3+rng.uniform(-.012,.012,COUNT))
side=np.where(P0[:,0]>=0,1.,-1.)
# A rotating, rolling sleeve: every fragment briefly curls around its local
# cross-section, then settles into the E46 behind the advancing seam.
# Depart / reattach locally; no global free-floating cloud.
ang0=np.arctan2((P0[:,2]-.63)*1.15,P0[:,0]);ang3=np.arctan2((P3[:,2]-.63)*1.15,P3[:,0]);
turn=.38+.14*np.sin(y0*13+2*ang0);r0=np.hypot(P0[:,0],(P0[:,2]-.63)*1.15);r3=np.hypot(P3[:,0],(P3[:,2]-.63)*1.15)
band=np.floor((ang0+math.pi)/(math.pi/6)).astype(int)
lift=.12+.15*np.sin(y0*12+ang0*2)**2
p1=P0.copy();p2=P3.copy()
p1[:,0]=(r0+lift)*np.cos(ang0+turn);p1[:,2]=.63+(r0+lift)*np.sin(ang0+turn)/1.15
p2[:,0]=(r3+lift)*np.cos(ang3+turn*.75);p2[:,2]=.63+(r3+lift)*np.sin(ang3+turn*.75)/1.15
# Waves fold back toward the new skin and subtly ripple along the longitudinal axis.
p1[:,1]=P0[:,1]+.13+.10*np.sin(ang0*3+y0*16)
p2[:,1]=P3[:,1]-.12+.08*np.cos(ang3*3+y3*13)
p1+=rng.normal(0,.026,p1.shape);p2+=rng.normal(0,.026,p2.shape)
p1[:,2]=np.maximum(.025,p1[:,2]);p2[:,2]=np.maximum(.025,p2[:,2])
# Deep metallic powder mixed with finer blue fragments and silver specks.
styles=np.zeros(COUNT,dtype=np.int32);styles[rng.random(COUNT)<.24]=1
styles[(W0|W3)&(rng.random(COUNT)<.70)]=2
styles[(P0[:,2]>.90)&(np.abs(P0[:,0])>.35)&(rng.random(COUNT)<.45)]=2
size=rng.uniform(.018,.043,COUNT).astype(np.float32)
# Larger rectangular metallic shingles turn over visibly within the wave.
size[styles==1]*=1.5
# Finer fragments on glass and some accents.
size[styles==2]*=.84
rot=rng.uniform(-math.pi,math.pi,(COUNT,3)).astype(np.float32)
spin=rng.uniform(-6.3,6.3,(COUNT,3)).astype(np.float32)
spin[:,1]+=2*math.pi
def metal(name,color,rough):
    m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=.88;p.inputs['Roughness'].default_value=rough;p.inputs['Coat Weight'].default_value=.19
    return m
materials=[metal('Programmable cobalt',(.032,.09,.19),.30),metal('Programmable silver',(.48,.53,.60),.22),metal('Programmable graphite',(.028,.039,.055),.37)]
wiremat=metal('Fine metallic filaments',(.17,.29,.43),.30)
# Coherent finish shift: cobalt shards become neutral metallic raw matter
# at peak suspension, then regain the new object's color while assembling.
for m,base in zip(materials,[(.032,.09,.19),(.32,.40,.48),(.028,.039,.055)]):
    p=m.node_tree.nodes.get('Principled BSDF')
    mid=(.17,.20,.24) if m==materials[0] else (.28,.32,.37) if m==materials[1] else (.038,.045,.055)
    for frac,color in [(0,base),(.18,base),(.42,mid),(.61,mid),(.85,base),(1,base)]:
        p.inputs['Base Color'].default_value=(*color,1);p.inputs['Base Color'].keyframe_insert(data_path='default_value',frame=1+round(frac*(N-1)))

def make_nodes(name,mat,wires=False):
    g=bpy.data.node_groups.new(name,'GeometryNodeTree')
    g.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    g.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    nd=g.nodes;lk=g.links;inp=nd.new('NodeGroupInput');out=nd.new('NodeGroupOutput')
    def connect(inp,v):
        if isinstance(v,(int,float,tuple,list)):inp.default_value=v
        else:lk.new(v,inp)
    def m(op,a,b=None):
        n=nd.new('ShaderNodeMath');n.operation=op;connect(n.inputs[0],a)
        if b is not None:connect(n.inputs[1],b)
        return n.outputs[0]
    def vec(op,a,b):
        n=nd.new('ShaderNodeVectorMath');n.operation=op;connect(n.inputs[0],a);connect(n.inputs['Scale'] if op=='SCALE' else n.inputs[1],b);return n.outputs['Vector']
    def attr(name,kind):
        n=nd.new('GeometryNodeInputNamedAttribute');n.data_type=kind;n.inputs['Name'].default_value=name;return n.outputs['Attribute']
    def smooth(v):
        q=m('MINIMUM',1,m('MAXIMUM',0,v));return m('MULTIPLY',m('MULTIPLY',q,q),m('SUBTRACT',3,m('MULTIPLY',2,q)))
    time=nd.new('GeometryNodeInputSceneTime');progress=m('MULTIPLY',m('SUBTRACT',time.outputs['Frame'],1),1/(N-1))
    start=attr('departure','FLOAT');end=attr('arrival','FLOAT')
    t=smooth(m('DIVIDE',m('SUBTRACT',progress,start),m('SUBTRACT',end,start)))
    it=m('SUBTRACT',1,t);tt=m('MULTIPLY',t,t);ii=m('MULTIPLY',it,it)
    a=vec('SCALE',attr('source','FLOAT_VECTOR'),m('MULTIPLY',ii,it))
    b=vec('SCALE',attr('ctrl1','FLOAT_VECTOR'),m('MULTIPLY',3,m('MULTIPLY',ii,t)))
    c=vec('SCALE',attr('ctrl2','FLOAT_VECTOR'),m('MULTIPLY',3,m('MULTIPLY',it,tt)))
    d=vec('SCALE',attr('destination','FLOAT_VECTOR'),m('MULTIPLY',tt,t))
    pos=vec('ADD',vec('ADD',a,b),vec('ADD',c,d))
    # Compact cubes emerge and shrink at the intact surface, never crossfade.
    envelope=m('MINIMUM',smooth(m('DIVIDE',m('ADD',m('SUBTRACT',progress,start),.012),.045)),smooth(m('DIVIDE',m('ADD',m('SUBTRACT',end,progress),.010),.045)))
    move=nd.new('GeometryNodeSetPosition');lk.new(inp.outputs['Geometry'],move.inputs['Geometry']);lk.new(pos,move.inputs['Position'])
    mesh=nd.new('GeometryNodeMeshCube');mesh.inputs['Size'].default_value=(1,1,1);setmat=nd.new('GeometryNodeSetMaterial');lk.new(mesh.outputs['Mesh'],setmat.inputs['Geometry']);setmat.inputs['Material'].default_value=mat
    inst=nd.new('GeometryNodeInstanceOnPoints');lk.new(move.outputs['Geometry'],inst.inputs['Points']);lk.new(setmat.outputs['Geometry'],inst.inputs['Instance'])
    active=m('GREATER_THAN',envelope,.008);lk.new(active,inst.inputs['Selection'])
    dim=m('MULTIPLY',attr('fragment_size','FLOAT'),envelope)
    scale=nd.new('ShaderNodeCombineXYZ');lk.new(m('MULTIPLY',dim,1.4 if wires else 1.0),scale.inputs['X']);lk.new(m('MULTIPLY',dim,1.05 if wires else 1.0),scale.inputs['Y']);lk.new(m('MULTIPLY',dim,.42 if wires else .82),scale.inputs['Z']);lk.new(scale.outputs[0],inst.inputs['Scale'])
    rotation=vec('ADD',attr('rotation0','FLOAT_VECTOR'),vec('SCALE',attr('spin','FLOAT_VECTOR'),t))
    try:
        er=nd.new('FunctionNodeEulerToRotation');lk.new(rotation,er.inputs[0]);lk.new(er.outputs[0],inst.inputs['Rotation'])
    except RuntimeError:lk.new(rotation,inst.inputs['Rotation'])
    if wires:
        delete=nd.new('GeometryNodeDeleteGeometry');delete.domain='POINT';lk.new(move.outputs['Geometry'],delete.inputs['Geometry']);lk.new(m('LESS_THAN',envelope,.30),delete.inputs['Selection'])
        tocurve=nd.new('GeometryNodeMeshToCurve');lk.new(delete.outputs['Geometry'],tocurve.inputs['Mesh'])
        circ=nd.new('GeometryNodeCurvePrimitiveCircle');circ.inputs['Resolution'].default_value=5;circ.inputs['Radius'].default_value=.0045
        pipe=nd.new('GeometryNodeCurveToMesh');lk.new(tocurve.outputs['Curve'],pipe.inputs['Curve']);lk.new(circ.outputs['Curve'],pipe.inputs['Profile Curve'])
        wm=nd.new('GeometryNodeSetMaterial');lk.new(pipe.outputs['Mesh'],wm.inputs['Geometry']);wm.inputs['Material'].default_value=wiremat
        join=nd.new('GeometryNodeJoinGeometry');lk.new(inst.outputs['Instances'],join.inputs['Geometry']);lk.new(wm.outputs['Geometry'],join.inputs['Geometry']);lk.new(join.outputs['Geometry'],out.inputs['Geometry'])
    else:lk.new(inst.outputs['Instances'],out.inputs['Geometry'])
    return g

for kind in range(3):
    ii=np.nonzero(styles==kind)[0];X=P0[ii];edges=[]
    if kind==1:
        # A controlled subset of nearby points in the same lane forms wire strands.
        for k in np.unique(band[ii]):
            indices=np.where(band[ii]==k)[0]
            if len(indices)<5:continue
            select=indices[np.argsort(X[indices,1]+X[indices,2]*.08)][::9]
            for a,b in zip(select[:-1],select[1:]):
                if np.linalg.norm(X[a]-X[b])<.35:edges.append((int(a),int(b)))
    me=bpy.data.meshes.new('Matter points '+str(kind));me.from_pydata(X.tolist(),edges,[]);me.update()
    for name,val,typ in [('source',P0[ii],'FLOAT_VECTOR'),('ctrl1',p1[ii],'FLOAT_VECTOR'),('ctrl2',p2[ii],'FLOAT_VECTOR'),('destination',P3[ii],'FLOAT_VECTOR'),('rotation0',rot[ii],'FLOAT_VECTOR'),('spin',spin[ii],'FLOAT_VECTOR'),('departure',departure[ii],'FLOAT'),('arrival',arrival[ii],'FLOAT'),('fragment_size',size[ii],'FLOAT')]:
        att=me.attributes.new(name,typ,'POINT');att.data.foreach_set('vector' if typ=='FLOAT_VECTOR' else 'value',np.asarray(val,dtype=np.float32).reshape(-1))
    o=bpy.data.objects.new('Matter stream '+str(kind),me);sc.collection.objects.link(o)
    mod=o.modifiers.new('Programmable matter motion','NODES');mod.node_group=make_nodes('Matter trajectory '+str(kind),materials[kind],kind==1)
    print('Particle layer',kind,len(ii),'filament edges',len(edges))
# Apply disassembly and reassembly masks only after surface sampling.
for group,arrivalflag in [(E36,False),(E46,True)]:
    cache={}
    for o in group:
        for slot in o.material_slots:
            base=slot.material
            if base is None:continue
            if base.name not in cache:cache[base.name]=apply_clip(base,arrivalflag)
            slot.material=cache[base.name]
# Inactive vehicle meshes do not intersect light rays through fully transparent layers.
for o in E36:
    for f,h in [(1,False),(1+round(.745*(N-1)),False),(1+round(.77*(N-1)),True),(N,True)]:
        o.hide_render=h;o.keyframe_insert(data_path='hide_render',frame=f)
for o in E46:
    for f,h in [(1,True),(1+round(.265*(N-1)),True),(1+round(.27*(N-1)),False),(N,False)]:
        o.hide_render=h;o.keyframe_insert(data_path='hide_render',frame=f)
# Editorial camera work: begin wide, then look closely at each evolving region.
# Shot cuts occur at specific frame boundaries. Separate focal positions give real
# 3D views, not crops of a single rendered plate. Lens measured in millimetres.
cam=sc.camera;cam.animation_data_clear();cam.data.animation_data_clear()
shots=[
(0,.16,(4.5,-7.0,2.55),(4.8,-6.8,2.45),(0,-.05,.72),(0,-.18,.72),47,49),
(.16,.36,(2.75,-4.75,1.60),(3.10,-4.45,1.85),(0,-1.55,.60),(0,-1.22,.72),56,59),
(.36,.53,(3.4,-3.0,2.45),(3.8,-2.2,2.30),(0,-.80,.87),(0,-.20,.94),55,56),
(.53,.73,(4.55,-.15,1.45),(4.35,1.15,1.52),(0,.22,.71),(0,.88,.68),46,47),
(.73,.88,(3.45,4.65,1.70),(3.30,4.80,1.88),(0,1.45,.65),(0,1.75,.71),56,55),
(.88,1.01,(5.25,-6.40,2.45),(4.6,-7.0,2.70),(0,0,.76),(0,0,.76),47,47)]
for f in range(1,N+1):
    u=(f-1)/(N-1)
    a,b,p0,p1,q0,q1,l0,l1=next(v for v in shots if v[0]<=u<v[1]);t=min(1,max(0,(u-a)/(b-a)));t=t*t*(3-2*t)
    cam.location=Vector(p0).lerp(Vector(p1),t);aim=Vector(q0).lerp(Vector(q1),t)
    cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=l0+(l1-l0)*t
    for path in ('location','rotation_euler'):cam.keyframe_insert(data_path=path,frame=f)
    cam.data.keyframe_insert(data_path='lens',frame=f)
# Keyframes are produced every native frame; no interpolation over shot cuts.
for block in (cam,cam.data):
    if block.animation_data and block.animation_data.action:
        for fc in block.animation_data.action.fcurves:
            for k in fc.keyframe_points:k.interpolation='CONSTANT'
sc.render.resolution_x=W;sc.render.resolution_y=H;sc.render.resolution_percentage=100;sc.render.fps=60;sc.frame_start=1;sc.frame_end=N
sc.cycles.samples=S;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.15;sc.cycles.adaptive_min_samples=4;sc.cycles.max_bounces=4;sc.cycles.glossy_bounces=2;sc.cycles.diffuse_bounces=1;sc.cycles.transparent_max_bounces=40
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'wave_transformium_fullhd.blend'))
if 'test' in params:
    for f in [1,round(N*.23),round(N*.34),round(N*.45),round(N*.60),round(N*.70),round(N*.80),N]:
        sc.frame_set(f);sc.render.filepath=str(ROOT/f'wave_fullhd_test_{f:04d}.png');bpy.ops.render.render(write_still=True)
print('MATTER_READY',COUNT,N,W,H,S)

