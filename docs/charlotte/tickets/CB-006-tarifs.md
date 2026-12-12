---
id: CB-006
titre: Calcul du pricing et page /tarifs/ (O6)
statut: en cours
branche: revue-03/tarifs
créé: 2026-12-12
mis-à-jour: 2026-12-12
---
## Contexte

Tâche S6 « Calcul du pricing depuis le journal + page tarifs » (spec §10).

## Critères d'acceptation

- [x] `calcul_pricing` : G, Q, facteur d'échecs, partie type, mois maximal et marge par palier, faux fournisseur ignoré : tests `gestion/test_pricing.py`
- [x] `/tarifs/` publique, paliers lus en base, lien dans l'en-tête : tests
- [ ] Tableau calculé avec de vrais coûts et transmis à Loïc pour le rapport

## Journal du ticket

- 2026-12-12 : créé ; code et tests faits, Ruff/check/pytest verts ; PR #31 ouverte, relecture demandée à Loïc.
