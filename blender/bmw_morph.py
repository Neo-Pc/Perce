"""Procedural E36-to-E46 concept morph. Original low-poly approximation, not licensed BMW CAD."""
import argparse, json, math, sys
from pathlib import Path
import bpy
from mathutils import Vector

def mat(name, rgba, metallic=0, rough=.3):
    m=bpy.data.materials.new(name); m.diffuse_color=rgba; m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=rgba
    p.inputs["Metallic"].default_value=metallic
    p.inputs["Roughness"].default_value=rough
    return m

def block(name, location, scale, material, bevel=.06):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if bevel:
        b=o.modifiers.new("Panel radius","BEVEL"); b.width=bevel; b.segments=3
        o.modifiers.new("Normals","WEIGHTED_NORMAL")
    return o

def morph(o, a, b, frames):
    for frame, values in ((1,a),(int(frames*.22),a),(int(frames*.78),b),(frames,b)):
        loc,dim=values
        o.location=loc; o.dimensions=dim
        o.keyframe_insert(data_path="location",frame=frame)
        o.keyframe_insert(data_path="scale",frame=frame)
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation="BEZIER"

def look(o,point):
    o.rotation_euler=(Vector(point)-o.location).to_track_quat("-Z","Y").to_euler()

def main():
    p=argparse.ArgumentParser(); p.add_argument("--output",required=True); p.add_argument("--preview",action="store_true")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    frames=120 if a.preview else 600
    scene.render.fps=60; scene.frame_start=1; scene.frame_end=frames
    scene.render.resolution_x=640 if a.preview else 1920
    scene.render.resolution_y=360 if a.preview else 1080
    scene.render.resolution_percentage=100
    scene.render.engine="CYCLES"; scene.cycles.device="CPU"; scene.cycles.samples=8 if a.preview else 32
    scene.cycles.use_denoising=False
    silver=mat("Titanium silver paint",(.48,.54,.60,1),.78,.22)
    glass=mat("Dark reflective glass",(.035,.065,.09,1),.5,.15)
    black=mat("Rubber",(.014,.017,.021,1),.05,.75)
    chrome=mat("Machined alloy",(.68,.72,.76,1),.9,.18)
    white=mat("Headlamp lenses",(.85,.91,1,1),.15,.12)
    red=mat("Tail lamps",(.58,.018,.02,1),.2,.22)
    body=block("Body - panel morph",(0,0,1.05),(4.43,1.72,.72),silver,.22)
    morph(body,((0,0,1.05),(4.43,1.72,.72)),((0,0,1.05),(4.49,1.78,.78)),frames)
    cabin=block("Roof and cabin",(-.23,0,1.66),(2.3,1.53,.61),silver,.16)
    morph(cabin,((-.23,0,1.66),(2.3,1.53,.61)),((-.14,0,1.68),(2.24,1.57,.57)),frames)
    windshield=block("Windshield",(.53,0,1.68),(.07,1.38,.45),glass,.03)
    morph(windshield,((.53,0,1.68),(.07,1.38,.45)),((.58,0,1.68),(.09,1.41,.43)),frames)
    hood=block("Power dome", (1.22,0,1.46),(.83,.82,.055),silver,.08)
    morph(hood,((1.22,0,1.46),(.83,.82,.055)),((1.25,0,1.48),(1.05,1.02,.13)),frames)
    for side in (-1,1):
        for x in (-1.32,1.37):
            bpy.ops.mesh.primitive_torus_add(major_segments=40,minor_segments=12,location=(x,side*.88,.56),rotation=(math.pi/2,0,0),major_radius=.35,minor_radius=.115)
            tire=bpy.context.object; tire.name="Tire"; tire.data.materials.append(black)
            bpy.ops.mesh.primitive_cylinder_add(vertices=40,radius=.29,depth=.055,location=(x,side*.96,.56),rotation=(math.pi/2,0,0))
            rim=bpy.context.object; rim.name="Alloy wheel"; rim.data.materials.append(chrome)
        lamp=block("Front headlight E36 to E46", (2.205,side*.55,1.16),(.06,.43,.20),white,.035)
        morph(lamp,((2.205,side*.55,1.16),(.06,.43,.20)),((2.24,side*.56,1.19),(.09,.49,.24)),frames)
        tail=block("Rear tail lamp",(-2.2,side*.56,1.16),(.06,.42,.18),red,.025)
        morph(tail,((-2.2,side*.56,1.16),(.06,.42,.18)),((-2.23,side*.58,1.16),(.08,.47,.21)),frames)
        mirror=block("Side mirror",(.35,side*1.01,1.55),(.24,.18,.13),silver,.06)
        morph(mirror,((.35,side*1.01,1.55),(.24,.18,.13)),((.45,side*1.05,1.53),(.28,.2,.13)),frames)
        arch=block("Wider fender", (1.36,side*.87,1.03),(.92,.10,.46),silver,.12)
        morph(arch,((1.36,side*.87,1.03),(.92,.10,.46)),((1.36,side*.91,1.04),(1.06,.16,.50)),frames)
    for side in (-1,1):
        grille=block("Twin kidney grille",(2.235,side*.17,1.09),(.07,.26,.23),black,.05)
        morph(grille,((2.235,side*.17,1.09),(.07,.26,.23)),((2.275,side*.17,1.10),(.09,.29,.26)),frames)
    floor=block("Studio floor",(0,0,-.045),(200,200,.08),mat("Floor",(.045,.05,.06,1),.2,.48),0)
    bpy.ops.object.camera_add(location=(6,-8,3.8))
    cam=bpy.context.object; cam.name="Orbit camera"; scene.camera=cam; cam.data.lens=42
    for f in (1,frames//2,frames):
        t=(f-1)/max(1,frames-1); ang=-.93+t*.65
        cam.location=(10*math.cos(ang),10*math.sin(ang),3.7)
        look(cam,(0,0,1.05)); cam.keyframe_insert(data_path="location",frame=f); cam.keyframe_insert(data_path="rotation_euler",frame=f)
    for pos,power,size in (((1,-4,7),1100,5),((-5,1,5),850,4),((3,5,6),1000,4)):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object; l.data.energy=power; l.data.shape="DISK"; l.data.size=size; look(l,(0,0,1))
    world=bpy.data.worlds.new("Studio world"); world.use_nodes=True
    world.node_tree.nodes["Background"].inputs[0].default_value=(.09,.10,.13,1)
    scene.world=world
    scene.render.image_settings.file_format="PNG"
    out=Path(a.output).resolve(); out.parent.mkdir(parents=True,exist_ok=True)
    scene.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=str(out))
    print("MORPH_SCENE_OK",json.dumps({"frames":frames,"fps":60,"resolution":[scene.render.resolution_x,scene.render.resolution_y],"note":"original approximate concept geometry; not photorealistic BMW models"}))

if __name__=="__main__": main()
