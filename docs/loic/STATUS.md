# État de Loïc, mis à jour le 2026-12-26

## Où j'en suis

Toutes les mécaniques de jeu sont dans `main` : tirer une carte, accuser, écran de résultat, rejoindre par code, retirer une partie. La landing page, le coût IA mesuré sur `/tarifs/` et un faux fournisseur crédible y sont aussi. Les PR #40 à #46 sont fusionnées (369 tests, CI verte). La relecture n'est plus obligatoire avant la fusion (règle changée le 26/12). D-002 est toujours « proposée ». Le rendu final est attendu entre le 3/01 (planning) et le 5/01 : la date est à confirmer.

## Tickets ouverts

| Ticket | Sujet | Reste |
| --- | --- | --- |
| LB-009 à LB-015 | Carte, tarifs, accusation, rejoindre, landing, faux fournisseur, retirer | essais navigateur de Loïc (LB-009, 010, 011, 012) |
| LB-010 | Coût IA sur `/tarifs/` | vrais coûts en production |
| LB-002 à LB-005, LB-008 | Écran Vue, démo, Mes parties, coûts, `eval/` | voir chaque ticket (vérifications, clé OpenRouter) |

## Prochaine action

1. En local, sur `main` : `git pull`, `python manage.py migrate`, puis essayer dans le navigateur une partie complète (carte, accusation, rejoindre, retirer) et cocher les cases « Essai par Loïc ».
2. Avec Charlotte : faire accepter D-002 (passer son statut à « acceptée » par PR), et écrire la nouvelle règle de relecture dans `AGENTS.md` (PR).
3. Avec Charlotte : lancer de vraies parties en production avec OpenRouter, puis `python manage.py calcul_pricing`, et faire la capture de `/tarifs/` avec les coûts mesurés, pour le rapport.
4. Confirmer la date de remise (3 ou 5 janvier), puis : rapport final (partie produit), carnet métacognitif, support de l'oral.
5. Audit accessibilité et téléphone sur toutes les pages ; corriger le bouton « S'inscrire » qui déborde et le `favicon.ico` en 404.
