---
id: CB-005
titre: Génération d'enquête par l'IA et création de partie (O1, O4)
statut: en cours
branche: revue-03/generation-enquete
créé: 2026-12-12
mis-à-jour: 2026-12-29
---
## Contexte

Tâche S4 de la répartition : sans elle, seule la démo est jouable. Part de la branche erreurs-ia : à merger après la #24 (plafond de jetons).

## Critères d'acceptation

- [x] Schéma, prompt (solution imposée, thème encadré) et validation §7.3 (règle stricte) : tests `ia/test_generation.py`
- [x] Un seul nouvel essai si invalide, chaque essai journalisé ; panne non réessayée : tests
- [x] Quota `parties_par_mois` vérifié avant l'appel ; génération ratée → enquête `erreur`, hors quota : tests `jeu/test_nouvelle.py`
- [x] `/parties/nouvelle/` : redirection vers la partie (5 états, 15 cases) ; 4 erreurs IA avec message clair et saisie conservée : tests
- [x] Une vraie génération OpenRouter réussie (qualité et coût notés pour le rapport)
- [ ] Délai gunicorn de 200 s vérifié sur Render

## Journal du ticket

- 2026-12-12 : créé ; code et tests faits, Ruff/check/pytest verts ; PR #30 ouverte, relecture demandée à Loïc.
- 2026-12-29 : 2 générations réelles en production (journal des appels, `calcul_pricing`), coût ≈ 0,0016 € dans le rapport. Qualité : le thème n'était pas toujours suivi → CB-010 et CB-011. Reste : le délai gunicorn de 200 s sur Render.
