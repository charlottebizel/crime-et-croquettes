---
id: D-004
titre: Les « objets » deviennent les « outils du méfait », jamais ce qui a été volé ou abîmé
statut: acceptée
proposée-par: Charlotte
date: 2026-12-29
---
## Contexte

En jouant, Charlotte a vu que le texte d'introduction d'une enquête générée donnait déjà l'objet de la solution : « Qui a volé le saumon ? », avec le saumon parmi les 5 objets. La consigne de génération demandait seulement « 5 objets », sans dire ce qu'est l'objet du crime. Le modèle y mettait donc souvent ce qui avait été volé ou cassé, et le synopsis le nommait. Un tiers de la solution était donné dès la première ligne.

## Décision

- Comme l'arme du crime au Cluedo, l'objet est **ce qui a servi à commettre le méfait** (un tabouret pour grimper, une boîte en carton pour cacher, un plumeau pour pousser). Ce qui a été volé ou abîmé (le saumon, le vase, le canapé) est la victime du méfait : il est raconté dans le synopsis et n'est jamais un des 5 objets.
- Dans le jeu, on affiche **« Outil du méfait »** (fiche de déduction, accusation, accueil). Le mot « arme » a été écarté : trop fort pour des vols de saumon.
- La consigne de génération (`ia/prompts.py`) le dit. Le code le vérifie aussi (`ia/validation.py`) : si le titre ou le synopsis nomme un des 5 outils, la réponse est invalide et le modèle a un seul nouvel essai, comme pour les autres règles.
- Les noms techniques ne changent pas (`Objet`, `objet`, clés JSON de l'API) : le contrat entre le frontend et le backend reste le même.

## Écarté

- Passer à une enquête de meurtre, comme au Cluedo : le jeu vise des amis ou une classe, sur un ton humoristique, et la consigne interdit déjà tout contenu sanglant. Il aurait aussi fallu tout réécrire à quelques jours de la remise.
- Faire seulement confiance à la consigne : la sortie du modèle est une donnée non fiable (règle IA n° 3), donc le code doit vérifier.
- Renommer le modèle `Objet` en `Outil` : migration, API, écrans et tests à changer pour un gain nul pour le joueur.

## Conséquences

- Les enquêtes déjà générées gardent leurs anciens objets ; seules les nouvelles suivent la règle.
- Une génération peut être refusée une fois de plus qu'avant. Au pire elle coûte deux appels, comme pour les autres règles de validation.
- Textes changés dans le domaine de Loïc : `templates/pages/accueil.html`, `static/js/jeu/composants/FormulaireAccusation.js`.
- `docs/specification.md` : modèle Objet, schéma §7.1, règles de validation §7.3.
