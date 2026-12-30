---
id: LB-017
titre: Idée de thème refusée et rapport final à jour après les « outils du méfait »
statut: en cours
membre: Loïc
branche: revue-04/corrections-outil-du-mefait
créé: 2026-12-29
mis-à-jour: 2026-12-29
---
## Objectif

Après D-004, l'idée « La pelote de laine volée » menait à une erreur avec le faux fournisseur, et le rapport final gardait des phrases périmées.

## Critères d'acceptation

- [x] Chaque idée de thème proposée donne une enquête avec le faux fournisseur (test automatique).
- [x] Le rapport final parle d'« outil du méfait », cite D-004 et ne dit plus que les coûts restent à mesurer ; PDF régénéré.
- [x] Captures `08-fiche.png`, `12-j-accuse.png` et `static/img/accueil/accusation.webp` refaites avec les nouveaux textes.

## Notes

- 2026-12-29 : touche au domaine de Charlotte (`jeu/themes.py`, `jeu/test_themes.py`), à signaler dans la PR.
- 2026-12-29 : captures refaites sur une base temporaire, avec le faux fournisseur et la même partie que les autres captures.
- Étiquette des pièces à conviction : « Outil du méfait · … » (`jeu/lecture.py`, `jeu/demo.py`), domaine de Charlotte. Captures 01, 01b, 10, 11, 13 et 14 refaites aussi.
- `ia/fournisseurs/faux.py` cherchait encore « Objets : » alors que le prompt écrit « Outils du méfait : » : un indice sur un outil était relié à un suspect. Corrigé, avec un test (domaine de Charlotte).
- Vu mais non corrigé : le filtre refuse « Les fusilli volés » ou « La guerre des coussins », et accepte « Le chat étranglé ».
