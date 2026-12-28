import bpy, math, sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).parent
sc=bpy.context.scene
e46=[o for o in sc.objects if o.type=='MESH' and o.name!='Studio graphite']
for o in e46:o.hide_render=True
mat=bpy.data.materials
paint=mat.get('Material_Studio')
glass=mat.get('Material.006_Studio').copy();glass.name='E36 tinted glazing'
bs=glass.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.018,.027,.04,1);bs.inputs['Metallic'].default_value=.22;bs.inputs['Roughness'].default_value=.19;bs.inputs['Transmission Weight'].default_value=0
glass.diffuse_color=(.018,.027,.04,1)
trim=mat.get('plastic_Studio');chrome=mat.get('wheel metal.002_Studio');rubber=mat.get('rubber.001_Studio')
rear=mat.get('taillight_Studio');front=mat.get('headlight chrome_Studio')
indicator=mat.get('blinker glass_Studio');dark=mat.get('Material.005_Studio')
mats=[paint,glass,trim,chrome,rubber,rear,front,indicator,dark]
def poly(x,z,vs):
    inside=False
    for i,(a,b) in enumerate(vs):
        c,d=vs[i-1]
        if (b>z)!=(d>z) and x<(c-a)*(z-b)/(d-b)+a: inside=not inside
    return inside
# Source model is genuine geometry by whega (CC BY 4.0).
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.stl_import(filepath=str(ROOT/'e36_whega/files/m3_e36_all.stl'))
o=bpy.context.object;o.name='E36 source replica'
# STL triangles are welded then partitioned into actual connected parts.
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.remove_doubles(threshold=0.00002);bpy.ops.mesh.separate(type='LOOSE');bpy.ops.object.mode_set(mode='OBJECT')
parts=list(bpy.context.selected_objects)
frontwin=[(-.85,.71),(-.28,1.10),(-.19,1.10),(-.72,.69)]
sidewin=[(-.57,.745),(-.30,1.055),(-.12,1.10),(.82,1.085),(1.05,.87),(1.07,.75)]
backwin=[(.95,1.09),(1.56,.82),(1.60,.79),(1.04,1.065)]
# Match overall proportions to the studio asset scale: original STL has X front-to-back.
scale=4.68/4.441812
for k,o in enumerate(parts):
    if o.type!='MESH':continue
    for m in mats:o.data.materials.append(m)
    verts=o.data.vertices
    pmin=Vector(tuple(min(v.co[i] for v in verts) for i in range(3)))
    pmax=Vector(tuple(max(v.co[i] for v in verts) for i in range(3)))
    center=(pmin+pmax)/2
    iswheel=(len(o.data.polygons)>1000 and (pmax.x-pmin.x)<.8 and (pmax.y-pmin.y)<.4)
    if iswheel:o.name=f'E36_wheel_{"front" if center.x<0 else "rear"}_{"left" if center.y>0 else "right"}'
    else:o.name='E36_body' if len(o.data.polygons)>1000 else f'E36_detail_{k}'
    for p in o.data.polygons:
        c=p.center;x,y,z=c;nx,ny,nz=p.normal;ay=abs(y)
        idx=0
        if iswheel:
            radius=math.hypot(x-center.x,z-center.z)
            idx=3 if radius<.225 and ay>.60 else 4
        else:
            if abs(ny)>.28 and ay>.36 and poly(x,z,sidewin) and not (.24<x<.32): idx=1
            if nx<-.24 and nz>.24 and -.88<x<-.21 and .71<z<1.10 and ay<(.67-.17*(z-.71)/.39):idx=1
            if nx>.24 and nz>.18 and .92<x<1.56 and .80<z<1.09 and ay<(.63-.16*(z-.80)/.29):idx=1
            # Recessed grille and bumper intake, rectangular original headlights and rear clusters.
            if x<-1.95 and nx<-.28:
                if .34<z<.48 and .30<ay<.79: idx=6 if ay<.68 else 7
                elif .31<z<.46 and .055<ay<.29:idx=8
                elif -.018<z<.19 and ay<.57:idx=2
                elif .19<z<.245:idx=2
            if x>1.91 and nx>.18:
                if .49<z<.72 and ay>.43:idx=5 if z<.65 else 7
                elif .16<z<.35:idx=2 if z<.22 else idx
                elif .034<z<.18 and .47<ay<.67:idx=3
            if abs(ny)>.45 and ay>.72 and .21<z<.275:idx=2
            if z<.035 and nz<.05:idx=2
        p.material_index=idx;p.use_smooth=True
    for v in verts:
        x,y,z=v.co
        v.co=(-y*scale,x*scale,(z+.20010284)*scale+.01)
    o.data.update()
    # Geometry is stored directly in normalized studio coordinates.
    o.location=(0,0,0);o.rotation_euler=(0,0,0);o.scale=(1,1,1)
# Improve noise at preview resolution.
sc.render.resolution_x=960;sc.render.resolution_y=540
sc.cycles.samples=20;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.10
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'studio_e36_v1.blend'))
sc.render.filepath=str(ROOT/'e36-lookdev.png');bpy.ops.render.render(write_still=True)
print('E36 ready',[(o.name,len(o.data.polygons)) for o in parts])
