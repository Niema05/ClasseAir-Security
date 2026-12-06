# ClasseAir+ — synthèse Sécurité

## Objectif et périmètre

Ce dossier formalise les menaces, exigences et contrôles d'un projet
entièrement simulé : ESP32/Wokwi, CO2 synthétique et DHT22 extérieur. La chaîne
cible MQTT/TLS, service Python, InfluxDB et Streamlit est encore une évolution.
Le sketch TD original est conservé sans modification.

## Quatre exigences système

- **SEC1 :** refuser toutes les publications MQTT hors topics autorisés.
- **SEC2 :** refuser toutes les actions administrateur demandées par un enseignant.
- **SUR1 :** retirer l'estimation quand le dernier relevé valide a plus de 15 s.
- **SUR2 :** rétablir le contrôle local en ≤10 s après un blocage logiciel par watchdog.

Les exigences locales de la fiche en V ont des codes distincts (`V-SEC1`,
`V-SEC2`, `V-SUR1`, `V-SUR2`) et ne remplacent pas SEC1/SEC2 du système cible.

## Ce qui est prouvé localement

`./scripts/check.sh` exécute les tests unitaires disponibles, la compilation
Python et une recherche locale de motifs de secrets. La sortie réelle et les
limites figurent dans [RESULTATS_LOCAUX.md](RESULTATS_LOCAUX.md). Les tests
couvrent notamment le refus des données hors plage, l'expiration des commandes,
les rôles et journaux, les règles ACL dans l'évaluateur local, la fraîcheur et
les fuites de groupes entre entraînement et test.

## À exécuter / limites

- Broker TLS/ACL isolé : **9/9 vérifications réussies** le 2026-11-26 ;
  résultat détaillé dans `RESULTATS_LOCAUX.md`.
- InfluxDB local : **2/2 vérifications réussies** le 2026-11-26 avec jeton
  autorisé et jeton refusé ; résultat détaillé dans `RESULTATS_LOCAUX.md`.
- Interface Streamlit : trois connexions et visibilité des pages selon les
  rôles observées ; le code de lecture InfluxDB et le subscriber MQTT sont
  ajoutés, mais la publication Wokwi et le parcours bout en bout restent à
  tester.
- Les scénarios manuels Wokwi : `08_Wokwi_Security/PLAN_ESSAIS_WOKWI.md`.
- La compilation du sketch sécurité après confirmation du core Arduino-ESP32.
- L'intégration réelle Wokwi → broker → subscriber → InfluxDB → Streamlit.

Les essais Streamlit complémentaires et les essais Wokwi restent **À EXÉCUTER**.
Le CO2 reste synthétique ; le sketch TD n'a ni watchdog ni MQTT ni rôles.
L'ACL locale n'est qu'un sous-ensemble et le broker Mosquitto réel reste la
référence. Le collecteur MQTT et le lecteur InfluxDB sont présents, mais le
parcours bout en bout vers l'interface reste à valider. Les rôles `teacher`,
`quality`, `admin` sont à confirmer par le groupe.

**Aucune exigence n'est déclarée validée** : l'équipe doit renseigner les
colonnes `Obtenu`, `OK/KO`, `Capture` et `Date` après exécution réelle.
