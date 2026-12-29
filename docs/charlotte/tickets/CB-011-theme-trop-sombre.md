---
id: CB-011
titre: Thème trop sombre refusé avant l'IA, avec trois idées
statut: en cours
branche: revue-04/theme-trop-sombre
créé: 2026-12-29
mis-à-jour: 2026-12-29
---
## Contexte

« Les croquettes empoisonnées » a donné une enquête sur un saumon : la consigne disait à l'IA d'ignorer un thème violent, sans prévenir le joueur. Choix de Charlotte : un message d'erreur et trois idées de thèmes, détection par liste de mots (option 1).

## Critères d'acceptation

- [x] `jeu/themes.py` : racines, mots exacts, exceptions ; refus avant le quota et l'IA (tests `jeu/test_themes.py`)
- [x] Message, saisie conservée, 3 idées cliquables sur `/parties/nouvelle/` (test du HTML rendu)
- [x] Consigne : l'IA respecte le thème (PR #55)
- [ ] Affichage et clic sur les idées vérifiés dans le navigateur
- [ ] Une vraie génération qui respecte le thème

## Journal du ticket

- 2026-12-29 : créé, PR #55 fusionnée et déployée ; 407 tests verts.
