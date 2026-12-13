---
id: LB-007
titre: Endpoint « Interroger un suspect » (POST question) pour les vraies parties
statut: terminé
membre: Loïc
branche: revue-02/endpoint-interroger
créé: 2026-12-01
---
## Objectif

Sur une vraie partie, le bouton « Interroger » de l'écran Vue doit poser la question au suspect joué par l'IA et afficher sa réponse, le stress à jour, les nouveaux indices du carnet et le compteur de questions. Aujourd'hui l'adresse n'existe pas (erreur 404).

Le service existe déjà (`jeu.services.interroger_suspect`, écrit par Charlotte) : il manque l'adresse de l'API qui le relie à l'écran, plus le quota de questions.

## Critères d'acceptation

- [x] `POST /api/parties/<pk>/suspects/<id>/question/` avec `{"question": "…"}` répond selon la spec §5.4 : `echange`, `suspect`, `nouvelles_entrees`, `compteurs`.
- [x] Erreurs au format commun `{"erreur": {"type", "message"}}` : saisie 400, non connecté 401, partie terminée 403 `interdit`, quota 403 `quota`, partie d'un autre ou suspect inconnu 404, erreurs IA 502/503/402 avec les messages de la spec §7.5.
- [x] Quota `questions_par_partie` du palier de l'hôte, vérifié **avant** l'appel IA (une question refusée ne coûte rien) et revérifié à l'écriture (deux joueurs en même temps).
- [x] Une question refusée n'enregistre rien dans la partie ; un échec de l'IA reste dans le journal `AppelIA`.
- [x] CSRF obligatoire (pas de `csrf_exempt`) ; la démo répond 405 (lecture seule).
- [x] La réponse ne contient ni alibi, ni connaissances, ni secret, ni solution.
- [x] Tests : `jeu/test_api_question.py`.
- [x] Vérifié dans le navigateur sur la vraie partie `SAUMON42` : question → réponse, stress et compteur à jour ; quota atteint → message affiché, question gardée dans le champ.

## Notes

- 2026-12-01 : écrit par l'agent. Fichiers : `jeu/api.py`, `jeu/api_urls.py`, `jeu/lecture.py`, `jeu/services.py` (fichier de Charlotte : exceptions `ErreurJeu` / `SaisieInvalide` / `ActionInterdite` / `QuotaAtteint`, qui héritent de `ValueError` pour ne rien casser, et le quota), `jeu/test_api_question.py` (22 tests). 138 tests passés, Ruff OK.
- Pas encore fait (tâches S4 de Charlotte) : classement fin des erreurs du fournisseur (`delai`, `credit`) et `ModeErreurIA`. En attendant, une erreur du fournisseur non classée est présentée comme `panne`.
- Suite prévue : LB-009 « Tirer une carte », même forme (LB-008 = boucle d'amélioration, demandée entre-temps par le professeur).
- 2026-12-13 : PR #22 fusionnée dans `main` le 2026-12-05 (par Loïc, sans review enregistrée sur GitHub). Ticket terminé.
