---
id: CB-007
titre: Corrections légales du rapport n°2 et régions des hébergeurs
statut: terminé
branche: revue-03/corrections-legales, revue-03/regions-hebergeurs
créé: 2026-12-15
mis-à-jour: 2026-12-29
---
## Contexte

Remarques de Loïc au §4 du rapport d'avancement n°2, avant le dépôt du devoir légal (15/12, 18 h) : la page `/tarifs/` contredisait la page légale, la purge du journal n'avait pas d'issue, les régions de Render et Neon n'étaient pas vérifiées.

## Critères d'acceptation

- [x] `/tarifs/` : prix indicatif, « rien n'est vendu », passage en Pro gratuit (test `gestion/test_pricing.py`, vu en production)
- [x] Purge du journal des appels suivie dans l'issue #37, citée dans la fiche
- [x] Régions vérifiées (Render : Oregon, Neon : Ohio) et écrites sur `/legal/` avec l'encadrement (test `pages/tests.py`, vu en production)
- [x] `rapport/fiche-legale.pdf` régénéré ; rapport n°2 corrigé et ajouté au dépôt

## Journal du ticket

- 2026-12-15 : PR #38 et #39 fusionnées sans relecture préalable (demande de Charlotte, dépôt le soir même) ; 244 tests verts.
