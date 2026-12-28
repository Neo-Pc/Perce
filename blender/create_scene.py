"""Build the reproducible Percée cube demo using Blender's embedded Python."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:])


def validate(cfg):
    for key, lo, hi in (("width", 64, 1920), ("height", 64, 1080),
                        ("fps", 1, 60), ("frames", 2, 600), ("samples", 1, 128)):
        value = cfg.get(key)
        if type(value) is not int or not lo <= value <= hi:
            raise ValueError(f"{key} must be an integer from {lo} to {hi}")
    if cfg["width"] % 2 or cfg["height"] % 2:
        raise ValueError("MP4 requires even image dimensions")
    color = cfg.get("cube_color")
    if not isinstance(color, list) or len(color) != 4 or any(
        type(x) not in (int, float) or not math.isfinite(x) or not 0 <= x <= 1 for x in color
    ):
        raise ValueError("cube_color must be four finite values in [0,1]")


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def material(name, color, roughness, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def light(name, location, energy, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.shape, data.size, data.color = energy, "DISK", size, color
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    aim(obj, (0, 0, 1))
    return obj


def main():
    a = args()
    cfg = json.loads(a.config.read_text(encoding="utf-8"))
    validate(cfg)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.mesh.primitive_cube_add(size=1.6, location=(0, 0, 1.2))
    cube = bpy.context.object
    cube.name = "Percee_Cube"
    cube.data.materials.append(material("Blue ceramic", cfg["cube_color"], 0.23, 0.2))
    bevel = cube.modifiers.new("Soft edges", "BEVEL")
    bevel.width, bevel.segments = 0.09, 3
    cube.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    # Sample motion at each frame to avoid animation API differences across Blender versions.
    for frame in range(1, cfg["frames"] + 1):
        t = (frame - 1) / cfg["frames"]
        angle = 2 * math.pi * t
        cube.rotation_euler = (0.20 * math.sin(angle), 0.13 * math.cos(angle), angle)
        cube.location = (0, 0, 1.21 + 0.20 * (1 - math.cos(angle)))
        cube.keyframe_insert(data_path="location", frame=frame)
        cube.keyframe_insert(data_path="rotation_euler", frame=frame)
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
    floor = bpy.context.object
    floor.name = "Studio floor"
    floor.data.materials.append(material("Charcoal stage", (0.035, 0.045, 0.07, 1), 0.42))
    bpy.ops.object.camera_add(location=(4.5, -6.5, 3.8))
    camera = bpy.context.object
    camera.name = "Studio Camera"
    camera.data.lens = 48
    aim(camera, (0, 0, 1.15))
    scene.camera = camera
    light("Key", (2.5, -3.2, 5), 650, 3.1, (0.81, 0.90, 1))
    light("Fill", (-3.5, -1.5, 3), 280, 2.8, (1, 0.72, 0.47))
    light("Rim", (1.5, 3, 4), 450, 2.5, (0.40, 0.68, 1))
    world = bpy.data.worlds.new("Studio world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.09, 0.09, 0.09, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.4
    scene.world = world
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = cfg["samples"]
    scene.cycles.use_denoising = False  # Some distro builds lack OpenImageDenoise.
    scene.render.resolution_x = cfg["width"]
    scene.render.resolution_y = cfg["height"]
    scene.render.resolution_percentage = 100
    scene.render.fps = cfg["fps"]
    scene.frame_start, scene.frame_end = 1, cfg["frames"]
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = "//frames/frame_"
    scene.frame_set(1)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(a.output.resolve()))
    print(f"SCENE_OK: {a.output} | {cfg['frames']} frames at {cfg['fps']} fps")


if __name__ == "__main__":
    main()
