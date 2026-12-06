# Analyse des risques ClasseAir+

## Périmètre et hypothèses

ClasseAir+ est entièrement simulé dans Wokwi : le CO2 est synthétique et le
DHT22 représente la température et l'humidité extérieures. La chaîne cible
ESP32 → MQTT/TLS → service Python → InfluxDB → Streamlit est une évolution,
pas une intégration actuellement présente dans le sketch TD. Cette analyse
reprend la fiche « Panne ou attaque ? » et doit être confirmée par les équipes.

## Points d'accès

| Repère | Point d'accès | Exposition |
|---|---|---|
| 01 | Capteur : CO2 synthétique + DHT22 | Contact |
| 02 | Carte : ESP32 + boutons Wokwi | Contact |
| 03 | Actionneur : LED = climatisation | Contact |
| 04 | Réseau : Wi-Fi simulé + broker MQTT/TLS | Distant |
| 05 | Débogage et maintenance : administration Streamlit | Distant |
| 06 | Alimentation et boîtier | Contact |

## Menaces STRIDE et défaillances

Les valeurs G et V sont sur 1–4. Le score est G × V.

| ID | Repère | STRIDE | Scénario / panne | Propriété ou effet | G | V | G×V |
|---|---:|:---:|---|---|---:|---:|---:|
| M1 | 01 | T | Valeur de CO2 simulée falsifiée à la source | Intégrité | 3 | 2 | 6 |
| M2 | 04 | S | Un client se fait passer pour l'ESP32 d'une salle | Intégrité | 4 | 3 | 12 |
| M3 | 04 | D | Le broker est rendu indisponible | Disponibilité | 3 | 2 | 6 |
| M4 | 05 | E | Un compte enseignant obtient les droits administrateur | Intégrité | 3 | 3 | 9 |
| M5 | 06 | D | Alimentation de la carte interrompue volontairement | Disponibilité | 2 | 2 | 4 |
| D1 | 01 | — | Lecture de CO2 invalide | Durée d'aération indisponible | 2 | 2 | 4 |
| D2 | 02 | — | Blocage de l'ESP32 | Mesures et boutons figés | 3 | 2 | 6 |
| D3 | 03 | — | Défaillance de la LED | État de la climatisation illisible | 2 | 2 | 4 |
| D4 | 04 | — | Coupure Wi-Fi | Mesures périmées et commande distante non confirmée | 3 | 3 | 9 |
| D5 | 06 | — | Coupure d'alimentation | Carte arrêtée, commande locale indisponible | 3 | 2 | 6 |

## Matrice des risques (triée par G×V décroissant)

| Rang | ID | G×V | Traitement proposé |
|---:|---|---:|---|
| 1 | M2 | 12 | Authentifier les clients et limiter chaque compte aux topics de sa salle (SEC1). |
| 2 | M4 | 9 | Vérifier les rôles côté exécution et journaliser les refus (SEC2). |
| 3 | D4 | 9 | Retirer l'estimation après expiration des données (SUR1). |
| 4 | M1 | 6 | Contrôler les bornes et refuser toute estimation si une mesure est invalide. |
| 5 | M3 | 6 | Signaler l'indisponibilité et conserver la commande manuelle locale prioritaire. |
| 6 | D2 | 6 | Reprise après blocage logiciel par watchdog (SUR2), à intégrer et tester sur la copie du sketch. |
| 7 | D5 | 6 | Documenter la perte de commande locale et tester le redémarrage de la simulation. |
| 8 | M5 | 4 | Risque résiduel matériel ; aucune alimentation réelle n'est testée ici. |
| 9 | D1 | 4 | Signaliser la mesure invalide et ne pas produire d'estimation. |
| 10 | D3 | 4 | Vérifier visuellement les voyants et prévoir une indication indépendante. |

## Exigences de la fiche « Panne ou attaque ? »

