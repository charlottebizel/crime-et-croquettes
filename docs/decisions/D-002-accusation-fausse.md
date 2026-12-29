---
id: D-002
titre: Une accusation fausse élimine le joueur ; la partie est perdue quand tous les joueurs se sont trompés
statut: acceptée
proposée-par: Loïc
date: 2026-12-26
---
## Contexte

La spec (§4, étape 7) laissait ouverte la règle d'une accusation fausse : « [À valider ensemble] partie perdue pour ce joueur, ou pénalité et possibilité de réessayer ». L'accusation et l'écran de résultat (LB-011) ne peuvent pas être codés sans cette règle, et c'est la dernière mécanique qui manque pour finir une partie avant la remise.

Une partie peut avoir plusieurs joueurs (`Participation`) qui partagent le carnet, les cartes et le compteur de questions. Le statut (`en_cours`, `gagnee`, `perdue`) est porté par la `Partie`, donc commun à tous ; chaque `Accusation` est propre à un joueur.

## Décision

Règle du Cluedo :

- **Accusation juste** : la partie est gagnée pour tous ses joueurs (`gagnee`). Elle se termine (`terminee_le`).
- **Accusation fausse** : **ce joueur est éliminé**. Il ne peut plus accuser, mais il garde l'accès à la partie (lecture, questions, cartes) pour aider les autres. La partie reste `en_cours`.
- Quand **tous les joueurs** de la partie ont fait une fausse accusation, la partie est perdue (`perdue`). En solo, une accusation fausse fait donc perdre tout de suite.
- La solution n'est révélée qu'une fois la partie finie, à tous ses joueurs ; jamais à un joueur éliminé tant que la partie continue (spec §8).

## Écarté

- **Partie perdue pour tout le monde dès la première erreur** : en multijoueur, un joueur ferait perdre les autres sans qu'ils aient pu accuser.
- **Pénalité et nouvel essai** (par exemple −5 questions, 3 essais) : plus de règles à coder, tester et expliquer, et on pourrait trouver la solution en essayant toutes les combinaisons.

## Conséquences

- `jeu/services.py` : `accuser()`, `peut_accuser()`, `est_elimine()` ; verrou sur la partie pour que deux accusations simultanées ne la terminent pas deux fois.
- Spec : §4 étape 7, §5.4 (`accuser/`), §6.1 et nouveaux §6.8 (`accusation`) et §6.9 (`resultat`).
- Écran Vue : formulaire d'accusation qui prévient « une seule accusation », message « vous êtes hors jeu » si la partie continue, écran de résultat pour tous les joueurs quand elle est finie.
- Aucun appel à l'IA, aucun coût.
- Charlotte valide cette décision en relisant la PR de LB-011 ; elle passe alors à « acceptée ».
- Acceptée par Charlotte le 2026-12-29.
