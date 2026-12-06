# Copie de sécurité pour essais Wokwi

Cette copie est indépendante du sketch TD source. Le dossier contient
`sketch_securite.ino` et des copies du `diagram.json` et de `libraries.txt` du
montage source. Ne pas remplacer ni modifier `06_Wokwi_DHT/sketch.ino`.

Les ajouts au code sont marqués `// SECURITE:`. `security_patch.diff` compare
la copie au sketch TD. Le watchdog est proposé à 8 s, mais la disponibilité
du contrôle local sous 10 s reste à mesurer.

Pour un essai manuel, ouvrir une simulation Wokwi séparée avec le diagramme et
les bibliothèques copiés, puis utiliser le contenu de `sketch_securite.ino`
comme sketch de cette simulation. Remplir
[`PLAN_ESSAIS_WOKWI.md`](PLAN_ESSAIS_WOKWI.md) uniquement après observation.
Cette version est **NON COMPILÉE** dans l'environnement de travail.
