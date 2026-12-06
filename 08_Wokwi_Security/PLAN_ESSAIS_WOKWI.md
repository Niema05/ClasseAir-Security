# Plan d'essais Wokwi — à exécuter

Essais manuels en comparant deux simulations distinctes : le sketch TD source
et la copie de proposition. Ne jamais écraser la source. Les champs
d'observation restent vides tant que l'équipe n'a pas exécuté et documenté
l'essai. Les niveaux 5/6/7 suivent la fiche en V
(unitaire/intégration/validation).

| Exigence | Niveau V | Manipulation précise | Résultat attendu | Obtenu | OK/KO | Capture | Date |
|---|---:|---|---|---|---|---|---|
| V-SEC1 | 5 | Sur le curseur CO2 simulé, dépasser 5 000 ppm ; choisir S1 avec SALLE, régler PRÉSENCE à 70 et laisser la fenêtre fermée. Attendre environ 16 min de simulation. | Message « CO2 HORS PLAGE », voyant rouge et aucune estimation. Arrêter l'essai après observation. Durée à confirmer sur le simulateur. |  |  |  |  |
| V-SEC2 | 5 | Maintenir CLIM puis effectuer plusieurs appuis rapprochés, en laissant moins de 50 ms entre les rebonds d'un même appui. | Une seule bascule par appui stable ; aucun double déclenchement dû au rebond. |  |  |  |  |
| V-SUR1 | 5 | Débrancher le fil SDA du DHT22. Observer l'écran et le voyant après le premier échec puis jusqu'au seuil de défaut (environ 5 à 7,5 s selon l'alignement d'échantillonnage). Arrêter l'essai après observation. | Message de défaut visible et voyant rouge allumé ; l'estimation n'est pas présentée comme valide. |  |  |  |  |
| V-SUR2 | 5 | Pendant le défaut DHT, appuyer sur CLIM. | Le voyant bleu bascule conformément à la commande manuelle. Cette observation ne prouve pas une reprise watchdog. |  |  |  |  |
| V-SUR2 | 5 | Pendant un essai d'aération, appuyer une seconde fois sur DÉPART. | L'essai redémarre dans le comportement actuel ; consigner cet écart. Ce n'est pas un rebond d'un même appui. |  |  |  |  |
| V-SUR1 | 5 | Dans la simulation du sketch source TD, observer le voyant rouge au démarrage avant la première lecture DHT réussie ; répéter avec la copie de proposition. | Sur la source, relever la fausse alerte d'environ 2,5 s signalée dans la fiche. Sur la copie, le rouge ne doit pas s'allumer à cause de la seule initialisation (il peut rester allumé si CO2 > 1 200 ppm). |  |  |  |  |
| V-SEC1 | 6 | Répéter l'injection d'une valeur CO2 impossible sur le scénario de salle ; suivre LCD, voyant et disponibilité d'estimation. | Aucun résultat d'estimation avec une valeur hors plage. |  |  |  |  |
| V-SEC2 | 6 | Répéter les appuis avec le montage complet et contrôler le nombre de bascules. | Une action par appui stable avec l'anti-rebond de 50 ms. |  |  |  |  |
| V-SUR1 | 6 | Répéter la déconnexion/reconnexion SDA et observer la période de panne puis le retour du capteur. | Défaut visible pendant la panne ; retour normal après une mesure valide. |  |  |  |  |
| V-SUR2 | 7 | Dans la copie proposée, provoquer un blocage logiciel contrôlé, mesurer le redémarrage, puis tester le bouton local. | Reprise et contrôle local disponibles en ≤10 s ; à mesurer, pas déduit du watchdog configuré à 8 s. |  |  |  |  |
