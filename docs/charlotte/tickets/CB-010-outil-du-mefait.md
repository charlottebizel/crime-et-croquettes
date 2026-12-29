---
id: CB-010
titre: Les objets deviennent les « outils du méfait » (D-004)
statut: en cours
branche: revue-04/outil-du-mefait
créé: 2026-12-29
mis-à-jour: 2026-12-29
---
## Contexte

Le synopsis d'une enquête générée donnait souvent l'objet de la solution (« Qui a volé le saumon ? », saumon parmi les objets). Décision D-004 : l'objet est l'outil qui a servi au méfait, comme l'arme du crime au Cluedo.

## Critères d'acceptation

- [x] Consigne de génération et validation : un synopsis qui nomme un outil est refusé (tests `ia/test_generation.py`)
- [x] Libellés « Outil(s) du méfait » : fiche, accusation, accueil (accueil vu en production)
- [x] D-004 écrite, spec mise à jour (PR #54)
- [ ] Une vraie génération vérifiée : outils et synopsis cohérents
- [ ] Rapport final mis à jour (§1, §8.2, captures où l'on voit « Objets »)

## Journal du ticket

- 2026-12-29 : créé, PR #54 fusionnée et déployée ; 387 tests verts.
