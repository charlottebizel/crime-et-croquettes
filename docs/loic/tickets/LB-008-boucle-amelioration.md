---
id: LB-008
titre: Boucle d'amélioration de l'interrogatoire (dossier eval/)
statut: en cours
membre: Loïc
branche: revue-03/boucle-amelioration
créé: 2026-12-01
---
## Objectif

Demandé par le professeur (cours de la semaine 5, « La boucle d'amélioration ») : appliquer la boucle à notre fonctionnalité O1, l'interrogatoire des suspects. Essayer une seule idée par tour, la mesurer en duels sur les mêmes cas (contrôles en code, puis un juge qui n'a rien produit), la garder ou l'annuler d'après une règle écrite avant. Sert la partie « choix du modèle » du rapport et le calcul des tarifs. À montrer à la revue du 15 décembre : le dossier `eval/` et son carnet.

## Critères d'acceptation

- [x] `eval/` : le but (critères C/M/H), deux contrôles en code, 10 cas (8 ordinaires, 2 inhabituels), 3 cas mis de côté, le message au juge, la règle, le carnet.
- [x] Une commande qui joue les cas et enregistre réponse, durée et prix (`eval_jouer`), sans toucher aux parties des joueurs, avec un plafond d'appels.
- [x] Une commande qui fait les duels et écrit la ligne du carnet (`eval_duels`) : contrôles d'abord, juge ensuite, ordre A/B tiré au sort, égalités non comptées.
- [x] Tests (`gestion/test_evaluation.py`), sans appel payant.
- [ ] Règle validée avec Charlotte (proposition : ≥ 2/3 gardé, ≤ 1/2 annulé, entre les deux un humain lit).
- [ ] Clé OpenRouter : jouer un cas + un duel, lire le prix, multiplier, vérifier le budget restant.
- [ ] Série de départ, deux tours, modèle plus gros (`openai/gpt-6-sol`), cas mis de côté.
- [ ] Tableau qualité / durée / prix des deux modèles dans `docs/choix-modele.md`.

## Notes

- 2026-12-01 : outils et dossier écrits par l'agent. Fichiers : `gestion/evaluation.py`, `gestion/management/commands/eval_jouer.py` et `eval_duels.py`, `gestion/test_evaluation.py` (12 tests), `eval/`. 150 tests passés, Ruff OK. Essai complet avec le faux fournisseur (20 + 20 réponses, 20 duels, ligne du carnet) : la mécanique marche. Les vraies séries attendent la clé OpenRouter (chez Charlotte, `.env` local vide).
- Juge : `anthropic/claude-haiku-5.5` (même prix que Luna, autre famille de modèle, il ne produit aucune réponse).
- Les appels d'évaluation sont journalisés avec le type « evaluation » : ils comptent dans le budget, pas dans le coût moyen d'une question du jeu.
- Une idée gardée se reporte ensuite dans `ia/prompts.py` (fichier de Charlotte) par une PR à part.
