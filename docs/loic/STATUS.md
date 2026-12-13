# État de Loïc, mis à jour le 2026-12-13

## Où j'en suis

Polices hébergées par le site (issue #26 de la fiche légale) : PR #35 fusionnée, déployée et vérifiée en production le 13/12. Les PR #18, #19, #21, #22 et #23 sont fusionnées depuis le 05/12, mais aucune n'a de review enregistrée sur GitHub. Sur une vraie partie, seule la question marche : il manque les endpoints POST carte, avis et fiche.

## Tickets ouverts

| Ticket | Sujet | Statut |
| --- | --- | --- |
| LB-002 | Écran de partie en Vue 3 | fusionné (#18) ; reste : vérification navigateur, review |
| LB-003 | Commande charger_demo | fusionné (#19) ; reste : lancement sur Render |
| LB-004 | Mes parties, vraies parties | fusionné (#19) ; reste : endpoints POST carte, avis, fiche |
| LB-005 | Tableau de bord des coûts | fusionné (#19) ; reste : capture avec de vrais coûts |
| LB-008 | Boucle d'amélioration (`eval/`) | fusionné (#23) ; reste : règle validée, séries avec la clé OpenRouter |

## Prochaine action

1. Captures « après » des polices pour le rapport, en navigation privée (onglet Réseau : filtre Police, puis filtre `google` vide).
2. Avec Charlotte : régler la protection de `main` pour que chaque PR soit relue avant le merge (ses PR #24 et #27 à #31 sont aussi fusionnées par elle-même ; aucune PR ouverte le 13/12).
3. LB-008 : faire valider la règle de `eval/regle.json`, jouer la boucle avec la clé OpenRouter (à montrer le 15/12).
4. LB-009 : endpoint « Tirer une carte » (ticket à créer).
5. Après la clé OpenRouter sur Render : `charger_demo` en production, capture du tableau de bord avec de vrais coûts.
