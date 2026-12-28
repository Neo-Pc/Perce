"""Model study for Néo, private non-commercial.
E36 replica whega, Thingiverse 5087425 CC BY 4.0.
E46 Lexyc16, Sketchfab a067132c75f5456daa4f60c4001337d7 CC BY-NC 4.0.
Panel separation, mesh correspondence, animated mechanical motion; no crossfade.
"""
import bpy, math, sys, collections
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).parent
sc=bpy.context.scene
params=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
N=int(params[0]) if params else 180
W=int(params[1]) if len(params)>1 else 960
H=int(params[2]) if len(params)>2 else 540
S=int(params[3]) if len(params)>3 else 14
A=[o for o in sc.objects if o.type=='MESH' and o.name.startswith('E36_')]
B=[o for o in sc.objects if o.type=='MESH' and o not in A and o.name!='Studio graphite']
# Tame reflected softboxes and establish a premium metallic paint, dark glass.
for m in bpy.data.materials:
    if not m.use_nodes:continue
    bs=m.node_tree.nodes.get('Principled BSDF')
    if not bs:continue
    if m.name=='Material_Studio':
        bs.inputs['Base Color'].default_value=(.025,.063,.17,1);bs.inputs['Metallic'].default_value=.60;bs.inputs['Roughness'].default_value=.30;bs.inputs['Coat Weight'].default_value=.15;bs.inputs['Coat Roughness'].default_value=.30
        m.diffuse_color=(.025,.063,.17,1)
    if m.name in ('Material.006_Studio','Material.007_Studio','E36 tinted glazing'):
        bs.inputs['Base Color'].default_value=(.014,.024,.036,1);bs.inputs['Metallic'].default_value=.05;bs.inputs['Roughness'].default_value=.38;bs.inputs['Specular IOR Level'].default_value=.24;bs.inputs['Coat Weight'].default_value=.03;bs.inputs['Transmission Weight'].default_value=.10 if 'E36' not in m.name else 0
    if m.name=='wheel metal.002_Studio':
        bs.inputs['Roughness'].default_value=.32;bs.inputs['Metallic'].default_value=.76
    if m.name=='Studio graphite':
        bs.inputs['Base Color'].default_value=(.032,.036,.044,1);bs.inputs['Roughness'].default_value=.68
for o in sc.objects:
    if o.type=='LIGHT':
        o.data.energy*=.32 if 'overhead' in o.name.lower() else .64
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.045,.05,.06,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.58
# Panel map by world-space anatomical regions. Each original face belongs to exactly one.
def panel(c):
    x,y,z=c;ax=abs(x);side='L' if x>0 else 'R'
    if y<-1.91:return 'nose'
    if y>1.91:return 'tail'
    if z>.96 and -.95<y<1.38:return 'canopy'
    if y<-.63:
        if z>.64 and ax<.73:return 'hood'
        return 'front_fender_'+side if ax>.34 else 'nose'
    if y>.94:
        if z>.73 and ax<.68:return 'deck'
        return 'rear_fender_'+side if ax>.34 else 'tail'
    if ax>.38:return 'door_'+side
    return 'core'
def wheel_name(c):
    return 'wheel_'+('front' if c.y<0 else 'rear')+'_'+('L' if c.x>0 else 'R')
