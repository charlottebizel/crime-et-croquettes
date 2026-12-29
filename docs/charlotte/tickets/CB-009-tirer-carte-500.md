---
id: CB-009
titre: Erreur 500 en production en tirant une carte
statut: en cours
branche: revue-04/tirer-carte-postgresql
créé: 2026-12-29
mis-à-jour: 2026-12-29
---
## Contexte

Tirer une carte renvoyait toujours « code 500 » en production. Cause : `select_for_update()` avec un `select_related` sur le profil de l'hôte (LEFT OUTER JOIN), refusé par PostgreSQL ; SQLite ignore le verrou, donc les tests passaient.

## Critères d'acceptation

- [x] Verrou limité à la partie (`of=("self",)`), test de régression qui échoue sans la correction (PR #53)
- [x] Les autres `select_for_update` vérifiés : seulement des jointures INNER
- [ ] Tirage d'une carte vérifié en production

## Journal du ticket

- 2026-12-29 : créé, corrigé, PR #53 fusionnée et déployée ; 381 tests verts. Piste : faire tourner la CI sur PostgreSQL.
