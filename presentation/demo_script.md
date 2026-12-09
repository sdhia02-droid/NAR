# Script de la démo (1 min 45) et plan de secours

**Avant de monter sur scène (5 min avant) :**

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start.ps1
```

Attendre `SMOKE TEST PASS`. Le tableau de bord s'ouvre sur http://127.0.0.1:5173, au **mardi 25 juillet 2023**
(le jour de l'été où le plus de feux sont tombés dans des cellules prévues à risque élevé). Ouvrir aussi
`presentation/demo_backup.mp4` dans un lecteur, en pause, dans une autre fenêtre.

| # | Temps | À l'écran | À dire |
|---|---|---|---|
| 1 | 0:00 | Carte, 25 juillet 2023 | « Voici la carte que la protection civile recevrait la veille au soir. Chaque carré fait 25 km ; les 10 rouges sont les 10 % les plus à risque pour demain. » |
| 2 | 0:15 | Points rouges dans les cellules 1 à 10 | « Les points rouges sont les feux réellement vus par satellite ce jour-là : 13 feux, dont 5 dans une cellule que nous avions désignée. C'est le grand feu de Jendouba. » |
| 3 | 0:35 | Panneau : Jendouba, Béja, Bizerte | « Pour chaque cellule, le pourquoi : elle a brûlé cette semaine, 39 jours sans pluie. Pas de boîte noire. » |
| 4 | 0:50 | Points bleus reliés à leur base | « En bleu, les 13 patrouilles. Personne ne les a placées à la main : les agents des quatre régions se les répartissent, et se les prêtent quand une région manque d'unités. Le vérificateur confirme : 8 cellules à risque élevé sur 8 couvertes. » |
| 5 | 1:15 | Curseur des jours ramené au 2 juin (touche Début), puis bouton lecture | « Rejouons l'été. » Cliquer ▶ : un jour toutes les 0,9 s. « Le risque suit la sécheresse : faible en juin, il monte en juillet-août, les patrouilles suivent. » |
| – | 1:45 | | Mettre en pause et passer à la diapositive 6 (le modèle). Les chiffres du backtest sont sur la diapositive 7. |

**Si quelque chose casse :**

| Symptôme | Réaction (sans s'arrêter de parler) |
|---|---|
| La carte reste grise (pas de fond de carte : pas d'Internet) | Les cellules, feux et patrouilles s'affichent quand même (ils viennent de l'API locale). Continuer. |
| « Erreur » dans le panneau, ou page blanche | Basculer sur `demo_backup.mp4` : même déroulé, même jour. |
| Le portable ne démarre pas Docker | Passer directement à `demo_backup.mp4`, puis à la diapositive 6. |
| Plus aucun écran | Diapositive 5 (capture du 25 juillet) et raconter les étapes 1 à 4. |

Le fond de carte (CARTO Positron) est le seul élément qui vient d'Internet ; tout le reste tourne sur le portable.