| ID | Exigence cible | Menace/panne | Essai vérifiable | Résultat attendu | Niveau V proposé | G×V après |
|---|---|---|---|---|---:|---:|
| SEC1 | Refuser 100 % des publications hors topics autorisés. | M2 | Publier avec l'identité d'une salle vers une autre salle et vérifier le refus broker. | Le broker refuse chaque publication hors ACL. | 6 | 4 |
| SEC2 | Refuser 100 % des actions admin demandées par un enseignant. | M4 | Appeler chaque action admin par l'API d'exécution avec le rôle teacher. | Action non exécutée, refus journalisé. | 5 | 3 |
| SUR1 | Retirer l'estimation dès que le dernier relevé valide a plus de 15 s. | D4 | Injecter un dernier relevé valide, avancer l'horloge au-delà de 15 s. | Badge périmé et aucune estimation affichée. | 6 | 6 |
| SUR2 | Rétablir le contrôle local en 10 s maximum après un blocage logiciel, par watchdog. | D2 | Bloquer le logiciel dans la copie instrumentée et mesurer la reprise. | Redémarrage puis contrôle local disponible en ≤10 s. | 5 | 4 |

**Niveau V et G×V après : à confirmer par l'équipe.** Une procédure d'essai
ou un test local ne vaut pas validation intégration ni validation Wokwi.

## Exigences de la fiche en V (V2, Wokwi seul)

| ID | Exigence | Manipulation | Résultat attendu |
|---|---|---|---|
| V-SEC1 | Une valeur impossible ne produit pas d'estimation. | Dépasser une borne CO2 ou invalider le capteur. | Estimation absente et erreur visible. |
| V-SEC2 | Un appui ne produit pas plusieurs actions (anti-rebond 50 ms). | Maintenir puis rapprocher les appuis. | Une seule bascule par appui stable. |
| V-SUR1 | Un capteur invalide déclenche un message de défaut et le voyant rouge. | Débrancher SDA du DHT22. | Défaut affiché et voyant rouge allumé. |
| V-SUR2 | Le bouton CLIM garde la priorité manuelle. | Actionner CLIM pendant un défaut. | La commande locale reste opérante. |

Les codes des deux fiches sont distincts : le préfixe `V-` désigne uniquement
la fiche en V.

| Fiche en V | Fiche système cible | Correspondance |
|---|---|---|
| V-SEC1 | — | Validation locale de valeurs ; SEC1 concerne l'autorisation MQTT. |
| V-SEC2 | — | Anti-rebond ; SEC2 concerne les autorisations applicatives. |
| V-SUR1 | SUR1 | Proche, mais SUR1 cible la fraîcheur de 15 s sur la chaîne système. |
| V-SUR2 | SUR2 | Partielle : priorité manuelle ≠ reprise watchdog après blocage. |
| — | SEC1 | Aucun équivalent dans la fiche V2. |
| — | SEC2 | Aucun équivalent dans la fiche V2. |

## Mesures et seuils

- Publication cible : toutes les 5 s.
- Fraîcheur système : 15 s. Le sketch TD actuel utilise 10 s pour la donnée
  DHT, valeur plus stricte, mais ce délai seul ne valide pas toute la chaîne.
- Commande : valide pendant 30 s ; une commande datée du futur de plus de 2 s
  est refusée.
- CO2 synthétique valide : 350–5 000 ppm.
- ENF1 : au moins 114 mesures sur 120 attendues en 10 minutes ; au plus 6
  mesures manquantes, soit 30 s de coupure cumulée. Une coupure de 15 s
  consomme 3 mesures.

**Précision de seuil :** deux coupures de 15 s consomment exactement 6
mesures manquantes et passent donc le seuil ENF1 de 114/120. Le test demandé
initialement qui les faisait échouer contredisait cette formule. Après choix
de l'utilisateur, le seuil explicite 114/120 prime et le test vérifie ce cas
à la limite ; 113/120 échoue.

## Revue croisée

Une mesure de sécurité peut gêner la sûreté si l'authentification distante ou
la perte du cloud bloque un contrôle nécessaire. Inversement, une mesure de
sûreté (commande d'urgence) peut contourner une autorisation de sécurité si
elle est exposée à distance sans contrôle. L'exigence prioritaire est que le
contrôle manuel local reste disponible et prioritaire en cas de perte du cloud.

**Verdict de la revue croisée :** à remplir après revue.  
**Équipe TD :** à remplir.
