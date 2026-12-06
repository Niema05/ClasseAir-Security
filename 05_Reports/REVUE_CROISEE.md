# Revue croisée — fiche en V

Les résultats sont laissés vides pour l'équipe après manipulation. Les
références pointent vers le sketch TD original, pas vers la copie de proposition.

| Exigence fiche V | Code TD actuel (lignes) | Essai | Obtenu | OK/KO | Verdict équipe | Équipe TD |
|---|---|---|---|---|---|---|
| V-SEC1 | CO2 borné dans `sample()` (`sketch.ino`, lignes 300–303), estimation exige aussi des capteurs valides (`ligne 182`). | Dépasser 5 000 ppm ; aucune estimation ne doit être affichée. |  |  |  |  |
| V-SEC2 | Anti-rebond 50 ms : `DEBOUNCE_MS` et `DebouncedInput::update()` (`sketch.ino`, lignes 22, 75–81) ; CLIM (`lignes 417–420`). | Maintien et appuis rapprochés sur CLIM ; une seule bascule. |  |  |  |  |
| V-SUR1 | Voyant rouge `refreshScreen()` (`sketch.ino`, ligne 271) ; seuil DHT 10 s (`ligne 25`) ; message défaut (`lignes 231, 250`). | Débrancher SDA ; message défaut et voyant rouge. |  |  |  |  |
| V-SUR2 | `acOn` bascule au bouton CLIM (`sketch.ino`, lignes 417–420) ; aucun watchdog dans le sketch TD. | CLIM pendant le défaut ; puis essai séparé de blocage logiciel sur la copie. |  |  |  |  |

## Question de revue

Une mesure de sécurité peut-elle gêner une mesure de sûreté, ou l'inverse ?
En cas de perte du cloud, le contrôle manuel local reste prioritaire.

**Verdict de la revue croisée :** à remplir.  
**Équipe TD :** à remplir.
