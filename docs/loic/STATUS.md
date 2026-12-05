# État de Loïc, mis à jour le 2026-12-01

## Où j'en suis

Écran de partie en Vue (LB-002) : PR #18 en attente de review. Revue n°2 (1er décembre) : LB-003 (`charger_demo`), LB-004 (Mes parties et vraies parties en lecture) et LB-005 (tableau de bord des coûts) poussés sur `feature/revue-2`, **PR #19 ouverte** (base `feature/vue-ecran-partie`, à fusionner après #18), **en attente de la review de Charlotte**. Contrôles avant push : `check` OK, aucune migration manquante, 112 tests passés, Ruff OK. Vérifié chez moi : `charger_demo`, Mes parties, vraie partie en lecture, tableau de bord (coûts à 0 $ en local, faux fournisseur) ; captures faites. Sur une vraie partie, les actions (question, carte, avis, fiche) ne marchent pas encore : il manque les endpoints POST.

## Tickets ouverts

| Ticket | Sujet | Statut |
| --- | --- | --- |
| LB-002 | Écran de partie en Vue 3 et API JSON de démo | en review (PR #18) |
| LB-003 | Commande charger_demo | en review (PR #19) ; reste : lancement sur Render |
| LB-004 | Mes parties et vraies parties en lecture | en review (PR #19) ; reste : endpoints POST |
| LB-005 | Tableau de bord des coûts | en cours (capture avec vrais coûts à faire, après connexion à OpenRouter) |
| LB-007 | Endpoint « Interroger un suspect » (POST question) | écrit et vérifié (138 tests), à pousser sur `revue-02/endpoint-interroger` (base `revue-02/oeil-mot-de-passe`) |
| LB-008 | Boucle d'amélioration de l'interrogatoire (`eval/`) | outils écrits et testés (150 tests) ; à pousser sur `revue-03/boucle-amelioration` ; vraies séries en attente de la clé OpenRouter |
| LB-006 | Icône œil sur les mots de passe | en review (PR #21 sur `revue-02/oeil-mot-de-passe`, base `feature/revue-2`, à fusionner après #19 ; remplace #20) |

## Prochaine action

1. Pousser LB-007 et ouvrir sa PR (base `revue-02/oeil-mot-de-passe`), review Charlotte.
2. Rappeler à Charlotte : fusionner dans l'ordre #18 → #19 → #21 → LB-007, et régler la protection de `main` (mon approbation ne compte pas).
3. LB-008 : faire valider la règle de `eval/regle.json` par Charlotte, récupérer la clé OpenRouter, jouer la boucle (à montrer le 15 décembre).
4. LB-009 : endpoint « Tirer une carte ».
5. Après déploiement : `charger_demo` sur Render (`DEMO_MOT_DE_PASSE` défini avant) ; capture du tableau de bord avec de vrais coûts OpenRouter.
