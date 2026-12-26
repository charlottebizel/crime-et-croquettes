---
id: LB-011
titre: Accusation et écran de résultat (fin de partie)
statut: en cours
membre: Loïc
branche: revue-04/accusation
créé: 2026-12-26
mis-à-jour: 2026-12-26
---
## Objectif

Pouvoir finir une partie : désigner le coupable, l'objet et le lieu, puis voir le dénouement. C'était la dernière mécanique manquante (rapport n°3). Tâche « Accusation : vérification + écran de résultat » de la répartition (S5, Loïc, renfort Charlotte).

Règle d'une accusation fausse : décision **D-002** (proposée par Loïc le 26/12, à valider par Charlotte dans la PR) — le joueur est éliminé, la partie est perdue quand tous les joueurs se sont trompés.

## Critères d'acceptation

- [x] `POST /api/parties/<pk>/accuser/` selon la spec §5.4 : `correcte`, `statut`, `accusation` (§6.8), `resultat` (§6.9 ou null).
- [x] Juste → partie `gagnee` (+ `terminee_le`) ; fausse → joueur éliminé, partie `perdue` quand tous les joueurs se sont trompés (solo : tout de suite).
- [x] Refus : ids manquants, non entiers ou d'une autre enquête → 400 `saisie` ; partie terminée ou joueur éliminé → 403 `interdit` ; non connecté 401 ; partie d'un autre 404 ; GET 405 ; démo 405.
- [x] Verrou `select_for_update` : deux accusations simultanées ne terminent pas la partie deux fois.
- [x] La solution ne sort jamais tant que la partie est en cours, même pour un joueur éliminé (spec §8).
- [x] `GET` de la partie : clés `accusation` et `resultat` ; le résultat reste au rechargement, pour tous les joueurs.
- [x] Écran : bouton Accuser actif, fenêtre `<dialog>` (focus piégé, Échap, préremplie par les cases « validé » de la fiche), avertissement « une seule accusation », erreur affichée dans la fenêtre sans perdre les choix.
- [x] Bandeau « hors jeu » pour un joueur éliminé ; écran de résultat (solution, portrait, pièces qui prouvaient, bilan, accusations, boutons) avec « Généré par IA ».
- [x] Aucun appel à l'IA.
- [x] Tests : `jeu/test_api_accusation.py` (22 tests).
- [x] Essai réel dans Chrome (sans fenêtre) sur une base d'essai : fausse accusation de `joueur` → bandeau ; juste de `moustache` → « Affaire résolue » ; rechargement → résultat gardé ; téléphone (390 px) ; aucune erreur dans la console.
- [ ] Essai par Loïc dans son navigateur.
- [ ] D-002 acceptée par Charlotte.

## Notes

- 2026-12-26 : écrit par l'agent, en deux lots (serveur, puis écran).
  - Serveur (domaine de Charlotte) : `jeu/services.py` (`est_elimine`, `peut_accuser`, `accuser`), `jeu/lecture.py` (`accusation`, `resultat`, clés dans `etat_partie`), `jeu/api.py` (vue `accuser`), `jeu/api_urls.py`, `jeu/test_api_accusation.py`.
  - Écran : `static/js/jeu/composants/FormulaireAccusation.js` et `EcranResultat.js` (nouveaux), `EcranPartie.js`, `static/js/jeu/main.js`, `templates/jeu/partie.html` (adresses « Mes parties » / « Nouvelle enquête »), `static/css/partie.css`.
  - Docs : `docs/decisions/D-002-accusation-fausse.md`, spec §4.7, §5.4, §6.1, §6.8, §6.9.
- Pas de migration : le modèle `Accusation` existait déjà.
- Le texte du bandeau de démo ne dit plus « seront branchées avec le jeu complet ».
- Les noms d'objets et de lieux sont affichés tels qu'en base, sans article (« avec Boîte en carton, dans Cuisine »).
- 2026-12-26 (fin de session) : PR #42 fusionnée dans `main` par Qoquan, sans relecture (elle n'est plus obligatoire depuis le 26/12). L'agent a testé dans Chrome sans fenêtre (fausse accusation → bandeau, bonne accusation → « Affaire résolue », téléphone), mais la case « Essai par Loïc » attend son propre essai. D-002 est toujours « proposée » : Charlotte doit l'accepter. Après la fusion de #46, `accuser` ne compte plus les joueurs qui ont retiré la partie (`tous_elimines`).
