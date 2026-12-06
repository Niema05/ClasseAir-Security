# Rapports

- `RESULTATS_LOCAUX.md` : sorties brutes des commandes réellement exécutées.
- `REVUE_CROISEE.md` : cases d'observation à compléter par les équipes.
- `SYNTHESE_POUR_LE_PROF.md` : périmètre, preuves et limites.

Les essais du broker MQTT TLS/ACL et des jetons InfluxDB locaux sont réussis ;
voir `RESULTATS_LOCAUX.md`. Les captures locales ne sont pas incluses dans le
dépôt public car elles exposaient des chemins et informations de l'environnement
de développement. Les essais unitaires du subscriber MQTT et de la lecture
InfluxDB sont ajoutés. L'essai
bout en bout Wokwi → broker → InfluxDB → Streamlit et les validations Wokwi
restent à exécuter. Ajouter les résultats et captures anonymisées après
exécution réelle ; ne pas présenter des résultats simulés comme des essais
intégrés.
