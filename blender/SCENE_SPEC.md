# Décrire une scène à Percée
Une demande en français (exemple : « une boule dorée tourne autour d'un cube bleu sur un plateau sombre ») est traduite par Percée en JSON version 1. Le moteur valide ce fichier et crée les objets via Blender ; il n'exécute pas de texte ou de code fourni dans la description.
 
Le format accepte cube, sphere, cylinder, cone et torus, jusqu'à 16 objets, matériaux PBR, transformations et images-clés, éclairages AREA, caméra et sol optionnel. Voir scenes/studio_orbit.json pour un exemple complet.

```sh
blender -b --factory-startup --python-exit-code 1 --python blender/scene_from_spec.py -- --spec scenes/studio_orbit.json --output output/studio/scene.blend
blender -b output/studio/scene.blend --python-exit-code 1 --python blender/render.py -- --output output/studio
```

Le rendu par défaut reste une vidéo muette MP4. Pour une commande depuis le Dot, Percée crée la spécification et lance Blender dans son environnement de travail, lorsque disponible. Cette étape ne connecte pas encore l'interface index.html ni un serveur distant. GitHub Actions sert uniquement à tester l'exemple générique du moteur. Ne pas publier de descriptions, objets ou scènes privés sur le dépôt public.
