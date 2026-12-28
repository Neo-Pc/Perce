"""Render a .blend file and encode a verified silent MP4; run with Blender -b."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

import bpy


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    out = a.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    frames = out / "frames"
    frames.mkdir(exist_ok=True)
    scene = bpy.context.scene
    if not scene.camera:
        raise RuntimeError("Scene has no camera")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError("FFmpeg and FFprobe are required")
    if list(frames.glob("frame_*.png")):
        raise RuntimeError("Output frame directory must be empty")
    scene.render.filepath = str(frames / "frame_")
    scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(animation=True)
    images = sorted(frames.glob("frame_*.png"))
    expected = scene.frame_end - scene.frame_start + 1
    if len(images) != expected or any(p.stat().st_size == 0 for p in images):
        raise RuntimeError(f"Expected {expected} nonempty frames, found {len(images)}")
    if hashlib.sha256(images[0].read_bytes()).digest() == hashlib.sha256(images[len(images)//2].read_bytes()).digest():
        raise RuntimeError("Animation did not change")
    shutil.copyfile(images[len(images)//2], out/"preview.png")
    video = out / "cube_demo.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-framerate", str(scene.render.fps), "-start_number", str(scene.frame_start),
                    "-i", str(frames / "frame_%04d.png"), "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(video)], check=True)
    probe = subprocess.run(["ffprobe", "-v", "error", "-count_frames",
                            "-select_streams", "v:0", "-show_entries",
                            "stream=codec_name,width,height,avg_frame_rate,nb_read_frames",
                            "-of", "json", str(video)], text=True, capture_output=True, check=True)
    data = json.loads(probe.stdout)
    stream = data["streams"][0]
    if int(stream["nb_read_frames"]) != expected:
        raise RuntimeError("MP4 frame count mismatch")
    if (stream["width"], stream["height"]) != (scene.render.resolution_x, scene.render.resolution_y):
        raise RuntimeError("MP4 dimensions mismatch")
    (out / "verification.json").write_text(json.dumps(data, indent=2)+"\n")
    print("RENDER_OK", json.dumps(data))


if __name__ == "__main__":
    main()
