---
id: CB-003
titre: Supprimer mon compte (O7, issue #25)
statut: en cours
branche: revue-03/suppression-compte
créé: 2026-12-12
mis-à-jour: 2026-12-29
---
## Contexte

Droit à l'effacement (RGPD) promis par la page légale. Part de la branche page-legale : à merger après la #27.

## Critères d'acceptation

- [x] `/comptes/supprimer/` exige la connexion et le mot de passe : tests `comptes/test_suppression.py`
- [x] Après suppression, rien en base ne mène au joueur ; AppelIA et messages chez un autre joueur à NULL : test
- [x] Lien dans le pied de page (connecté) et dans la page légale
- [ ] Vérifié à la main dans le navigateur

## Journal du ticket

- 2026-12-12 : créé ; code et tests faits, Ruff/check/pytest verts ; PR #28 ouverte, relecture demandée à Loïc.
- 2026-12-29 : PR fusionnée le 12/12 ; reste la vérification à la main ci-dessus.
