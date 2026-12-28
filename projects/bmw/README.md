# BMW M3 transformation — stage 2: detailed E46 and performance

The first procedural animation was a technical prototype, not an accurate automotive model. This stage uses a more detailed authored E46 mesh with separate body, wheels, brakes, optics and interior. The E36 replacement and the actual geometric correspondence between the two models remain to be implemented.

**Source:** BMW M3 E46, Lexyc16, https://sketchfab.com/3d-models/bmw-m3-e46-a067132c75f5456daa4f60c4001337d7 — CC BY-NC 4.0, https://creativecommons.org/licenses/by-nc/4.0/ . The author provides an original .blend link in the description. Accessed 28 December 2026. Noncommercial personal project. Changes: remove missing logos/license plates, replace missing-texture materials with local PBR materials, ground/center model, add studio lighting and camera motion. The asset itself and any derivative Blender files are not included in this public repository.

E36 candidate: BMW E36 M3 by Martin Trafas (TinoD2, formerly d2epetto), CC BY 4.0, https://sketchfab.com/3d-models/bmw-e36-m3-762b90efd3dc413cb61c3e3c8097b8ac . The official download needs a free signed-in account; not yet obtained. Do not use extracted proprietary game models.

Render only in Percée's cloud with authorized assets, not in GitHub Actions:
```sh
blender -b --disable-autoexec /path/to/authorized/m3e46.blend --python-exit-code 1 --python projects/bmw/studio_e46.py -- studio_e46.blend 120 1920 1080 12
blender -b --disable-autoexec studio_e46.blend -o /path/to/frames/frame_ -F PNG -a
ffmpeg -framerate 60 -start_number 1 -i /path/to/frames/frame_%04d.png -vf hqdn3d=4:3:6:4.5 -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart e46_preview.mp4
```

Measured on the original procedural scene, same 1920x1080 frame: Cycles 24 fixed samples 22.45s; Cycles 12 adaptive samples 11.79s (roughly 47% less time, noise tradeoff). Detailed E46 scene: first frame rendered in 11.42s at 1920x1080, 12 adaptive samples. A headless Eevee attempt hit EGL context errors; no usable GPU identified. Image quality is checked visually; these are indicative local timings, not guaranteed final render speeds.

The current stage is an E46 studio preview at real 60 fps, **not the completed E36-to-E46 transformation**. Full 10-second target requires both accurate meshes and validated animation. No paid services. No main branch changes.
