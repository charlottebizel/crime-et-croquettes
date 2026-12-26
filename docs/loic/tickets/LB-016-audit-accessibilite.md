---
id: LB-016
titre: Audit accessibilité et téléphone (12 écrans), avec les corrections
statut: en cours
membre: Loïc
branche: revue-04/audit-accessibilite
créé: 2026-12-26
mis-à-jour: 2026-12-26
---
## Objectif

Tâche « Audit accessibilité et responsive » de la répartition (O3, O7, 4 h). Vérifier que chaque écran est utilisable sur téléphone, au clavier, avec un lecteur d'écran, avec un zoom fort et les animations réduites, puis corriger ce qui bloque. Choix de Loïc (26/12) : axe-core, une seule PR, admin inclus.

## Critères d'acceptation

- [x] 12 écrans audités avec axe-core (WCAG 2.0, 2.1 A et AA, bonnes pratiques), sur ordinateur et sur téléphone.
- [x] Après les corrections : 0 problème axe-core sur les 12 écrans.
- [x] Aucun débordement horizontal à 320 et 390 px ; aucune cible tactile sous 44 px ; aucun champ sous 16 px.
- [x] Focus visible à chaque arrêt du clavier ; les fenêtres se ferment avec Échap ; aucune animation quand le visiteur demande de les réduire.
- [x] Rapport `docs/loic/audit-accessibilite.md`, avec un tableau avant / après.
- [x] Garde-fous automatiques : `pages/test_accessibilite.py`.
- [ ] Essai par Loïc avec NVDA (liste dans le rapport).
- [ ] Essai par Loïc sur son téléphone, en production (liste dans le rapport).

## Notes

- 2026-12-26 : écrit par l'agent. Fichiers :
  - `static/css/theme.css`, `static/css/partie.css`, `static/css/gestion.css` ;
  - `static/js/jeu/composants/CarteSuspect.js`, `EcranPartie.js`, `Interrogatoire.js` ;
  - `static/js/gestion/composants/TableauCouts.js` ;
  - `templates/base.html`, `templates/pages/accueil.html`, `templates/jeu/liste.html` ;
  - `static/img/favicon.svg` (nouveau), `pages/test_accessibilite.py` (nouveau), `docs/loic/audit-accessibilite.md` (nouveau).
  - Aucun fichier du domaine de Charlotte.
- Le script d'audit et axe-core sont restés dans le scratchpad de la session, hors du dépôt.
