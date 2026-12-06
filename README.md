# ClasseAir+ — dossier Sécurité

## Contexte et limites

Projet pédagogique entièrement simulé dans Wokwi. Le CO2 est synthétique et
le DHT22 simule la température et l'humidité extérieures. La chaîne cible est
ESP32 → MQTT/TLS → service Python → InfluxDB → Streamlit. Le sketch TD actuel
ne contient ni Wi-Fi, ni MQTT, ni rôles, ni watchdog ; il n'est pas modifié ici.
Les propositions embarquées sont isolées dans `08_Wokwi_Security/`.

## Structure

- `01_Analysis/ANALYSE_RISQUES.md` : points d'accès, STRIDE, exigences et revue croisée.
- `02_MQTT_Security/` : ACL cible/test, configurations, outils et tests broker.
- `03_Application_Security/` : authentification PBKDF2, rôles, audit et interface Streamlit.
- `04_Availability/` : fraîcheur, validation capteur, protection commandes et taux de réception.
- `05_Reports/` : sorties locales, revue croisée et synthèse professeur.
- `06_Wokwi_DHT/` : sketch et montage TD originaux, conservés.
- `07_Data_Protection/` : garde de confidentialité et séparation ML par groupe.
- `08_Wokwi_Security/` : copie de proposition, écarts et plan d'essais Wokwi.

## Prérequis et commandes locales

Python 3.10+ (tests basés sur la bibliothèque standard). `paho-mqtt`,
`influxdb-client` et `streamlit` sont nécessaires aux outils correspondants :

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
./scripts/check.sh
```

Le script exécute les tests unitaires locaux, compile les sources Python et
recherche des motifs simples de secrets. Les tests de broker nécessitent en
plus Docker actif, OpenSSL, `mosquitto_passwd` et des variables d'environnement
locales ; voir [02_MQTT_Security/README.md](02_MQTT_Security/README.md).
L'application se lance avec
`python3 -m streamlit run 03_Application_Security/streamlit_app.py`, après
création locale d'un annuaire `users.json` ignoré par Git.

## Ce qui est prouvé et ce qui ne l'est pas

Les tests Python locaux vérifient les politiques et modules isolés ; la
commande de preuve et sa sortie réelle sont consignées dans
[05_Reports/RESULTATS_LOCAUX.md](05_Reports/RESULTATS_LOCAUX.md). Ils ne prouvent
pas l'intégration MQTT, InfluxDB ou Streamlit, ni le comportement du montage
Wokwi. Ces essais restent `À EXÉCUTER` dans leurs procédures. Les verdicts et
colonnes `Obtenu` doivent être remplis par l'équipe après les essais.

Les comptes, certificats et mots de passe réels ne sont pas fournis. Les
fichiers `certs/`, `passwords`, `users.json` et `audit.jsonl` sont ignorés par
Git. Les actions de CI sont fixées à des commits vérifiés ; la compilation
Arduino est omise parce qu'aucun compilateur embarqué ni version de core n'est
disponible dans cet environnement.
