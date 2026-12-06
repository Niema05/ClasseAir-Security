# Résultats locaux — exécution réelle

Date d'exécution : **2026-11-26 15:14:20 UTC**  
Python : **Python 3.13.3**  
Commande exécutée : `PYTHON=.venv/bin/python ./scripts/check.sh`

La sortie brute de la commande :

```text
Python: Python 3.13.3

== unittest: 02_MQTT_Security (test_*.py) ==
.....
----------------------------------------------------------------------
Ran 5 tests in 0.011s

OK

== unittest: 03_Application_Security (test_*.py) ==
........
----------------------------------------------------------------------
Ran 8 tests in 0.004s

OK

== unittest: 03_Application_Security (security_test.py) ==
.............
----------------------------------------------------------------------
Ran 13 tests in 5.888s

OK

== unittest: 04_Availability (test_*.py) ==
................
----------------------------------------------------------------------
Ran 16 tests in 0.002s

OK

== unittest: 07_Data_Protection (test_*.py) ==
.......
----------------------------------------------------------------------
Ran 7 tests in 0.002s

OK

== py_compile ==
PASS: Python sources compile

== local secret-pattern scan ==
PASS: no configured secret patterns found

SUMMARY: all local tests, compilation and secret-pattern scan passed
```

**Résultat local :** 49 tests réussis, `py_compile` réussi et les motifs
locaux configurés n'ont révélé aucun secret.

## Essais d'intégration (broker, InfluxDB, Streamlit)

### Broker MQTT TLS/ACL — RÉUSSI

Date d'exécution : **2026-11-26**  
Commande : `./02_MQTT_Security/scripts/run_mqtt_tests.sh`  
Résultat : **9/9 vérifications réussies** sur le broker Mosquitto de test isolé.

```text
PASS: authorized test-topic publish
PASS: cross-room publish rejected
PASS: wildcard subscription cannot read other rooms
PASS: Streamlit measurement publish rejected
PASS: Python command publish rejected
PASS: wrong TLS hostname rejected
PASS: wrong CA rejected
PASS: command delivered only to the intended room
PASS: anonymous connection rejected
```

Ce résultat valide le broker de test local, pas un déploiement de production
ni l'intégration des mesures entre MQTT, InfluxDB et Streamlit.

### InfluxDB — RÉUSSI

Date d'exécution : **2026-11-26**  
Commande : `python3 03_Application_Security/influx_security_test.py`  
Résultat : **2/2 vérifications réussies** sur l'instance InfluxDB locale.

```text
PASS: service token can query the configured bucket
PASS: unauthorized token was denied (HTTP 404)
```

Le jeton autorisé a obtenu HTTP 200 ; le jeton sans accès au bucket a obtenu
HTTP 404, comportement de refus observé par cette instance. La première
exécution échouait car l'ancien test ne reconnaissait pas encore 404 ; la
seconde exécution réussit après correction.

### Interface Streamlit et passerelle — VÉRIFICATION PARTIELLE

Date d'observation : **2026-11-26**  
Commande : `streamlit run streamlit_app.py` depuis `03_Application_Security/`

- Connexion réussie pour `enseignant`, `qualite` et `administrateur`.
- Le rôle `teacher` ne voit pas la page « Journal d'audit » ; les rôles
  `quality` et `admin` voient son entrée de navigation.
- Le code de passerelle `mqtt_subscriber.py` et la lecture InfluxDB de
  Streamlit sont maintenant présents. Les contrôles unitaires valident le
  décodage, la validation des valeurs, la construction du point InfluxDB et la
  conversion du dernier point pour le tableau de bord.
- Ces essais ne constituent pas une preuve de réception en direct : le sketch
  Wokwi ne publie pas encore le payload MQTT et aucun essai de bout en bout
  Wokwi → Mosquitto → Python → InfluxDB → Streamlit n'a été exécuté.

Préparation observée : copie du modèle `users.example.json` et génération
locale de trois hash PBKDF2. Cette observation ne prouve pas que `users.json`
a été rempli ; les comptes doivent être recréés localement pour refaire l'essai.

Restent à exécuter : publier depuis Wokwi vers un broker joignable, lancer le
subscriber avec un jeton InfluxDB limité en écriture, vérifier l'affichage
Streamlit avec un jeton limité en lecture, puis tester le refus d'un mauvais
mot de passe, le contenu du journal et la commande LED avec broker configuré.

## Essais Wokwi

**À EXÉCUTER.** Aucun résultat Wokwi n'a été produit pendant cette exécution.
Ni `wokwi-cli`, ni `arduino-cli`, ni PlatformIO ne sont disponibles ; la copie
ESP32 est **NON COMPILÉE**. Procédure manuelle :
`08_Wokwi_Security/PLAN_ESSAIS_WOKWI.md`. Les colonnes d'observation restent
vides.
