---
id: D-003
titre: La relecture d'une PR par l'autre membre devient facultative
statut: acceptée
proposée-par: Loïc
date: 2026-12-26
---
## Contexte

`AGENTS.md` demandait que chaque PR soit relue par l'autre membre avant le merge. Dans les faits, cette règle bloquait l'avancement : Loïc et Charlotte n'ont pas le même temps à consacrer au projet, et des PR restaient en attente alors que la remise approche (3 ou 5 janvier 2027). Les PR #40 à #46 du 26/12 ont été fusionnées sans relecture.

Le groupe a changé la règle le 26/12 (selon Loïc). Cette décision l'écrit dans le dépôt, pour que les agents des deux membres appliquent la même règle.

## Décision

- La relecture par l'autre membre est **facultative**. Chacun peut fusionner sa propre PR quand la CI (« Qualité et tests ») est verte.
- Une PR qui touche au domaine de l'autre membre le dit toujours dans sa description (règle déjà dans `AGENTS.md`). L'autre peut la relire avant ou après la fusion, s'il le souhaite.
- Les autres règles ne changent pas : une tâche par branche et par PR, jamais de push sur `main`, jamais de push forcé.

## Écarté

- Garder la relecture obligatoire : elle bloquait l'avancement, parce que les deux membres n'ont pas le même temps disponible.

## Conséquences

- `AGENTS.md` : la règle générale et la règle 7 de Loïc sont réécrites (même PR que cette décision).
- La CI devient le seul contrôle avant la fusion : les tests et Ruff doivent rester à jour.
- Les tickets n'ont plus de case « PR relue » à cocher.
- La relecture croisée reste possible avec `consignes/relecture-croisee.md`, quand un membre la demande.
