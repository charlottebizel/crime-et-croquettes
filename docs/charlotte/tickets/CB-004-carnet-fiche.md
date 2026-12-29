---
id: CB-004
titre: Endpoints avis du carnet et case de fiche
statut: en cours
branche: revue-03/carnet-fiche
créé: 2026-12-12
mis-à-jour: 2026-12-29
---
## Contexte

L'écran Vue de Loïc appelait déjà `carnet/<id>/avis/` et `fiche/<id>/` (spec §5.4), qui répondaient 404 en vraie partie. Tâches S5 « Carnet (vues) » et « Fiche (vues) ».

## Critères d'acceptation

- [x] Avis personnel enregistré (une ligne par joueur et entrée), note facultative : tests `jeu/test_api_carnet_fiche.py`
- [x] Case : inconnu → barré → validé → inconnu, réponse `{case: {id, nom, etat}}` : test
- [x] Partie d'un autre, élément d'une autre partie, case d'un autre joueur → 404 ; non connecté → 401 ; démo → 405 : tests
- [ ] Vérifié à la main sur SAUMON42 (rechargement conserve l'état)

## Journal du ticket

- 2026-12-12 : créé ; code et tests faits, Ruff/check/pytest verts ; PR #29 ouverte, relecture demandée à Loïc.
- 2026-12-29 : PR fusionnée le 12/12 ; reste la vérification à la main ci-dessus.
