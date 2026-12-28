"""Build a scene from bounded declarative JSON; no generated Python is executed."""
import argparse
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from create_scene import aim, material, light

SHAPES = {"cube", "sphere", "cylinder", "cone", "torus"}


def number(x, low, high, label):
    if type(x) not in (int, float) or not math.isfinite(x) or not low <= x <= high:
        raise ValueError(f"{label}: expected a number in [{low}, {high}]")
    return x


def integer(x, low, high, label):
    if type(x) is not int:
        raise ValueError(f"{label}: expected an integer")
    return number(x, low, high, label)


def vector(x, n, low, high, label):
    if not isinstance(x, list) or len(x) != n:
        raise ValueError(f"{label}: expected {n} numbers")
    return tuple(number(v, low, high, label) for v in x)


def fields(obj, allowed, label):
    if not isinstance(obj, dict) or set(obj) - set(allowed.split()):
        raise ValueError(f"{label}: unsupported field(s)")


def transform(obj, item):
    if "position" in item:
        obj.location = vector(item["position"], 3, -50, 50, "position")
    if "rotation_deg" in item:
        obj.rotation_euler = [math.radians(v) for v in vector(item["rotation_deg"], 3, -7200, 7200, "rotation_deg")]
    if "scale" in item:
        obj.scale = vector(item["scale"], 3, 0.02, 10, "scale")


def primitive(shape):
    if shape == "cube":
        bpy.ops.mesh.primitive_cube_add(size=2)
    elif shape == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16)
    elif shape == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(vertices=32)
    elif shape == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=32)
    elif shape == "torus":
        bpy.ops.mesh.primitive_torus_add(major_segments=32, minor_segments=12, major_radius=0.8, minor_radius=0.2)
    else:
        raise ValueError("Unsupported primitive")
    return bpy.context.object


def build(spec, output):
    fields(spec, "version render objects camera lights floor background", "scene")
    if spec.get("version") != 1:
        raise ValueError("Expected scene version 1")
    cfg = spec["render"]
    fields(cfg, "width height fps frames samples", "render")
    width = integer(cfg["width"], 64, 1920, "width")
    height = integer(cfg["height"], 64, 1080, "height")
    fps = integer(cfg["fps"], 1, 60, "fps")
    total = integer(cfg["frames"], 2, 600, "frames")
    samples = integer(cfg["samples"], 1, 128, "samples")
    if width % 2 or height % 2:
        raise ValueError("MP4 dimensions must be even")
    objects = spec["objects"]
    if not isinstance(objects, list) or not 1 <= len(objects) <= 16:
        raise ValueError("Scene requires 1–16 objects")
    lamps = spec["lights"]
    if not isinstance(lamps, list) or not 1 <= len(lamps) <= 5:
        raise ValueError("Scene requires 1–5 lights")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    names = set()
    for item in objects:
        fields(item, "name shape position rotation_deg scale color roughness metallic keyframes", "object")
        name, shape = item["name"], item["shape"]
        if not isinstance(name, str) or not 1 <= len(name) <= 64 or name in names or shape not in SHAPES:
            raise ValueError("Object names must be unique; use a supported shape")
        names.add(name)
        obj = primitive(shape)
        obj.name = name
        transform(obj, item)
        color = vector(item["color"], 4, 0, 1, "color")
        rough = number(item.get("roughness", 0.4), 0.05, 1, "roughness")
        metal = number(item.get("metallic", 0), 0, 1, "metallic")
        obj.data.materials.append(material(name, color, rough, metal))
        if shape in {"sphere", "torus"}:
            for poly in obj.data.polygons:
                poly.use_smooth = True
        keys = item.get("keyframes", [])
        if not isinstance(keys, list) or len(keys) > 40:
            raise ValueError("At most 40 keyframes per object")
        previous = 0
        for key in keys:
            fields(key, "frame position rotation_deg scale", "keyframe")
            frame = integer(key["frame"], 1, total, "frame")
            if frame <= previous:
                raise ValueError("Keyframes must be sorted and unique")
            previous = frame
            transform(obj, key)
            for prop in ("location", "rotation_euler", "scale"):
                obj.keyframe_insert(data_path=prop, frame=frame)

    floor = spec.get("floor")
    if floor is not None:
        fields(floor, "color roughness", "floor")
        bpy.ops.mesh.primitive_plane_add(size=200)
        obj = bpy.context.object
        obj.name = "Stage"
        obj.data.materials.append(material("Stage", vector(floor["color"], 4, 0, 1, "floor color"), number(floor.get("roughness", 0.5), 0.05, 1, "floor roughness")))
    for i, lamp in enumerate(lamps):
        fields(lamp, "position energy size color", "light")
        light(f"Area_{i+1}", vector(lamp["position"], 3, -50, 50, "light position"), number(lamp["energy"], 1, 3000, "energy"), number(lamp["size"], 0.1, 15, "size"), vector(lamp.get("color", [1,1,1]), 3, 0, 1, "light color"))
    cam = spec["camera"]
    fields(cam, "position target lens", "camera")
    pos = vector(cam["position"], 3, -50, 50, "camera position")
    target = vector(cam["target"], 3, -50, 50, "camera target")
    if (Vector(pos)-Vector(target)).length < 0.1:
        raise ValueError("Camera position and target must differ")
    bpy.ops.object.camera_add(location=pos)
    camera = bpy.context.object
    camera.data.lens = number(cam.get("lens", 48), 20, 100, "lens")
    aim(camera, target)
    scene.camera = camera
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = vector(spec.get("background", [0.09,0.09,0.09,1]),4,0,1,"background")
    world.node_tree.nodes["Background"].inputs[1].default_value = .4
    scene.world = world
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = width,height,100
    scene.render.fps = fps
    scene.frame_start, scene.frame_end = 1,total
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = "//frames/frame_"
    scene.frame_set(1)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()))
    print(f"SPEC_OK: {len(objects)} objects, {total} frames, {fps} fps")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.spec.stat().st_size > 65536:
        raise ValueError("Scene specification exceeds 64 KiB")
    build(json.loads(args.spec.read_text(encoding="utf-8")), args.output)


if __name__ == "__main__":
    main()