def center(o):return sum((o.matrix_world@Vector(v) for v in o.bound_box),Vector())/8
def split_model(objects,prefix):
    buckets=collections.defaultdict(list)
    # Exact polygon cuts at anatomical region boundaries, interpolated normals,
    # preserve the complete original surface and material at each endpoint.
    planes=[(0,v) for v in [-.73,-.68,-.38,-.34,0,.34,.38,.68,.73]]+[(1,v) for v in [-1.91,-.95,-.63,.94,1.38,1.91]]+[(2,v) for v in [.64,.73,.96]]
    def clip(poly,axis,t):
        vals=[c[0][axis]-t for c in poly]
        if max(vals)<=1e-7 or min(vals)>=-1e-7:return [poly]
        l=[];r=[]
        for i,v in enumerate(poly):
            last=poly[i-1];d=vals[i];d0=vals[i-1]
            if d*d0 < -1e-14:
                fac=d0/(d0-d);w=(last[0].lerp(v[0],fac),last[1].lerp(v[1],fac).normalized());l.append(w);r.append(w)
            if d<=1e-7:l.append(v)
            if d>=-1e-7:r.append(v)
        return [v for v in [l,r] if len(v)>=3]
    for o in objects:
        mw=o.matrix_world
        if 'wheel' in o.name.lower() or 'brake' in o.name.lower():mgroup=wheel_name(center(o))
        elif o.name=='interior':mgroup='interior'
        else:mgroup=None
        verts=[mw@v.co for v in o.data.vertices]
        nm=mw.to_3x3().inverted().transposed()
        vnorm=[(nm@v.normal).normalized() for v in o.data.vertices]
        for p in o.data.polygons:
            polys=[[(verts[i],vnorm[i]) for i in p.vertices]]
            if mgroup is None:
                for ax,t in planes:
                    polys=[part for poly in polys for part in clip(poly,ax,t)]
            mat=o.material_slots[p.material_index].material if o.material_slots else None
            for poly in polys:
                c=sum((v[0] for v in poly),Vector())/len(poly);key=mgroup or panel(c)
                buckets[key].append((o.name,poly,mat,p.use_smooth))
    output={}
    for key,faces in buckets.items():
        vertmap={};coords=[];normals=[];polys=[];mats=[];matindices=[];smooth=[]
        for name,poly,mat,sm in faces:
            ix=[]
            for pos,norm in poly:
                vk=(name,*[round(x,6) for x in pos])
                if vk not in vertmap:vertmap[vk]=len(coords);coords.append(pos);normals.append(norm)
                ix.append(vertmap[vk])
            ix=list(dict.fromkeys(ix))
            if len(ix)<3:continue
            if mat not in mats:mats.append(mat)
            matindices.append(mats.index(mat));polys.append(ix);smooth.append(sm)
        lo=Vector(tuple(min(v[i] for v in coords) for i in range(3)));hi=Vector(tuple(max(v[i] for v in coords) for i in range(3)));c=(lo+hi)/2
        mesh=bpy.data.meshes.new(prefix+key);mesh.from_pydata([v-c for v in coords],[],polys);mesh.update()
        for mat in mats:mesh.materials.append(mat)
        for i,p in enumerate(mesh.polygons):p.material_index=matindices[i];p.use_smooth=smooth[i]
        try:mesh.normals_split_custom_set_from_vertices(normals)
        except Exception:pass
        new=bpy.data.objects.new(prefix+key,mesh);sc.collection.objects.link(new);new.location=c
        # The panel thickness turns flat severed mesh edges into real metal shells.
        if key not in ('interior','core') and not key.startswith('wheel'):
            solid=new.modifiers.new('Panel skin thickness','SOLIDIFY');solid.thickness=.008;solid.offset=-1;solid.use_rim=True
        output[key]=new
    for o in objects:bpy.data.objects.remove(o,do_unlink=True)
    return output
AA=split_model(A,'E36_panel_');BB=split_model(B,'E46_panel_')
bpy.context.view_layer.update()
def tree(o):
    pts=[o.matrix_world@v.co for v in o.data.vertices]
    return BVHTree.FromPolygons(pts,[tuple(p.vertices) for p in o.data.polygons],all_triangles=False)
def keyshape(o,other):
    if not other:return None
    t=tree(other);m=o.matrix_world;inv=m.inverted();o.shape_key_add(name='Basis',from_mix=False);k=o.shape_key_add(name='Redistribute surfaces',from_mix=False)
    for v in o.data.vertices:
        p=m@v.co;q,n,i,d=t.find_nearest(p)
        if q is None:continue
        d=q-p
        if d.length>.34:d*=.34/d.length
        k.data[v.index].co=inv@(p+d*.88)
    return k
keysA={k:keyshape(o,BB.get(k)) for k,o in AA.items()}
keysB={k:keyshape(o,AA.get(k)) for k,o in BB.items()}
# A source part swings out; the corresponding target geometry unfolds into its place.
# Time windows overlap so the action travels front to back while the cabin remains legible.
timing={'nose':(.18,.47),'hood':(.20,.55),'front_fender_L':(.24,.56),'front_fender_R':(.24,.56),
        'wheel_front_L':(.27,.56),'wheel_front_R':(.27,.56),'door_L':(.36,.67),'door_R':(.36,.67),
        'canopy':(.40,.73),'core':(.36,.68),'deck':(.48,.79),'rear_fender_L':(.48,.80),'rear_fender_R':(.48,.80),
        'wheel_rear_L':(.52,.81),'wheel_rear_R':(.52,.81),'tail':(.57,.84),'interior':(.40,.74)}
def pose(k,c):
    side=1 if c.x>=0 else -1
    if k=='nose':return Vector((0,-.55,.10)),Vector((-.38,0,0))
    if k=='hood':return Vector((0,-.09,.52)),Vector((.70,0,0))
    if 'front_fender' in k:return Vector((side*.38,-.16,.22)),Vector((.12,side*.48,side*.14))
    if 'door' in k:return Vector((side*.54,0,.25)),Vector((0,side*.6,side*.28))
    if k=='canopy':return Vector((0,.04,.65)),Vector((.25,0,.10))
    if 'rear_fender' in k:return Vector((side*.38,.15,.22)),Vector((-.10,side*.45,-side*.12))
    if k=='deck':return Vector((0,.22,.48)),Vector((-.75,0,0))
    if k=='tail':return Vector((0,.55,.13)),Vector((.38,0,0))
    if 'wheel' in k:return Vector((side*.38,0,.22)),Vector((side*.40,.65,side*.20))
    return Vector((0,0,.03)),Vector((0,0,0))
def kf(o,frac,pos,rot,scale,key=None,value=0):
    frame=1+int(round((N-1)*frac));o.location=pos;o.rotation_euler=rot;o.scale=(scale,)*3
    for path in ('location','rotation_euler','scale'):o.keyframe_insert(data_path=path,frame=frame)
    if key is not None:key.value=value;key.keyframe_insert(data_path='value',frame=frame)
