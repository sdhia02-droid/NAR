# Texte oral, diapositive par diapositive (6 min 25, 35 s de marge)

Le texte à dire est en citation. Les gestes sont en *italique*. **En gras** : le mot ou le chiffre à appuyer.
Ne pas lire mot à mot : retenir l'idée et les chiffres, et parler en regardant le jury.

| Diapo | Sujet | Temps | Cumul |
|---|---|---|---|
| 1 | Titre | 20 s | 0:20 |
| 2 | Le problème | 30 s | 0:50 |
| 3 | Ce qui rend NAR différent | 30 s | 1:20 |
| 4 | Architecture | 40 s | 2:00 |
| 5 | Démo en direct | 1 min 30 | 3:30 |
| 6 | Résultat 1 : la prévision | 40 s | 4:10 |
| 7 | Les agents | 30 s | 4:40 |
| 8 | Résultat 2 : les patrouilles | 50 s | 5:30 |
| 9 | Limites | 25 s | 5:55 |
| 10 | Suite | 20 s | 6:15 |
| 11 | Merci | 10 s | 6:25 |

Repère de temps : à **2:00** on doit passer à la démo ; à **5:30** on doit être sur les limites.

---

## 1. Titre (20 s)

> Bonjour. Chaque été, la protection civile se pose la même question : **où le feu risque-t-il de prendre demain**, et où placer nos patrouilles ?
> NAR y répond de bout en bout : des données satellite brutes jusqu'au tableau de bord que vous voyez derrière moi, sur **cinq ans de données réelles**, de 2020 à 2024.

*Montrer de la main la capture du tableau de bord.*

**Message :** un problème concret, une réponse complète.

---

## 2. Le problème (30 s)

> Nous étudions le nord de la Tunisie, découpé en carrés de **25 kilomètres**. Plus un carré est rouge, plus il a brûlé :
> **25 727 détections de feu** par satellite en cinq ans.
> Deux tiers des jours de feu tombent l'été, **de juin à septembre**.
> Les quatre gouvernorats entourés, **Bizerte, Béja, Jendouba et Le Kef**, concentrent plus de la moitié des feux de la zone,
> avec seulement **13 patrouilles**.
> On ne peut pas être partout : **il faut choisir, chaque soir, où les envoyer demain.**

*Montrer les 4 gouvernorats entourés sur la carte.*

**Message :** peu de moyens, beaucoup de terrain, donc il faut une priorité.

---

## 3. Ce qui rend NAR différent (30 s)

> Quatre choses nous distinguent.
> **Un** : les données sont réelles, la météo heure par heure et chaque détection satellite, reconstruites depuis des sources ouvertes.
> **Deux** : un modèle de risque peut tricher sans le vouloir en regardant le lendemain. Nous avons un test qui efface le futur et vérifie que rien ne change ; il attrape même une fuite que nous avons introduite exprès.
> **Trois** : nous avons fixé notre règle de succès **avant** de voir les résultats de l'été 2023, et nous la rapportons même quand elle échoue.
> **Quatre** : on ne s'arrête pas à une carte. Des agents décident où placer les patrouilles.

**Message :** sérieux et honnêteté. Ce sont ces deux mots que le jury doit retenir.

---

## 4. Architecture (40 s)

> Chaque technologie a **un seul rôle**.
> En haut, le traitement par lots. **HDFS** garde l'historique sur trois nœuds. **MapReduce** nettoie les données et transforme
> **4,3 millions d'heures de météo en 179 000 jours** ; il retire aussi les torchères industrielles que le satellite prend pour des feux.
> **Spark** construit les variables, sans fuite du futur. **LightGBM** prédit le risque du lendemain pour chaque cellule.
> En bas, le service. **MongoDB** rend la carte du jour en **3 millisecondes**, **Redis** transporte les messages entre les agents,
> **FastAPI** expose le tout, et l'interface **React** l'affiche.
> Et **une seule commande** démarre l'ensemble.

*Suivre les blocs de gauche à droite avec la main, du haut vers le bas.*

**Message :** une chaîne Big Data complète, où chaque outil a sa raison d'être.

*Transition :* « Voyons-le tourner. » → **Alt+Tab vers le navigateur.**

---

## 5. Démo en direct (1 min 30)

*Le tableau de bord est ouvert sur le 25 juillet 2023. Le détail des gestes est dans `demo_script.md`.*

> **[0:00]** Voici la carte que la protection civile recevrait **la veille au soir**. Chaque carré fait 25 km ;
> les 10 rouges sont les **10 % les plus à risque** pour demain.
>
> **[0:12]** Les points rouges sont les **feux réellement vus par satellite** ce jour-là : 13 feux, dont **5 dans une cellule que nous avions désignée**.
> C'est le grand feu de Jendouba.
>
> **[0:30]** *Montrer le panneau de droite.* Pour chaque cellule, le **pourquoi** : elle a brûlé cette semaine, **39 jours sans pluie**. Pas de boîte noire.
>
> **[0:42]** En bleu, les **13 patrouilles**. Personne ne les a placées à la main : les agents des quatre régions se les répartissent,
> et se les prêtent quand une région manque d'unités. Le vérificateur confirme : **8 cellules à risque élevé sur 8 couvertes**.
>
> **[1:05]** *Cliquer tout à gauche de la frise des jours (2 juin), puis cliquer ▶.*
> Rejouons l'été, un jour toutes les 0,9 seconde. Le risque **suit la sécheresse** : faible en juin, il monte en juillet-août,
> et les patrouilles suivent.
>
> **[1:30]** *Cliquer ▶ pour mettre en pause, Alt+Tab, diapositive 6.*

