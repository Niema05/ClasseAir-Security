# Disponibilite

`data_freshness.py` fournit le mecanisme SUR1 de base pour reperer une mesure
absente ou perimee. L'application doit afficher une alerte et ne pas presenter
d'estimation comme actuelle lorsque `is_fresh()` retourne `False`.

Le sketch TD actuel expire une donnée DHT après 10 s, plus strict que le seuil
système de 15 s. Il ne contient aucune commande distante. Le watchdog SUR2
reste une proposition séparée dans `08_Wokwi_Security/` et doit y être testé.

`policy_constants.py` est la source commune des seuils. `sensor_validation.py`,
`command_guard.py` et `reception_rate.py` fournissent des contrôles Python
unitaires ; ils ne sont pas encore raccordés au sketch ni à un service déployé.
L'option de détection d'un capteur figé est désactivée par défaut, car une
valeur constante est normale dans Wokwi tant que le curseur simulé ne bouge pas.

Exécuter les tests :

```sh
python3 -m unittest discover -s 04_Availability -p 'test_*.py'
```

ENF1 est au moins 114 mesures sur 120. Deux coupures de 15 s enlèvent 6
mesures et sont donc exactement à la limite (conformes) ; 113/120 échoue.
