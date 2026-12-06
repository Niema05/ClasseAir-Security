# Écarts observés dans la version source — à discuter avec l'équipe TD

Références de ligne du sketch TD non modifié :
[`06_Wokwi_DHT/sketch.ino`](../06_Wokwi_DHT/sketch.ino).

| Écart / limite | Lignes du sketch TD | Conséquence / proposition |
|---|---:|---|
| La LED rouge partage l'indication de CO2 supérieur à 1 200 ppm et de défaut capteur. | 271 | On ne distingue pas visuellement les deux causes. Garder la couleur mais afficher un état non ambigu, ou prévoir des signaux différents. |
| Aucune détection de capteur figé. | 281–310 | Une valeur constante est possible dans Wokwi ; toute détection doit être optionnelle et désactivée par défaut. |
| Aucun watchdog logiciel. | 1–440 | Le blocage ne provoque pas de reprise pilotée. La copie propose un TWDT à 8 s ; le délai de reprise ≤10 s reste à mesurer. |
| La LED bleue reflète `acOn`, tandis que le modèle thermique s'arrête sur défaut DHT. | 144–157, 419–420 | La LED peut indiquer CLIM ON alors que `compressorOn` est forcé à false et que le modèle est suspendu. Clarifier l'indication sans retirer la priorité au bouton local. |
| « DHT: PAS DE REPONSE » est inatteignable : `TIMEOUT` est comparé mais jamais affecté à `dhtStatus`. | 231, 250, 281–307 | Affecter un état TIMEOUT quand le seuil de panne/péremption est atteint. La copie le fait après 3 échecs ou une donnée valide devenue trop ancienne. |
| Le rouge peut apparaître pendant l'initialisation, avant la première lecture du DHT. | 271, 365–366, 435–436 | `sensorsOK` commence à faux et la sortie rouge est calculée avant d'avoir différencié l'initialisation d'une panne. La copie retarde l'indication défaut jusqu'à la première tentative de lecture. |
| Péremption DHT codée à 10 s, contre 15 s dans la fiche système. | 25, 278 | 10 s est plus strict et donc conforme au maximum de 15 s ; cela ne vérifie toutefois pas la fraîcheur de toute la chaîne de données. |
| Le contrôle CLIM est local et `acOn` n'est pas piloté par une commande distante. | 50, 418–421 | Le sketch source ne contient ni Wi-Fi ni MQTT ; ne pas présenter la télécommande comme implémentée. |

## Copie de proposition

`sketch_securite.ino` est une copie de travail ; `security_patch.diff` présente
les changements proposés uniquement par rapport à la source. Le watchdog
utilise la version historique de l'API sur ESP-IDF 4.x (Arduino-ESP32 2.x :
`esp_task_wdt_init(8, true)`) et l'API à configuration sur ESP-IDF 5.x
(Arduino-ESP32 3.x : `esp_task_wdt_init(&config)`, puis
`esp_task_wdt_reconfigure(&config)` si le TWDT est déjà initialisé). La branche
est choisie par `ESP_IDF_VERSION_MAJOR`.

Sources officielles consultées :

- [ESP-IDF 4.4.7 — Task Watchdog API](https://docs.espressif.com/projects/esp-idf/en/v4.4.7/esp32/api-reference/system/wdts.html)
- [ESP-IDF 5.1 — Task Watchdog API et structure de configuration](https://docs.espressif.com/projects/esp-idf/en/v5.1/esp32/api-reference/system/wdts.html)

Le dossier ne précise pas quelle version du core Arduino-ESP32 le montage
Wokwi utilise. `arduino-cli`, PlatformIO et Wokwi CLI ne sont pas disponibles
dans l'environnement : la copie est **NON COMPILÉE** et les scénarios sont
manuels. Vérifier la version exacte du core dans les paramètres Wokwi avant
d'intégration ; le watchdog proposé n'est pas une validation de SUR2.
