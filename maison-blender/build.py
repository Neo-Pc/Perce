import bpy, math, random
random.seed(42)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.device='CPU'
s.cycles.samples=12
s.render.image_settings.file_format='PNG'
s.render.film_transparent=False
s.render.resolution_x=540
s.render.resolution_y=960
s.render.resolution_percentage=100
s.render.fps=30
s.frame_end=360
s.render.filepath='/tmp/house_frames/'
def material(n,c,metal=0):
 m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF')
 p.inputs['Base Color'].default_value=(*c,1)
 p.inputs['Metallic'].default_value=metal
 return m
plaster=material('warm limestone plaster',(.77,.73,.67))
oak=material('natural oak timber',(.42,.27,.13))
slate=material('charcoal slate',(.14,.17,.2))
glass=material('tinted glass',(.12,.31,.38),.3)
fabric=material('linen upholstery',(.69,.68,.63))
grass=material('lawn',(.19,.33,.16))
black=material('aluminium',(.08,.09,.1),.7)
items=[]
def cube(n,loc,dim,mat,stage):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
 o=bpy.context.object;o.name=n;o.dimensions=dim
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 o.data.materials.append(mat);items.append((o,stage))
 return o
def roof(n,pts,stage):
 mesh=bpy.data.meshes.new(n);mesh.from_pydata(pts,[],[(0,1,2,3)]);mesh.update()
 o=bpy.data.objects.new(n,mesh);bpy.context.collection.objects.link(o)
 o.data.materials.append(slate)
 m=o.modifiers.new('roof thickness','SOLIDIFY');m.thickness=.15
 items.append((o,stage))
cube('landscaped plot',(0,0,-.35),(26,24,.4),grass,0)
for level in range(2):
 z=3.05*level
 cube('oak floor',(0,0,z),(12,10.8,.22),oak,level*5)
 for y in (-5.4,5.4):
  for x in (-5.1,-2.5,0,2.5,5.1):
   cube('exterior pier',(x,y,z+1.53),(.32,.24,3.05),plaster,1+level*5)
  for x in (-3.8,-1.25,1.25,3.8):
   cube('glazed opening',(x,y,z+1.7),(2.2,.12,1.9),glass,2+level*5)
   cube('window sill',(x,y,z+.38),(2.22,.28,.75),plaster,2+level*5)
   cube('lintel',(x,y,z+2.82),(2.22,.28,.46),plaster,2+level*5)
   cube('mullion',(x,y,z+1.7),(.065,.16,1.9),black,2+level*5)
 for x in (-6,6):
  for y in (-4.1,-1.35,1.35,4.1):
   cube('side wall',(x,y,z+1.53),(.24,.34,3.05),plaster,1+level*5)
  for y in (-2.75,0,2.75):
   cube('side glazing',(x,y,z+1.72),(.12,2.4,1.9),glass,2+level*5)
   cube('side sill',(x,y,z+.38),(.28,2.4,.75),plaster,2+level*5)
   cube('side lintel',(x,y,z+2.82),(.28,2.4,.46),plaster,2+level*5)
 for x in (-2,2):
  for y in (-3.1,2.8):
   cube('internal partition',(x,y,z+1.48),(.13,4.5,2.96),plaster,3+level*5)
 for x in (-4,0,4):
  cube('internal partition',(x,-.3,z+1.48),(3.6,.13,2.96),plaster,3+level*5)
 for i,(x,y) in enumerate([(-4,-3.1),(0,-3.1),(4,-3.1),(-4,3.1),(0,3.1),(4,3.1)]):
  if level or i==3:
   cube('bed frame',(x,y,z+.35),(1.8,2.1,.45),oak,4+level*5)
   cube('linen mattress',(x,y,z+.62),(1.7,2,.18),fabric,4+level*5)
   for dx in (-.4,.4):
    cube('pillow',(x+dx,y-.6,z+.76),(.65,.4,.12),plaster,4+level*5)
  elif i==0:
   cube('sofa',(x,y,z+.45),(2.4,.9,.7),fabric,4)
   cube('sofa back',(x,y+.36,z+.85),(2.4,.24,.8),fabric,4)
  elif i==1:
   cube('dining table',(x,y,z+.77),(2.2,1.05,.12),oak,4)
  else:
   cube('kitchen worktop',(x,y,z+.55),(2.8,.8,1.05),plaster,4)
for i in range(14):
 cube('stair tread',(0,1.1+i*.22,.15+i*.205),(1.2,.24,.16),oak,7)
cube('garage door',(4,-5.54,1.35),(3,.12,2.6),black,6)
roof('main roof south',[(-6.35,-5.8,6.16),(6.35,-5.8,6.16),(6.35,0,8.8),(-6.35,0,8.8)],11)
roof('main roof north',[(-6.35,0,8.8),(6.35,0,8.8),(6.35,5.8,6.16),(-6.35,5.8,6.16)],11)
roof('cross gable west',[(-2.3,-6.65,6.18),(0,-6.65,8.35),(0,-1.8,8.35),(-2.3,-1.8,6.18)],12)
roof('cross gable east',[(0,-6.65,8.35),(2.3,-6.65,6.18),(2.3,-1.8,6.18),(0,-1.8,8.35)],12)
for x in (-4.2,4.2):
 cube('dormer',(x,-2.5,7.25),(1.15,.65,.85),plaster,12)
 cube('dormer window',(x,-2.85,7.3),(.9,.08,.6),glass,12)
world=bpy.data.worlds.new('daylight') if not bpy.data.worlds else bpy.data.worlds[0]
s.world=world;world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(.55,.67,.82,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=.8
bpy.ops.object.light_add(type='AREA',location=(0,-8,16))
bpy.context.object.data.energy=2800
bpy.context.object.data.size=12
bpy.ops.object.camera_add(location=(20,-23,17))
cam=bpy.context.object;s.camera=cam
target=bpy.data.objects.new('camera target',None);bpy.context.collection.objects.link(target)
target.location=(0,0,3.4)
c=cam.constraints.new(type='TRACK_TO');c.target=target;c.track_axis='TRACK_NEGATIVE_Z';c.up_axis='UP_Y'
for f,a in [(1,-55),(120,-35),(240,10),(360,65)]:
 r=math.radians(a);cam.location=(27*math.cos(r),27*math.sin(r),17)
 cam.keyframe_insert(data_path='location',frame=f)
for o,stage in items:
 start=1+stage*22
 o.scale=(.001,.001,.001);o.keyframe_insert(data_path='scale',frame=max(1,start-2))
 o.scale=(1,1,1);o.keyframe_insert(data_path='scale',frame=start+20)
bpy.ops.wm.save_as_mainfile(filepath='/tmp/maison.blend')
print('Animated objects:',len(items))
