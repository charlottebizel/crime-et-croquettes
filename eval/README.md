# Boucle d'amélioration de l'interrogatoire (cours, semaine 5)

But : savoir si une idée améliore **vraiment** les réponses des suspects (les chats joués par l'IA), en essayant **une seule idée par tour**, en la **mesurant en duels** sur les mêmes cas, et en la **gardant ou l'annulant** d'après une règle écrite avant.

## Ce qu'il y a dans ce dossier

| Fichier | Rôle |
|---|---|
| `but.md` | Les critères d'une bonne réponse, avec leur lettre C (code), M (modèle juge), H (humain). |
| `cas.json` | Les 10 cas des tours : 8 ordinaires, 2 inhabituels (injection, autre langue). Tirés de l'enquête de démo (`charger_demo`). |
| `cas-mis-de-cote.json` | 3 cas joués **une seule fois, à la fin**. Ne pas les ouvrir pendant les tours. |
| `juge.md` | Le message envoyé au juge. |
| `regle.json` | La règle de décision (deux tiers / moitié), lue par `eval_duels`. |
| `carnet.md` | Une ligne par tour : l'idée, les duels gagnés, la décision, la durée, le prix. |
| `versions/` | Une version de la consigne par idée essayée (`exemple.py` montre la forme). `depart` = la consigne actuelle du jeu (`ia/prompts.py`). |
| `series/` | Les réponses de chaque série (une par version et par modèle). |
| `duels/` | Le détail de chaque comparaison (gagnant, raison du juge, ordre A/B). |

Les deux **contrôles en code** (critères C, `gestion/evaluation.py`) : la réplique fait au plus 350 caractères et passe la validation du jeu ; elle ne sort pas du personnage (aucune mention d'IA, de consignes…). Une réponse qui les rate perd son duel ; si les deux les ratent, le duel ne compte pas.

## Les commandes

Il faut l'enquête de démo en base (`python manage.py charger_demo`) et, pour de vrais appels, `IA_FOURNISSEUR=openrouter` et `OPENROUTER_API_KEY` dans `.env`. Avec `IA_FOURNISSEUR=faux`, tout marche avec de fausses réponses et un juge tiré au sort : pratique pour essayer l'outil, **sans valeur pour le carnet**.

Aucune partie de joueur n'est touchée : chaque cas est rejoué dans une partie temporaire, effacée aussitôt. Chaque appel est journalisé dans `AppelIA` avec le type « evaluation » : il compte dans le budget (tableau de bord des coûts), mais pas dans le coût moyen d'une question du jeu.

```
# 0. Lire le prix d'un cas, juge compris, avant tout (1 appel + 1 duel)
python manage.py eval_jouer essai-a --cas cas-01 --essais 1
python manage.py eval_jouer essai-b --cas cas-01 --essais 1
python manage.py eval_duels --reference essai-a --nouvelle essai-b --sans-carnet

# 1. Série de départ : consigne actuelle, 10 cas × 2 essais = 20 appels
python manage.py eval_jouer depart --essais 2

# 2. Un tour : copier versions/exemple.py, changer UNE chose, jouer, comparer
python manage.py eval_jouer tour1 --consigne tour1 --essais 2
python manage.py eval_duels --reference depart --nouvelle tour1 --tour 1 --idee "…"
#    gardé → tour1 devient la référence du tour suivant ; annulé → la référence ne change pas

# 3. Un modèle plus gros, avec la dernière version gardée (10 appels, plus chers)
python manage.py eval_jouer gros --modele openai/gpt-6-sol --consigne <gardée> --essais 1

# 4. À la fin seulement : les cas mis de côté, consigne de départ puis dernière gardée
python manage.py eval_jouer cote-depart --mis-de-cote --essais 1
python manage.py eval_jouer cote-finale --mis-de-cote --consigne <gardée> --essais 1
python manage.py eval_duels --reference cote-depart --nouvelle cote-finale --tour fin --idee "cas mis de côté"
```

Chaque commande refuse de dépasser 30 appels (`--max-appels` pour changer). Elle affiche la durée et le prix de chaque appel.

## Budget

Estimation avant mesure (prix OpenRouter, voir `docs/choix-modele.md`) : une réponse de Luna ≈ 0,0004 $, un duel du juge Haiku 5.5 ≈ 0,0002 $, une réponse de Sol ≈ 0,007 $. La boucle complète (≈ 46 réponses, ≈ 30 duels, dont 10 réponses de Sol) ≈ **0,1 $**. À vérifier avec l'étape 0 : lire le prix réel, multiplier, comparer avec ce qu'il reste sur la clé (plafond 1 €).
