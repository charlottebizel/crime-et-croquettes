# État de Charlotte, mis à jour le 2026-12-12

## Où j'en suis

Les tâches backend de la revue n°2 sont codées et testées : erreurs IA, page légale, suppression du compte, carnet et fiche, génération d'enquête, pricing. Les 6 PR (#24, #27 à #31) attendent la relecture de Loïc. Rien n'est vérifié en production : il faut la clé OpenRouter du cours, plafonnée à 1 €, sur Render et en local.

## Tickets ouverts

| Ticket | Sujet | Statut |
| --- | --- | --- |
| CB-001 | Erreurs IA et ModeErreurIA (PR #24) | en cours, relecture |
| CB-002 | Fiche légale et /legal/ (PR #27) | en cours, relecture |
| CB-003 | Supprimer mon compte (PR #28, après #27) | en cours, relecture |
| CB-004 | Avis du carnet et cases de fiche (PR #29) | en cours, relecture |
| CB-005 | Génération d'enquête (PR #30, après #24) | en cours, relecture |
| CB-006 | Pricing et /tarifs/ (PR #31) | en cours, relecture |

## Prochaine action

1. Faire merger dans l'ordre : #24, #27, #28, #30, #29, #31. Résoudre le conflit de `jeu/services.py` entre #29 et #30.
2. Mettre la clé du cours dans `.env` et sur Render, puis lancer `charger_demo` sur Render (`DEMO_MOT_DE_PASSE`).
3. Avant mardi 15/12 à 18 h : déposer sur Teams le lien de `docs/fiche-legale.md` et l'adresse `/legal/` en production.
4. Jouer une vraie partie (une génération et des questions), puis passer `calcul_pricing` à Loïc pour le rapport.
5. Vérifier les régions de Render et de Neon et compléter la fiche légale.
