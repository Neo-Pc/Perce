import bpy, math, sys, pathlib
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
out=pathlib.Path(args[0]).resolve()
frames=int(args[1]) if len(args)>1 else 60
width=int(args[2]) if len(args)>2 else 1920
height=int(args[3]) if len(args)>3 else 1080
samples=int(args[4]) if len(args)>4 else 12
sc=bpy.context.scene
# Remove external references: the author's public blend contains unbundled texture links.
# Preserve authored geometry and slots; recreate PBR surface materials locally.
for o in list(sc.objects):
    if o.type != 'MESH' or o.name in {'logo','plates'}:
        bpy.data.objects.remove(o,do_unlink=True)
def material(name,rgb,metal,rough,coat=0,trans=0,em=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*rgb,1)
    n=m.node_tree.nodes.get('Principled BSDF')
    n.inputs['Base Color'].default_value=(*rgb,1)
    n.inputs['Metallic'].default_value=metal;n.inputs['Roughness'].default_value=rough
    n.inputs['Coat Weight'].default_value=coat;n.inputs['Coat Roughness'].default_value=.12
    n.inputs['Transmission Weight'].default_value=trans
    if em:n.inputs['Emission Color'].default_value=(*rgb,1);n.inputs['Emission Strength'].default_value=em
    return m
mp={}
def p(key,*args):mp[key]=material(key+"_Studio",*args)
p('Material',(.045,.105,.23),.68,.22,.38)
p('Material.001',(.72,.76,.80),.94,.17)
p('Material.005',(.018,.021,.027),.05,.48)
p('Material.006',(.016,.028,.042),.1,.19,.1,.22)
p('Material.007',(.012,.017,.024),.1,.22,.1,.17)
p('Material.008',(.013,.015,.017),.0,.73)
p('mirror',(.73,.78,.85),1,.10)
p('blinker glass',(.80,.68,.39),.15,.15,.25,.35)
p('headlight chrome',(.74,.80,.88),.95,.15)
p('exh',(.39,.43,.48),.9,.26)
p('plastic',(.012,.014,.018),.02,.52)
p('wheel metal.002',(.48,.53,.60),.87,.22,.15)
p('rubber.001',(.020,.022,.024),.0,.66)
p('nothing.',(.012,.012,.014),.0,.7)
p('Material.009',(.5,.015,.025),.2,.35)
p('logo',(.075,.085,.10),.3,.28)
p('Material.002',(.075,.085,.10),.3,.28)
p('brake disc',(.32,.33,.36),.9,.45)
p('brake disc1',(.025,.028,.034),.35,.55)
p('taillight',(.58,.018,.028),.2,.22,.3,0,.03)
p('headlight glass',(.87,.93,1),.0,.07,0,.98)
p('taillight glass',(.68,.025,.04),.0,.14,.15,.62)
p('headlight led',(.80,.88,1),.25,.25,0,0,.12)
p('headlight plastic',(.013,.017,.021),.05,.42)
p('headlight lens',(.68,.77,.88),.06,.08,0,.85)
p('interior',(.026,.028,.03),.0,.58)
fallback=material('fallback plastic',(.03,.033,.039),.1,.45)
for o in sc.objects:
    if o.type=='MESH':
        for slot in o.material_slots:
            slot.material=mp.get(slot.material.name if slot.material else '',fallback)
# Centre and ground the existing author geometry without changing topology.
mesh=[o for o in sc.objects if o.type=='MESH']
vs=[o.matrix_world@Vector(v) for o in mesh for v in o.bound_box]
lo=Vector(tuple(min(v[i] for v in vs) for i in range(3)));hi=Vector(tuple(max(v[i] for v in vs) for i in range(3)))
center=(lo+hi)/2
offset=Vector((-center.x,-center.y,-lo.z+.01))
for o in mesh:
    if o.parent is None:
        o.location+=offset
bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,0))
ground=bpy.context.object;ground.name="Studio graphite";ground.data.materials.append(material('Studio graphite',(.018,.021,.029),.05,.5))
def light(name,location,power,size,sz_y,color):
    d=bpy.data.lights.new(name,'AREA');d.shape='RECTANGLE';d.energy=power;d.size=size;d.size_y=sz_y;d.color=color
    o=bpy.data.objects.new(name,d);sc.collection.objects.link(o);o.location=location;o.rotation_euler=(Vector((0,0,.65))-o.location).to_track_quat('-Z','Y').to_euler()
light("Long overhead softbox",(0,0,5.5),950,5,2.4,(.94,.97,1))
light("Front white strip",(4,-5,3.4),750,4,1.3,(1,1,1))
light("Side white strip",(4,1.5,2.4),750,5,.65,(.78,.88,1))
light("Golden rim",(-3,4,3.2),900,3,2,(1,.88,.71))
light("Fill",(-4,-2,2.8),400,3,2,(.9,.96,1))
world=bpy.data.worlds.new("Neutral studio");world.use_nodes=True;world.node_tree.nodes["Background"].inputs[0].default_value=(.16,.18,.22,1);world.node_tree.nodes["Background"].inputs[1].default_value=.40;sc.world=world
bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam;cam.data.lens=50
for f in range(1,frames+1):
    u=(f-1)/max(1,frames-1);angle=math.radians(-60+12*u)
    r=7.8;cam.location=(r*math.cos(angle),r*math.sin(angle),2.35+.08*math.sin(math.pi*u))
    cam.rotation_euler=(Vector((0,0,.65))-cam.location).to_track_quat('-Z','Y').to_euler()
    for path in ['location','rotation_euler']:cam.keyframe_insert(data_path=path,frame=f)
sc.render.engine="CYCLES";sc.cycles.device="CPU";sc.cycles.samples=samples;sc.cycles.use_denoising=False;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.15;sc.cycles.adaptive_min_samples=4;sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=2;sc.cycles.glossy_bounces=3;sc.cycles.transmission_bounces=4
sc.render.resolution_x=width;sc.render.resolution_y=height;sc.render.resolution_percentage=100;sc.render.fps=60;sc.frame_start=1;sc.frame_end=frames
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.filepath="//frames/frame_";sc.render.film_transparent=False
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(out));print("E46_STUDIO_OK",len(mesh),len(vs),frames)
