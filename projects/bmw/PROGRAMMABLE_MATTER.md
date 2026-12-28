# Programmable-metal car transformation

Original visual effects study inspired by the general particle/tendril concept discussed by ILM artists in [this interview](https://www.fxguide.com/fxfeatured/age-of-extinction-ilm-turns-up-its-transformers-toolset/). No film footage, characters, soundtrack, or third-party movie assets are used. The output uses the two previously obtained licensed car assets for private noncommercial use: E36 [whega, CC BY 4.0](https://www.thingiverse.com/thing:5087425), E46 [Lexyc16, CC BY-NC 4.0](https://sketchfab.com/3d-models/bmw-m3-e46-a067132c75f5456daa4f60c4001337d7).

The 26,000 fragments are sampled directly from the two actual mesh surfaces, matched in spatial order, animated along four coherent curved streams and reassembled using dynamic material masks. Source and destination car geometry is intact at endpoints; no whole-car crossfade. Metallic cubes change finish while traveling, and sparse geometric filaments follow the flows. Three previews were iteratively inspected, with version 3 selected after improving flowing paths and removing fully hidden body geometry.

This is an original stylized VFX study, not a reconstruction of movie effects or a physically accurate material.

```sh
# Run after studio_e36.py created studio_e36_v1.blend locally; licensed assets remain local.
blender -b --disable-autoexec studio_e36_v1.blend --python transformium_morph.py -- 180 960 540 12 26000 test
mkdir -p matter_v3_frames
blender -b --disable-autoexec programmable_matter_v3.blend -o "$PWD/matter_v3_frames/frame_" -F PNG -s 1 -e 180 -a
```

The shorter preview uses native 60fps frames; the 10-second Full HD version would regenerate the scene with `600 1920 1080` and the selected sample/particle counts. For CPU rendering, the separately downloaded official open-source Intel Open Image Denoise tool can denoise the images locally. No paid services, no general-purpose GitHub Actions rendering, and no licensed asset files are committed.
