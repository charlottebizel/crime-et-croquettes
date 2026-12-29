---
id: CB-008
titre: Coûts IA réels dans le rapport final (capture et calcul_pricing)
statut: terminé
branche: revue-04/capture-tarifs-reelle, revue-04/couts-reels-rapport
créé: 2026-12-29
mis-à-jour: 2026-12-29
---
## Contexte

Demande de Loïc (STATUS du 26/12) : jouer de vraies parties en production, lancer `calcul_pricing` et capturer `/tarifs/` avec les coûts mesurés pour le rapport final (O6).

## Critères d'acceptation

- [x] `/tarifs/` en production affiche des coûts mesurés (vu le 29/12 : enquête ≈ 0,0071 € Free, ≈ 0,0118 € Pro)
- [x] Capture `rapport/printscreen/final/02-tarifs.png` remplacée (PR #51)
- [x] §5.3 et §5.4 du rapport final complétés : sortie de `calcul_pricing`, comparaison avec l'estimation, marge ≈ 4,64 € (PR #52)

## Journal du ticket

- 2026-12-29 : créé et terminé. Sortie de `calcul_pricing` lancée par Charlotte sur la base de production (Shell Render indisponible en offre gratuite).
