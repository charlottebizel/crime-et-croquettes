---
id: LB-015
titre: « Mes parties » — retirer une partie de ma liste, avec alerte si elle est en cours
statut: en cours
membre: Loïc
branche: revue-04/supprimer-partie
créé: 2026-12-26
---
## Objectif

Sur « Mes parties », on doit pouvoir enlever une partie de la liste, avec une alerte si elle est encore en cours (demande de Loïc, 26/12).

Décision de Loïc (26/12) : **retirer de ma liste**, sans effacer. Une vraie suppression rendrait une partie du quota mensuel, puisque `parties_ce_mois` compte les parties créées. On pourrait alors créer, supprimer et recommencer au-delà du budget IA. Elle supprimerait aussi la partie pour les invités et des lignes utiles au bilan.

## Critères d'acceptation

- [x] Bouton « Retirer de ma liste » sur chaque dossier de « Mes parties ».
- [x] Une fenêtre d'alerte (`<dialog>`) avant tout retrait. Pour une partie en cours, un avertissement en plus : « Cette enquête est encore en cours. Vous ne pourrez plus la reprendre. »
- [x] Le serveur exige `confirmer=1` pour une partie en cours, au cas où la fenêtre serait contournée.
- [x] Rien n'est effacé : `Participation.masquee_le` est rempli et la partie reste en base. Le quota n'est pas rendu et `AppelIA` est intact.
- [x] La partie retirée disparaît de la liste et répond 404 à ce joueur (page et API). Les autres enquêteurs continuent.
- [x] La partie d'un autre joueur répond 404. Un visiteur non connecté va vers la connexion. GET → 405.
- [x] Tests : `jeu/test_retirer.py` (10 tests).
- [ ] PR relue par Charlotte.

## Notes

- 2026-12-26 : écrit par l'agent. Fichiers :
  - `jeu/models.py` et `jeu/migrations/0002_participation_masquee_le.py` (domaine de Charlotte) ;
  - `jeu/services.py` (`participations_visibles`, `retirer_partie`) et `jeu/views.py` (`retirer`, filtre dans `liste` et `partie`), domaine de Charlotte ;
  - `jeu/api.py` (`_partie_du_joueur` ignore les participations masquées), `jeu/urls.py` ;
  - `templates/jeu/liste.html`, `jeu/test_retirer.py`, `docs/specification.md` (§3, §4, §5.2).
- **À reprendre après la fusion de #43 (rejoindre par code)** : `rejoindre_partie` trouvera une participation masquée avec `get_or_create` et redirigera vers une page 404. Il faudra choisir entre remettre la partie dans la liste (`masquee_le = None`) ou refuser poliment.
- **À reprendre après la fusion de #42 (accusation)** : un joueur qui a retiré la partie compte toujours parmi les participants. Une partie à plusieurs ne passe donc pas « perdue » tant qu'il n'a pas accusé. Il faudrait l'ignorer dans ce calcul.
- Conflits probables avec #43 dans `templates/jeu/liste.html`, `jeu/views.py`, `jeu/urls.py` et la spec §5.2 : à résoudre à la fusion.
