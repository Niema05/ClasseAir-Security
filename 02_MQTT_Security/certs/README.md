# Certificats

`scripts/gen_certs.sh` crée localement une CA de test, son certificat serveur
avec SAN `localhost`/`mosquitto` et une CA de test erronée pour les essais de
refus. Tous les certificats et clés générés dans ce dossier sont ignorés par
Git. Ne jamais déposer ni committer de certificat ou clé réelle. Le broker
Docker utilise les chemins `/mosquitto/config/certs/` de ses fichiers de
configuration.
