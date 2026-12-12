---
id: CB-002
titre: Fiche légale et page /legal/ (O7)
statut: en cours
branche: revue-03/page-legale
créé: 2026-12-12
mis-à-jour: 2026-12-12
---
## Contexte

Devoir « Le droit de votre produit » : `docs/fiche-legale.md` + page légale en production, à déposer sur Teams avant le 15/12 18 h.

## Critères d'acceptation

- [x] `docs/fiche-legale.md` suit le gabarit du cours (5 questions avec case et preuve, 3 traitements, changements, promesses, questions)
- [x] `/legal/` publique, liée dans le pied de page de toutes les pages : tests `pages/tests.py`
- [x] « Vous parlez à une IA » au-dessus du champ de question : test
- [ ] Page vérifiée en production et dépôt Teams fait
- [ ] Régions Render et Neon vérifiées et ajoutées à la fiche

## Journal du ticket

- 2026-12-12 : créé ; code et tests faits, Ruff/check/pytest verts ; PR #27 ouverte, relecture demandée à Loïc.
