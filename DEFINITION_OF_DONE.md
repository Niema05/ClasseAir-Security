# Définition de terminé — preuves disponibles

Une exigence n'est pas déclarée validée par ce tableau. `Prouvé localement`
signifie uniquement que le module/test local correspondant a été exécuté ;
cela ne remplace ni l'intégration ni la validation Wokwi.

| Exigence / livrable | Critère | Commande ou procédure de preuve présente | État |
|---|---|---|---|
| V-SEC1 / SEC1 valeurs | Une valeur CO2/thermo/humidité hors plage ou non finie est refusée. | `python3 -m unittest discover -s 04_Availability -p 'test_*.py'` | Prouvé localement |
| V-SEC2 anti-rebond | Comportement des boutons TD vérifié avec appuis rapprochés. | Essai manuel : `08_Wokwi_Security/PLAN_ESSAIS_WOKWI.md` | À exécuter |
| SEC1 MQTT | Aucune publication ou lecture vers une salle non autorisée, y compris via un filtre wildcard `#`. | `python3 -m unittest discover -s 02_MQTT_Security -p 'test_*.py'` (évaluateur local) ; broker : `./02_MQTT_Security/scripts/run_mqtt_tests.sh` | Prouvé localement (sous-ensemble) ; broker de test 9/9 réussi |
| SEC2 rôles | Un enseignant ne peut lancer une action admin ; chaque refus est journalisé. | `python3 -m unittest discover -s 03_Application_Security -p 'security_test.py'` | Prouvé localement |
| SUR1 fraîcheur | Donnée au-delà de 15 s ou invalide : pas d'estimation actuelle. | `python3 -m unittest discover -s 03_Application_Security -p 'test_*.py'` et `python3 -m unittest discover -s 04_Availability -p 'test_*.py'` | Prouvé localement (modules isolés) |
| SUR2 watchdog | Reprise et contrôle local disponibles en ≤10 s après blocage. | Essai manuel : `08_Wokwi_Security/PLAN_ESSAIS_WOKWI.md` | À exécuter |
| ENF1 | Au moins 114/120 réceptions sur 10 min. | `python3 -m unittest discover -s 04_Availability -p 'test_*.py'` | Prouvé localement |
| Confidentialité | Clés nominatives interdites ; aucun groupe ML partagé entre train/test. | `python3 -m unittest discover -s 07_Data_Protection -p 'test_*.py'` | Prouvé localement |
| InfluxDB | Token restreint accepté, token sans droit refusé. | `python3 03_Application_Security/influx_security_test.py` | Prouvé sur l'instance locale (2/2 ; HTTP 200 et 404) |
| Intégration interface | Connexion et rôles Streamlit ; lecture InfluxDB des mesures publiées via le subscriber MQTT. | Tests unitaires `03_Application_Security/test_*.py`, puis essai bout en bout Wokwi/MQTT/InfluxDB/Streamlit | Partiel : code subscriber et lecteur Influx ajoutés ; publication Wokwi, accès broker, essai bout en bout, mauvais mot de passe et journal à tester |
| Sketch sécurité | Compilation sur la version de core Arduino-ESP32 retenue. | Aucune commande compilateur disponible dans cet environnement. | À exécuter |
| CI et secrets | Tests, compilation Python et scan de secrets sur push/PR. | Workflow `.github/workflows/security.yml` | À exécuter dans GitHub Actions |
