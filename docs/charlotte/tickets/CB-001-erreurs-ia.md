---
id: CB-001
titre: Les 4 erreurs IA provocables par l'admin (O5)
statut: en cours
branche: revue-03/erreurs-ia
créé: 2026-12-12
mis-à-jour: 2026-12-29
---
## Contexte

Revue n°2 : montrer en direct les erreurs délai, panne, crédit et invalide (O5), sans payer de vrai appel. Tâche S4 de la répartition.

## Critères d'acceptation

- [x] openrouter.py classe chaque erreur du SDK (timeout → délai, 402 → crédit, reste → panne) : test `ia/test_erreurs.py`
- [x] Modèle `ModeErreurIA` (une seule ligne, admin seulement) : un mode ≠ normal lève l'erreur sans appel, journalisée avec coût 0
- [x] L'API renvoie le bon statut et le message joueur, question conservée, compteur inchangé : tests API
- [x] `max_tokens` envoyé (IA_MAX_JETONS_SORTIE) : test
- [ ] Démo des 4 erreurs faite en production (après merge)

## Journal du ticket

- 2026-12-12 : créé ; code et tests faits, Ruff/check/pytest verts ; PR #24 ouverte, relecture demandée à Loïc.
- 2026-12-29 : PR fusionnée le 12/12 ; reste la vérification à la main ci-dessus.
