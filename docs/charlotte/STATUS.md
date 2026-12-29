# État de Charlotte, mis à jour le 2026-12-29

## Où j'en suis

Tout est sur `main` et en production (PR #51 à #56, 407 tests verts) : coûts IA réels dans le rapport final, bug du tirage de carte corrigé, « outils du méfait » (D-004), thème trop sombre refusé avec trois idées, D-002 acceptée. Il reste surtout des vérifications à la main en production et la fin du rapport final avec Loïc. Remise le 3 ou le 5 janvier (à confirmer).

## Tickets ouverts

| Ticket | Sujet | Reste |
| --- | --- | --- |
| CB-009 | Erreur 500 en tirant une carte | tirer une carte en production |
| CB-010 | Outils du méfait (D-004) | vraie génération à vérifier ; rapport final (§1, §8.2, captures) |
| CB-011 | Thème trop sombre | idées cliquables vues dans le navigateur ; génération qui suit le thème |
| CB-001 à CB-005 | Revue n°2 (fusionnées) | vérifications à la main ; CB-002 : dépôt Teams ; CB-005 : délai gunicorn |

## Prochaine action

1. En production : tirer une carte, taper « Les croquettes empoisonnées » (message et 3 idées), cliquer une idée et lancer l'enquête ; cocher CB-009, CB-010, CB-011.
2. Envoyer à Loïc le résumé des PR #51 à #56.
3. Avec Loïc : rapport final §7 (essais NVDA et téléphone), §9 (planning et rôles), §1 et §8.2 (outils du méfait) ; confirmer la date de remise.
4. Corriger dans `AGENTS.md` le nom git de Charlotte (`charlotte`), par PR.