**Attention :** la touche Début ne marche pas dans le tableau de bord. Il faut cliquer sur la frise, puis sur ▶.

**Si la démo plante :** sans s'arrêter de parler, rester sur la diapositive 5 et commenter les repères 1 à 5 avec le même texte,
ou lancer `demo_backup.mp4`.

**Message :** ça marche vraiment, sur un vrai jour de feu.

---

## 6. Résultat 1 : la prévision (40 s)

> Comment savoir si la carte est bonne ? Imaginons que la protection civile ne surveille chaque jour que les **10 % de cellules** les plus risquées.
> Avec NAR, elle couvre **42 % des feux du lendemain**. Avec la carte historique des feux, 35 %. Avec un simple indice chaud-sec-venté, 8 %,
> à peu près le hasard.
> Même pour les **nouveaux départs**, des feux là où rien n'avait brûlé la semaine d'avant, on passe de 28 à **34 %**.
> Le modèle a appris sur 2020 à 2022 et il est jugé sur **18 mois jamais vus : 933 feux**.
> Et soyons honnêtes : une régression logistique fait presque aussi bien. **Ce sont les variables qui portent le résultat**, pas l'algorithme.

*Montrer les deux barres de gauche (NAR), puis celles du milieu (carte historique).*

**Message :** mieux que la référence, sur des données jamais vues.

**Si on demande « 42 %, ce n'est pas peu ? » :** seulement 1,6 % des cellules-jours brûlent ; trouver près de la moitié des feux
en regardant 10 % du territoire, c'est **4 fois mieux que le hasard**.

---

## 7. Les agents (30 s)

> Une carte ne suffit pas : il faut décider. Les patrouilles ne sont pas placées à la main.
> **Sept agents**, chacun dans son processus, communiquent par Redis : un agent de qualité des données, un prévisionniste,
> **quatre agents régionaux** et un vérificateur.
> Quand une région a plus de cellules rouges que d'unités, elle lance un **appel d'offres** aux autres régions : c'est le protocole **Contract-Net**.
> Ici, le 1er septembre 2023, **Béja prête une patrouille à Bizerte**. Ce jour-là, les 5 feux sont tombés dans des cellules à risque élevé.
> **83 négociations** sur l'été, et chaque message est stocké : on peut tout rejouer et tout expliquer.

*Suivre les 4 étapes de gauche à droite, puis montrer la capture du 1er septembre.*

**Message :** de la prévision à la décision, de façon traçable.

---

## 8. Résultat 2 : les patrouilles (50 s)

> Nous avons rejoué **l'été 2023 jour par jour**, avec les mêmes 13 patrouilles.
> Avec des **bases fixes**, 47 % des feux ont une patrouille à moins de 20 km. Avec NAR, **65 %** : **19 points de plus**,
> et l'intervalle de confiance va de +8 à +28, entièrement positif : **c'est prouvé**.
> Face à des agents guidés seulement par la carte historique, on gagne **6 points**, mais l'intervalle va de −3 à +15 :
> il contient zéro, donc **ce n'est pas prouvé** sur un seul été de 135 feux.
> Et le mode prévention, pensé pour les nouveaux départs, ne fait pas mieux.
> Nous avions **fixé la règle avant** de voir 2023. Elle n'est pas remplie, **et nous le disons**.

*Pointer les trois cartes de gauche à droite : prouvé, non prouvé, non prouvé.*

**Message :** le gain principal est solide, et nous ne cachons pas le reste. C'est la diapo la plus importante pour la crédibilité :
parler lentement.

---

## 9. Limites (25 s)

> Nos limites, dites franchement.
> Le satellite passe **deux fois par jour** : il rate les petits feux vite éteints.
> Les patrouilles sont **simulées** : nous mesurons la couverture, pas des feux évités.
> **Un seul été** pour juger les agents, donc des intervalles larges.
> Et le modèle ne voit que la météo et l'historique : **ni la végétation, ni le relief, ni les routes**.

**Message :** nous savons ce que notre travail ne prouve pas.

---

## 10. Suite (20 s)

> La suite : passer au **Maghreb entier**, avec une grille plus fine et 40 Go de données, un volume pour lequel HDFS et Spark sont déjà faits.
> Ajouter **le terrain** : végétation, pente, routes, population.
> Et suivre le feu **après son départ**, jusqu'au risque d'inondation sur les pentes brûlées.
> Enfin, remplacer les règles des agents par une **allocation optimale** des patrouilles.

**Message :** l'architecture est prête pour passer à l'échelle.

---

## 11. Merci (10 s)

> Merci. Trois chiffres à retenir : **42 %** des feux du lendemain repérés dans 10 % des cellules,
> **19 points** de couverture en plus face aux bases fixes, et **933 feux** jamais vus pour juger le modèle, avec une règle fixée d'avance.
> Nous sommes prêts pour vos questions.

*Ensuite, rester sur cette diapo. Si une question demande du détail, ouvrir `NAR_annexes.pptx`.
Les réponses préparées sont dans `jury_QA.md`.*

---

## Pour les questions sur la zone étudiée

> Nous couvrons le **nord de la Tunisie**, environ un tiers du pays et 98 cellules de 25 km, parce que c'est là que se trouvent
> les forêts et la grande majorité des feux de végétation. Les patrouilles concernent les 4 gouvernorats les plus touchés.
> L'architecture est déjà dimensionnée pour étendre au pays entier et au Maghreb.