def animate():
    for k in set(AA)|set(BB):
        a,b=AA.get(k),BB.get(k);t0,t1=timing.get(k,(.35,.72));mid=(t0+t1)/2
        pa=a.location.copy() if a else b.location.copy();pb=b.location.copy() if b else pa.copy()
        p=(pa+pb)*.5;out,rot=pose(k,p);lift=p+out
        zero=Vector()
        if a:
            key=keysA.get(k)
            for args in [(0,pa,zero,1,0),(t0,pa,zero,1,0),(t0+.40*(t1-t0),lift,rot*.80,1,.65),(mid+.035,lift,rot,0.015,.95),(1,lift,rot,.0001,1)]:
                kf(a,*args[:4],key,args[4])
        if b:
            key=keysB.get(k)
            for args in [(0,lift,-rot,.0001,1),(mid-.035,lift,-rot,.015,.95),(mid+.07,lift,-rot*.65,.98,.60),(t1,pb,zero,1,0),(1,pb,zero,1,0)]:
                kf(b,*args[:4],key,args[4])
animate()
# A hidden dark structural core stays visible through the physical rearrangement.
def make_core():
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,.38));o=bpy.context.object;o.name='Transform structural spine';o.scale=(1.03,3.8,.26)
    mod=o.modifiers.new('Rounded structure','BEVEL');mod.width=.14;mod.segments=3
    o.data.materials.append(bpy.data.materials['plastic_Studio'])
    for frac,s in [(0,.0001),(.15,.0001),(.28,1),(.70,1),(.86,.0001),(1,.0001)]:
        o.scale=(1.03*s,3.8*s,.26*s);o.keyframe_insert(data_path='scale',frame=1+round(frac*(N-1)))
make_core()
# Mechanical articulated links, anchored at the chassis and tracking departing/arriving panels.
def rods():
    parts=['hood','nose','door_L','door_R','canopy','deck','tail','front_fender_L','front_fender_R','rear_fender_L','rear_fender_R']
    metal=bpy.data.materials['wheel metal.002_Studio'];rubber=bpy.data.materials['plastic_Studio']
    for k in parts:
        a,b=AA.get(k),BB.get(k)
        if not (a and b):continue
        t0,t1=timing[k]
        sc.frame_set(1);c=a.location.copy()
        anchor=Vector((max(-.40,min(.40,c.x*.55)),max(-1.75,min(1.75,c.y*.88)),.45 if k!='canopy' else .68))
        bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=1,depth=2);outer=bpy.context.object;outer.name='Actuator '+k;outer.data.materials.append(metal)
        bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=1,depth=2);inner=bpy.context.object;inner.name='Piston '+k;inner.data.materials.append(rubber)
        for f in range(1,N+1,2):
            u=(f-1)/(N-1);sc.frame_set(f)
            p=a if a.scale.x>b.scale.x else b
            dest=p.location.copy();vec=dest-anchor
            env=max(0,min(1,(u-t0)/.055,(t1-u)/.055))
            env=env*env*(3-2*env)
            if vec.length<.05:vec=Vector((0,0,.05))
            for o,frac,radius,ext in [(outer,.28,.036,.31),(inner,.67,.022,.37)]:
                o.location=anchor+vec*frac;o.rotation_euler=vec.to_track_quat('Z','Y').to_euler();o.scale=(max(.0001,radius*env),max(.0001,radius*env),max(.0001,vec.length*ext*env))
                for path in ('location','rotation_euler','scale'):o.keyframe_insert(data_path=path,frame=f)
    sc.frame_set(1)
rods()
# Frame close enough to read panels, with smoother premium-looking light.
cam=sc.camera;cam.animation_data_clear();cam.data.lens=53
for f in range(1,N+1):
    u=(f-1)/(N-1);angle=math.radians(-60+22*u);r=8.6+.55*math.sin(math.pi*u)
    cam.location=(r*math.cos(angle),r*math.sin(angle),2.50+.32*math.sin(math.pi*u))
    cam.rotation_euler=(Vector((0,0,.75))-cam.location).to_track_quat('-Z','Y').to_euler()
    for path in ('location','rotation_euler'):cam.keyframe_insert(data_path=path,frame=f)
sc.render.resolution_x=W;sc.render.resolution_y=H;sc.render.resolution_percentage=100
sc.render.fps=60;sc.frame_start=1;sc.frame_end=N
sc.cycles.samples=S;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.10;sc.cycles.max_bounces=4;sc.cycles.diffuse_bounces=1;sc.cycles.glossy_bounces=2;sc.cycles.transmission_bounces=2
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(root/'mechanical_morph_v2.blend'))
if 'test' in params:
    for f in [1,round(N*.31),round(N*.48),round(N*.65),N]:
        sc.frame_set(f);sc.render.filepath=str(root/f'mechanical_v2_test_{f:04d}.png');bpy.ops.render.render(write_still=True)
print('PANEL_MORPH_READY',len(AA),len(BB),N,W,H,S,[(k,len(v.data.polygons)) for k,v in AA.items()],[(k,len(v.data.polygons)) for k,v in BB.items()])
