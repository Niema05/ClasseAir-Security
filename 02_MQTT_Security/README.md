# MQTT/TLS

## ACL et séparation des environnements

`acl.conf` décrit les topics cible `classeair/<salle>/...`. Chaque ESP32 ne
publie que les mesures et l'état de sa salle et ne lit que sa commande.
`streamlit_service` publie des commandes et lit les données ; `python_service`
ne lit que les données et l'état. Aucun utilisateur n'a de règle ACL globale
de lecture sur `#`. Mosquitto peut acquitter un abonnement wildcard, puis
filtrer les messages selon les ACL de chaque topic ; le test vérifie donc
l'absence de fuite entre salles, pas le refus de l'abonnement lui-même.

Pour le nouveau flux de mesures, un ESP32 publiera un payload JSON sur
`classeair/<salle>/mesures`. Le compte `python_service` peut lire
`classeair/+/mesures`, mais ne peut pas publier. Les anciens topics séparés
`co2`, `temperature` et `etat` restent autorisés pour compatibilité. Le sketch
Wokwi ne publie pas encore sur le nouveau topic.

Les essais publient uniquement dans `classeair/salletest/...`. Le fichier
`acl.test.conf` est réservé au broker isolé de test : il applique les mêmes
séparations de salle sous cet espace de test. Il ne faut pas utiliser cette ACL
pour un broker de production.

`acl_check.py` vérifie localement un sous-ensemble des règles (directives
`user`, `topic read` et `topic write`). Le broker Mosquitto réel reste la
référence ; l'évaluateur ne remplace ni son analyse de syntaxe ni les essais
d'intégration.

## Mise en route locale (macOS/Linux)

Prérequis : Docker en cours d'exécution, OpenSSL et Python avec
`paho-mqtt>=2`. Si `mosquitto_passwd` est installé, le script l'utilise ;
sinon il le lance depuis l'image Docker `eclipse-mosquitto:2`.

Définir les secrets dans l'environnement du terminal, sans les écrire dans un
fichier du dépôt :

```sh
export MQTT_ESP32_PASSWORD='...'
export MQTT_ESP32_SALLE2_PASSWORD='...'
export MQTT_PYTHON_PASSWORD='...'
export MQTT_STREAMLIT_PASSWORD='...'
export MQTT_ESP32_USERNAME=esp32_salle1
export MQTT_ESP32_SALLE2_USERNAME=esp32_salle2
export MQTT_PYTHON_USERNAME=python_service
export MQTT_STREAMLIT_USERNAME=streamlit_service
```

Le script suivant génère une CA et un certificat serveur avec SAN dans
`certs/`, crée un fichier de mots de passe hachés ignoré par Git, démarre le
broker de test puis exécute les essais TLS/ACL. Les secrets ne sont jamais
affichés ; `mosquitto_passwd -b` peut momentanément exposer les paramètres à
un utilisateur local du système. Le conteneur de test s'exécute avec l'UID/GID
de l'utilisateur courant afin de lire les certificats privés locaux sans
élargir leurs permissions.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
./02_MQTT_Security/scripts/run_mqtt_tests.sh
```

Le broker réel cible utilise `mosquitto.conf` et `acl.conf`. Pour le lancer
manuellement avec Docker (mêmes variables de mot de passe déjà définies) :

```sh
./02_MQTT_Security/scripts/gen_certs.sh
./02_MQTT_Security/scripts/gen_passwd.sh
./02_MQTT_Security/scripts/run_test_broker.sh
```

Le fichier `mosquitto.conf` exige TLS 1.2 au minimum et fixe `message_size_limit` à
64 KiB. TLS 1.2 est conservé comme cible de compatibilité du test ; les
protocoles antérieurs ne sont pas acceptés. La persistance est stockée sous
`/mosquitto/data/`.

Les tests MQTT échouent explicitement si une variable, une dépendance, un
certificat, le broker ou un contrôle ACL manque. Ils ne constituent pas une
preuve d'intégration tant que l'environnement local n'a pas exécuté le script.
