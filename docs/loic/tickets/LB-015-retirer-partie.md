---
id: LB-015
titre: « Mes parties » — retirer une partie de ma liste, avec alerte si elle est en cours
statut: en cours
membre: Loïc
branche: revue-04/supprimer-partie
créé: 2026-12-26
mis-à-jour: 2026-12-26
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
- [x] Tests : `jeu/test_retirer.py` (14 tests).
- [x] Retaper le code d'une partie retirée la remet dans la liste ; un joueur qui a retiré la partie ne bloque plus la défaite (D-002).
- Relecture de Charlotte : plus obligatoire avant la fusion (règle du groupe changée le 26/12).

## Notes

- 2026-12-26 : écrit par l'agent. Fichiers :
  - `jeu/models.py` et `jeu/migrations/0002_participation_masquee_le.py` (domaine de Charlotte) ;
  - `jeu/services.py` (`participations_visibles`, `retirer_partie`) et `jeu/views.py` (`retirer`, filtre dans `liste` et `partie`), domaine de Charlotte ;
  - `jeu/api.py` (`_partie_du_joueur` ignore les participations masquées), `jeu/urls.py` ;
  - `templates/jeu/liste.html`, `jeu/test_retirer.py`, `docs/specification.md` (§3, §4, §5.2).
- 2026-12-26 (après la fusion de #42 à #45 dans main) : conflits résolus par une fusion de main dans la branche (spec §4 et §5.2, en-tête de `jeu/services.py`, imports de `jeu/views.py`). Puis deux corrections, validées par Loïc :
  - **rejoindre une partie retirée** : `rejoindre_partie` remet la partie dans la liste (`masquee_le = None`) et renvoie maintenant `(partie, etat)` avec `REJOINT`, `DEJA_INSCRIT` ou `REVENU`. Message : « L'enquête est revenue dans vos dossiers. »
  - **accusation (D-002)** : `tous_elimines(partie)` ne compte que les joueurs qui n'ont pas retiré la partie. Elle sert à l'accusation et au retrait : si ceux qui restent se sont tous trompés, la partie passe « perdue ».
  - 4 tests de plus dans `jeu/test_retirer.py` (14 au total).
- 2026-12-26 (fin de session) : PR #46 fusionnée dans `main` par Qoquan, sans relecture (elle n'est plus obligatoire depuis le 26/12). Conflits avec #42 et #43 résolus avant la fusion. Reste : `python manage.py migrate` en local (migration `jeu.0002`) ; la migration Neon tourne au déploiement.
