# Mechanical M3 E36 → E46 study

This version uses two actual third-party model assets and a mechanical panel animation. Source assets and all derived Blender/MP4 files are intentionally not committed. Use locally for the private non-commercial study only.

## Assets and credit
- **E36**: [BMW M3 E36 by whega](https://www.thingiverse.com/thing:5087425), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Download as guest and extract into `e36_whega/` so `files/m3_e36_all.stl` is present.
- **E46**: [BMW M3 E46 by Lexyc16](https://sketchfab.com/3d-models/bmw-m3-e46-a067132c75f5456daa4f60c4001337d7), [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Use the author's authorized Blender source. The repaired materials and model derivatives are for personal non-commercial use.

## Local workflow (Blender 4.3.2 + FFmpeg)
Run in this directory with the source files available. Do not execute embedded scripts from downloaded files.

```sh
blender -b --disable-autoexec m3e46_Lexyc16.blend --python studio_e46.py -- studio_e46_v2.blend 120 1920 1080 12
blender -b --disable-autoexec studio_e46_v2.blend --python studio_e36.py
blender -b --disable-autoexec studio_e36_v1.blend --python mechanical_morph.py -- 180 960 540 14 test
mkdir -p mechanical_v2_frames
blender -b --disable-autoexec mechanical_morph_v2.blend -o "$PWD/mechanical_v2_frames/frame_" -F PNG -s 1 -e 180 -a
ffmpeg -framerate 60 -start_number 1 -i mechanical_v2_frames/frame_%04d.png -vf 'hqdn3d=9:7:9:7,nlmeans=s=3:p=5:r=9' -c:v libx264 -preset fast -crf 18 -pix_fmt yuv420p -movflags +faststart preview.mp4
```

The full source surfaces are cut into anatomical panels using interpolated polygon clipping, paired via nearest surface BVH, animated with shape keys, rigid panel motion and articulated linkages. Both source models are independently authored meshes; this is a stylized mechanical transformation, not an OEM-exact CAD match. The current proof stage uses true 60 fps at 960×540; the 10-second 1080p final will require more CPU rendering. Five representative 960×540 poses have been rendered and inspected. No paid services or general-purpose GitHub Actions rendering are used.
