# Percée — prototype Blender

Prototype isolé de l'application existante. Il crée un cube animé, une caméra, trois lumières, un sol, puis rend une vidéo MP4 muette avec Cycles (CPU). Le fichier JSON contrôle la résolution, le nombre d'images, les FPS et la couleur. Aucun service d'IA externe, secret ou GPU payant n'est utilisé.

## Exécuter sur un ordinateur Linux avec Blender, FFmpeg et FFprobe

Depuis la racine du dépôt :

```sh
blender -b --factory-startup --python-exit-code 1 --python blender/create_scene.py -- --config scenes/example.json --output output/scene.blend
blender -b output/scene.blend --python-exit-code 1 --python blender/render.py -- --output output
```

Utiliser un dossier de rendu neuf à chaque essai. Les fichiers produits sont scene.blend, preview.png, cube_demo.mp4 et verification.json. Les images intermédiaires sont dans output/frames.

## Test GitHub Actions

Le workflow est limité à la branche feature/blender-prototype et aux dépôts publics pour les exécuteurs standard gratuits. Il se lance au push d'un changement du prototype, et à terme manuellement via workflow_dispatch lorsque GitHub permet le déclenchement (le workflow doit être sur la branche par défaut). Le test utilise un aperçu de 24 images, un délai de 15 minutes et une rétention d'un jour. GitHub Actions sert uniquement à construire et tester le moteur du dépôt, pas à héberger une ferme de rendu généraliste.

Les résultats sont accessibles depuis l'exécution Actions > Artifacts > blender-cube-preview. Les artefacts et journaux étant potentiellement accessibles sur ce dépôt public, ne jamais y placer de contenu privé ou de clé d'accès.

La commande directe en langage naturel depuis le Dot, l'export de scènes générales et la restitution automatique restent des étapes ultérieures. Aucun changement de main ou de l'interface existante n'est requis pour ce test.
