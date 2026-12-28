# BMW M3 E36 → E46 : prototype de transformation détaillé
Modèle 3D original procédural inspiré des références BMW M, sans maillages externes ni logos. Les proportions, profils de carrosserie, optiques et détails sont approximatifs : il ne s'agit pas de modèles CAO BMW ni d'un rendu photoréaliste garanti.

Références visuelles descriptives : 
- https://www.bmw-m.com/en/topics/magazine-article-pool/bmw-m3-e36-portraet.html
- https://www.bmw-m.com/en/topics/magazine-article-pool/bmw-m3-e46-portraet.html

Le script construit des sections de coque avec des arches de roue, une cabine, des surfaces vitrées, des éléments de calandre et d'optiques, des roues à branches, des freins, des garnitures et une caméra studio. Le morphing continu utilise des shape keys et des transformations animées décalées, sans fondu entre deux images. Aucun fichier externe nécessaire.

```sh
blender -b --factory-startup --python-exit-code 1 --python blender/bmw_morph_detailed.py -- --out output/detailed.blend --frames 120 --width 640 --height 360 --samples 24
blender -b output/detailed.blend --python-exit-code 1 --python blender/render.py -- --output output --video-name bmw_detailed_preview.mp4
```

Le rendu complet cible 600 images à 60 FPS et 1920×1080 ; le temps CPU doit être estimé après aperçu et peut être très long. Le test GitHub dédié ne calcule que quatre images. Les rendus artistiques lourds ont lieu dans le cloud de Percée, pas dans GitHub Actions. Aucun service payant.
