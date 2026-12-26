---
id: LB-013
titre: Landing page — accroche, mini-scène, étapes, captures, formules
statut: en cours
membre: Loïc
branche: revue-04/landing-page
créé: 2026-12-26
mis-à-jour: 2026-12-26
---
## Objectif

La page d'accueil `/` doit donner envie de jouer en quelques secondes et mener à la démo sans inscription. Exigence O6 (landing page avec les formules). Choix de Loïc (26/12) : captures fixes du vrai jeu plus une mini-scène d'interrogatoire animée en CSS, et les formules affichées sur la page.

## Critères d'acceptation

- [x] Accroche : titre, phrase d'explication, bouton « Lancer l'enquête de démo » ; « Créer un compte gratuit » pour un visiteur, « Mes parties » pour un joueur connecté.
- [x] Mini-scène animée en CSS (question, réponse, jauge de stress, tampon « Nouvel indice »), sans JavaScript ; elle reste figée en état final si le visiteur a réduit les animations (`prefers-reduced-motion`). La légende dit qu'en jeu les réponses sont générées par une IA.
- [x] « Comment ça marche » (4 étapes) et « Pourquoi y jouer » (entre amis jusqu'à 6, en classe, rien à installer).
- [x] Trois captures du jeu de démo (`static/img/accueil/*.webp`, 1280×820, 50–100 Ko), avec texte alternatif, `width`/`height` et chargement paresseux.
- [x] Formules Free et Pro lues en base, lien vers `/tarifs/`, « Rien n'est vendu ».
- [x] Encadré transparence IA et lien vers `/legal/`.
- [x] Pas de débordement horizontal sur téléphone (390 px).
- [x] Tests : `pages/test_accueil.py` (6 tests) ; les 3 tests de l'accueil de `pages/tests.py` reçoivent la fixture `db`.
- Relecture de Charlotte : plus obligatoire avant la fusion (règle du groupe changée le 26/12).

## Notes

- 2026-12-26 : écrit par l'agent. Fichiers : `templates/pages/accueil.html` (réécrit), `static/css/accueil.css` (nouveau), `static/img/accueil/` (3 captures, prises avec le code de la branche `revue-04/accusation` dans un worktree temporaire), `pages/views.py` (domaine de Charlotte : la vue passe `paliers` et `suspect_scene`), `pages/test_accueil.py` (nouveau), `pages/tests.py` (domaine de Charlotte : fixture `db`, car la page lit maintenant la base), `docs/specification.md` (§5.1).
- Les captures montrent l'accusation et l'écran de résultat de LB-011 (PR #42) : si cette PR change d'aspect, refaire les captures.
- Vu en passant, hors de ce ticket : le bouton « S'inscrire » de l'en-tête (`base.html`) déborde un peu de son fond sur ordinateur ; `/favicon.ico` répond 404.
- 2026-12-26 (fin de session) : PR #44 fusionnée dans `main` par Qoquan, sans relecture (elle n'est plus obligatoire depuis le 26/12). Les captures de l'accueil montrent l'accusation telle que fusionnée avec #42.
