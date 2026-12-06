# ClasseAir+ — correction de la lecture DHT22

## Installer dans Wokwi

1. Arrêter la simulation.
2. Remplacer entièrement `sketch.ino` par le fichier fourni.
3. Remplacer `libraries.txt` par le fichier fourni. Le programme utilise maintenant `DHT.h` : ne pas conserver un ancien sketch qui inclut `DHTesp.h`.
4. Conserver votre `diagram.json` : DHT22 VCC vers 3V3, GND vers GND, SDA (données) vers GPIO 4. Le diagramme fourni reprend ces liaisons.
5. Relancer. Attendre au moins 5 secondes **sur le compteur de simulation**, et non sur l'horloge réelle. Une simulation lente prend davantage de temps.

Dans le montage initial, le DHT22 est réglé sur 30 °C et 55 % : ces valeurs doivent apparaître comme référence extérieure. Le CO2 et la température intérieure restent calculés par le modèle de simulation.

## Changements

- Pilote `DHT sensor library` (Adafruit), déclaré dans `libraries.txt` avec sa dépendance.
- Initialisation explicite sur GPIO 4, entrée avec résistance de rappel interne.
- Première tentative après 2,5 secondes, puis une tentative toutes les 2,5 secondes.
- Une lecture incorrecte n'écrase jamais une mesure correcte par `NaN`.
- Une erreur isolée est signalée. La dernière mesure reste utilisable uniquement si elle date de 10 secondes au plus et si moins de 3 tentatives consécutives ont échoué.
- Après 3 échecs consécutifs, ou une mesure trop ancienne : défaut affiché, modèle thermique suspendu, session d'estimation arrêtée. Après retour du capteur, appuyer à nouveau sur DEPART.
- Le CO2 synthétique continue d'évoluer ; aucune valeur fixe n'est présentée comme une mesure DHT réussie.
- Les commandes, les 3 pages LCD, les voyants, les salles et les potentiomètres du projet sont conservés.

## Lire les messages

- `DHT: INITIALISATION` : attendre le premier essai.
- `DHT: NOUVEL ESSAI` : dernière mesure encore récente, nouvelle lecture en attente.
- `DHT: LECTURE ERREUR` : la température et l'humidité ne sont pas disponibles. Vérifier les trois fils, les bibliothèques et que le bon sketch est lancé.
- `T interieure SIMULEE` : température calculée, différente de la référence extérieure réglée sur le DHT22.

## Vérification

Le test minimal ESP32 + DHT22 avec le pilote Adafruit a été compilé et exécuté dans Wokwi : `ADA T=30.0 H=55.0 valide=OUI`.

Le programme complet et le montage fourni ont ensuite été compilés et exécutés dans Wokwi. Première mesure observée : CO2 simulé 1499 ppm, fenêtre fermée, clim OFF, température intérieure simulée 27,0 °C, DHT extérieur 30,0 °C, humidité 55 %. Les scénarios complets de deux minutes et les trois pages n'ont pas tous été rejoués pour cette correction.

Les vérifications logicielles couvrent le délai initial, une lecture valide, une erreur isolée, une panne persistante, la suspension thermique, la reprise et les lignes LCD limitées à 20 caractères. Elles utilisent un pilote de test et ne remplacent pas la validation du montage complet dans Wokwi.

Ce projet reste une démonstration locale : les modèles de salle et de CO2 sont pédagogiques ; aucune capacité réelle de salle n'est certifiée.
