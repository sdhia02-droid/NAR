# Script de la démo (1 min 30) et plan de secours

**15 minutes avant de passer :**

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start.ps1
```

Attendre `SMOKE TEST PASS` (environ 70 s, plus si Docker Desktop démarre). Le tableau de bord s'ouvre sur
http://127.0.0.1:5173, au **mardi 25 juillet 2023** (le jour de l'été où le plus de feux sont tombés dans des cellules
prévues à risque élevé). Ouvrir aussi `presentation/demo_backup.mp4` dans un lecteur, en pause, dans une autre fenêtre.
Projeter depuis ce portable : la présentation utilise les polices Bahnschrift et Segoe UI de Windows. La présentation s'arrête
sur « Merci » (diapositive 11) ; garder `presentation/NAR_annexes.pptx` ouvert en arrière-plan pour les questions
(données et HDFS, test de fuite, comparaison des modèles, règle D45, négociation Contract-Net, test de démarrage).

**Enchaînement :** diapositive 5 (« Démo ») → Alt+Tab vers le navigateur → démo → Alt+Tab → diapositive 6 (le modèle).

| # | Temps | À l'écran | À dire |
|---|---|---|---|
| 1 | 0:00 | Carte, 25 juillet 2023 | « Voici la carte que la protection civile recevrait la veille au soir. Chaque carré fait 25 km ; les 10 rouges sont les 10 % les plus à risque pour demain. » |
| 2 | 0:12 | Points rouges dans les cellules 1 à 10 | « Les points rouges sont les feux réellement vus par satellite ce jour-là : 13 feux, dont 5 dans une cellule que nous avions désignée. C'est le grand feu de Jendouba. » |
| 3 | 0:30 | Panneau : Jendouba, Béja, Bizerte | « Pour chaque cellule, le pourquoi : elle a brûlé cette semaine, 39 jours sans pluie. Pas de boîte noire. » |
| 4 | 0:42 | Points bleus reliés à leur base | « En bleu, les 13 patrouilles. Personne ne les a placées à la main : les agents des quatre régions se les répartissent, et se les prêtent quand une région manque d'unités. Le vérificateur confirme : 8 cellules à risque élevé sur 8 couvertes. » |
| 5 | 1:05 | Cliquer tout à gauche de la frise des jours (2 juin), puis cliquer ▶ | « Rejouons l'été : un jour toutes les 0,9 s. Le risque suit la sécheresse : faible en juin, il monte en juillet-août, et les patrouilles suivent. » |
| – | 1:30 | | Cliquer ▶ pour mettre en pause, Alt+Tab, diapositive 6 (le modèle). Les chiffres des patrouilles sont sur la diapositive 8. |

Touches du tableau de bord : **← →** reculent ou avancent d'un jour ; **espace** lance ou arrête la rediffusion,
sauf juste après un clic sur la frise (le curseur garde la main) : cliquer alors sur ▶.

**Si quelque chose casse :**

| Symptôme | Réaction (sans s'arrêter de parler) |
|---|---|
| La carte reste grise (pas de fond de carte : pas d'Internet) | Les cellules, feux et patrouilles s'affichent quand même (ils viennent de l'API locale). Continuer. |
| « Erreur » dans le panneau, ou page blanche | Basculer sur `demo_backup.mp4` : même déroulé, même jour. |
| Le portable ne démarre pas Docker | Rester sur la diapositive 5 et la commenter repère par repère (1 à 5), ou lancer `demo_backup.mp4`. |
| Plus aucun écran | Raconter les étapes 1 à 4 de mémoire, puis diapositive 6. |

Le fond de carte (CARTO Positron) est le seul élément qui vient d'Internet ; tout le reste tourne sur le portable.

**Si Docker Desktop reste « arrêté » au démarrage** (arrivé le 10 décembre après un redémarrage : le moteur
plante sur un ancien fichier `userAnalyticsOtlpHttp.sock`) : quitter Docker Desktop, puis

```powershell
Rename-Item "$env:LOCALAPPDATA\Docker\run" "run.old"
```

relancer Docker Desktop, attendre qu'il soit prêt, puis relancer `scripts\start.ps1`. Aucune donnée n'est perdue :
les volumes Docker et HDFS ne sont pas touchés.
