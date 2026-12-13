# 10 questions probables du jury, et nos réponses

Chiffres : découpage final (entraînement 2020–2022, test juin 2023 → décembre 2024), sauf mention contraire.

**1. Pourquoi une grille de 0,25° (25 km) et pas plus fine ?**
C'est la résolution réelle de nos données : la météo ERA5-Land est à environ 9 km, et un détail plus fin que la
météo serait inventé. 98 cellules suffisent aussi à faire tourner tout le pipeline sur un portable en deux jours.
La version Maghreb est prévue à 0,1° (diapositive 10).

**2. Comment savez-vous que le modèle ne triche pas en regardant demain ?**
Test de fuite (S04) : on recalcule toutes les variables après avoir effacé tout ce qui suit le 20 juillet 2023,
et aucune variable antérieure ne change. Pour prouver que le test sait détecter une fuite, on en introduit une
exprès (la température de demain) : il la détecte sur 98 lignes et échoue, comme prévu.

**3. Seulement 2 % des cellules-jours brûlent : comment gérez-vous ce déséquilibre ?**
On ne juge pas sur l'exactitude (98 % en disant « jamais de feu »), mais sur des mesures faites pour les
événements rares : la PR-AUC (0,139 contre 0,083 pour la climatologie, taux de base 1,6 %) et surtout le rappel
dans les 10 % de cellules désignées chaque jour (42 % contre 35 %), qui correspond à la décision réelle.

**4. Votre modèle bat-il vraiment la simple carte historique des feux ?**
Oui sur la prévision : 42 % contre 35 % des feux du lendemain, et 34 % contre 28 % pour les nouveaux départs, sur
933 feux jamais vus. Sur les patrouilles, le gain face à des agents guidés par cette carte (+6 points) n'est
**pas prouvé** sur un seul été : l'intervalle va de −3 à +15. Nous l'avons dit avant de voir 2023 et nous le
maintenons.

**5. Pourquoi encore MapReduce en 2026 ?**
Pour ce qu'il fait bien : des agrégations simples en un passage sur de gros volumes (4,3 millions d'heures vers
179 000 jours). Nous avons mesuré l'effet du combiner et vérifié chaque job contre pandas (écart maximal 0,0005).
Spark prend la suite là où il faut des fenêtres glissantes et des jointures.

**6. Les détections satellite contiennent-elles de faux feux ?**
Oui : torchères et sites industriels. Un job MapReduce (J3) repère les points qui « brûlent » au moins 10 jours par
an : 12 sites retirés, soit 902 détections et 573 faux jours de feu, dont une banlieue de Tunis qui « brûlait »
23 jours sur 31 en août.

**7. Pourquoi des agents plutôt qu'un optimiseur central ?**
Chaque région garde ses unités et ne négocie (protocole Contract-Net : appel d'offres, offres, attribution)
que quand elle a plus de cellules à risque que d'unités. Tout est tracé : chaque prêt d'unité s'explique message
par message. Un optimiseur central (couverture maximale) est dans la suite du projet.

**8. Comment sont calculés les intervalles de confiance du backtest ?**
Bootstrap sur les jours, pas sur les feux : les feux d'un même jour sont liés (un grand feu touche plusieurs
cellules), donc on rééchantillonne des journées entières. Les écarts entre stratégies sont appariés (mêmes feux).

**9. Pourquoi MongoDB et Redis en plus de HDFS ?**
HDFS garde tout l'historique pour le traitement par lots, mais répond en secondes. MongoDB ne garde que ce que
l'application demande, indexé par date et par position (2dsphere) : la carte du jour revient en environ 13 ms.
Redis Streams transporte les messages des agents avec des groupes de consommateurs, et chaque message est aussi
copié pour l'affichage en direct.

**10. Que faudrait-il pour un usage réel ?**
De vraies bases et unités (les nôtres sont simulées), des variables de terrain (végétation, pente, routes,
population), la mesure de feux évités et non seulement de couverture, et une validation sur plusieurs étés.
L'architecture, elle, passe à l'échelle : HDFS et Spark sont faits pour les 40 Go de la version Maghreb.
