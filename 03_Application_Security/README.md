# Sécurité applicative

## Utilisateurs, rôles et interface

Les rôles prévus sont `teacher`, `quality` et `admin`. **Noms à confirmer avec
le groupe.** L'enseignant peut consulter le tableau de bord et les mesures et
envoyer une commande manuelle ; il ne peut consulter le journal, configurer le
système ni gérer les utilisateurs. `run_action` vérifie le droit au moment de
l'exécution, journalise chaque refus et ne journalise pas les exceptions ni
leurs messages.

Créer localement un annuaire à partir de `users.example.json`, remplacer les
marqueurs et ne jamais ajouter le résultat à Git :

```sh
cp 03_Application_Security/users.example.json 03_Application_Security/users.json
python3 -c 'from getpass import getpass; from auth import hash_password; print(hash_password(getpass()))'
```

La seconde commande doit être lancée depuis `03_Application_Security/` ; elle
affiche un hash PBKDF2-SHA256 (600 000 itérations), pas le mot de passe.
L'annuaire `users.json` et le journal `audit.jsonl` sont ignorés par Git.
Le collecteur MQTT/InfluxDB et la lecture InfluxDB par l'interface sont
implémentés ; le sketch Wokwi ne publie toutefois pas encore les mesures.
Les commandes LED passent par `run_action` et requièrent un broker TLS ainsi
que `MQTT_HOST`, `MQTT_CA_CERT`, `MQTT_STREAMLIT_PASSWORD` et, si nécessaire,
`MQTT_ROOM`.

## Collecteur de mesures MQTT vers InfluxDB

`mqtt_subscriber.py` s'abonne à `classeair/+/mesures` avec le compte
`python_service`, vérifie le topic et le schéma JSON v1, applique
`SensorValidator`, puis écrit les mesures valides dans le bucket InfluxDB.
`streamlit_app.py` lit le dernier point de ce même bucket via
`influx_measurements.py`, avec un jeton de lecture.
Le topic de test `classeair/salletest/+/mesures` peut être sélectionné avec
`MQTT_MEASUREMENTS_TOPIC`.

Le payload attendu contient `schema_version`, `room`, `sequence`, `co2`,
`temperature` (intérieure simulée) et `humidity` (DHT22 simulé). `estimate`
est facultatif. L'heure de réception est ajoutée par le collecteur pour que
Streamlit puisse appliquer le contrôle de fraîcheur.

Configurer les variables dans le terminal, sans les enregistrer dans le dépôt :
`MQTT_HOST`, `MQTT_CA_CERT`, `MQTT_PYTHON_PASSWORD`, `INFLUX_ORG`,
`INFLUX_BUCKET` et `INFLUX_WRITE_TOKEN` pour le subscriber. Pour Streamlit,
définir `INFLUX_READ_TOKEN` ou réutiliser `INFLUX_SERVICE_TOKEN`, limité en
lecture au bucket. Les droits d'écriture et de lecture doivent rester séparés.

```sh
python3 03_Application_Security/mqtt_subscriber.py
```

Le sketch Wokwi ne publie pas encore ce payload. Il faudra le modifier et
configurer un broker joignable depuis Wokwi avant qu'une mesure réelle puisse
arriver. Le subscriber et la lecture Streamlit sont développés, mais la chaîne
complète ne sera validée qu'après la publication réelle depuis Wokwi.

Lancer après installation de Streamlit :

```sh
python3 -m streamlit run 03_Application_Security/streamlit_app.py
```

## Vérification InfluxDB (intégration à exécuter)

Ne pas utiliser un token d'organisation ou un token administrateur. Dans
InfluxDB, créer un **custom API token** limité au bucket de test ClasseAir+ :

1. Créer un token autorisé uniquement à lire le bucket pour vérifier une
   requête de lecture, ou uniquement à écrire pour le producteur ; ne pas
   cumuler ces droits si le service n'en a besoin que d'un.
2. Créer un second token sans droit sur ce bucket (ou révoqué) pour le test de
   refus.
3. Injecter les deux valeurs dans `INFLUX_SERVICE_TOKEN` et
   `INFLUX_DENIED_TOKEN` dans le terminal, puis définir `INFLUX_ORG` et
   `INFLUX_BUCKET`. Ne pas coller ces valeurs dans le dépôt, les rapports ou
   une capture.
4. Exécuter `python3 03_Application_Security/influx_security_test.py`. Une
   requête de lecture n'est un test valide qu'avec un token ayant droit de
   lecture ; pour un token d'écriture seule, tester une écriture séparément.
   Le refus est reconnu avec HTTP 401, 403 ou 404 (bucket masqué au jeton).

Cette procédure est `À EXÉCUTER` contre une instance locale/configurée ; aucun
résultat InfluxDB n'est revendiqué ici.

Tests locaux sans importer Streamlit :

```sh
python3 -m unittest discover -s 03_Application_Security -p 'test_*.py'
```
