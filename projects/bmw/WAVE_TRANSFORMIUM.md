# BMW M3 transformation – continuous programmable-metal wave

Updated creative direction, Dec 29: a rolling deformation sleeve advances from the front bumper to the rear, creating the E46 behind the conversion front instead of dissolving the entire E36. 44,000 sampled metallic fragments and larger tumbling plates follow short azimuthal paths around nearby bodywork, with fine local filaments. Source/destination material masks travel in the same longitudinal direction and stay separated by a narrow active band. Six real camera views follow the active region (wide, nose, hood/glass, side/wheels, rear, wide E46). Original VFX, no movie material or soundtrack.

Final = 15 seconds, 900 distinct 1920×1080 frames, 60fps, CPU Cycles with Intel OIDN. No interpolation. E36 whega, https://www.thingiverse.com/thing:5087425, CC BY4.0; E46 Lexyc16, https://sketchfab.com/3d-models/bmw-m3-e46-a067132c75f5456daa4f60c4001337d7, CC BY-NC4.0; personal noncommercial use. No licensed meshes committed to the repository. No paid services or long CI render.

```sh
blender -b --disable-autoexec studio_e36_v1.blend --python wave_transformium_fullhd.py -- 900 1920 1080 10 44000 test
blender -b --disable-autoexec wave_transformium_fullhd.blend -t 8 -o "$PWD/wave_fullhd_frames/frame_" -F PNG -s START -e END -a
python denoise_wave_segment.py START END
```
