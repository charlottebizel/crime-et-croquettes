"""
jeu/themes.py — Thèmes trop sombres pour le jeu, et idées de remplacement (spec §4 étape 1).

Crimes et Croquette est un jeu humoristique pour des amis ou une classe :
personne ne meurt, personne n'est blessé. Avant tout appel à l'IA, le code
cherche dans le thème tapé des mots violents ou choquants. S'il en trouve, la
génération est refusée avec un message et trois idées de thèmes : aucun appel
payant, aucune enquête comptée dans le quota, saisie conservée.

Recherche par mots, sans majuscules ni accents :
- RACINES : le mot commence par la racine (« empoisonn » trouve « empoisonnées ») ;
- MOTS : le mot doit être exactement celui-ci (« viol » ne doit pas trouver
  « violet » ni « violon ») ;
- EXCEPTIONS : expressions courantes retirées avant la recherche
  (« mort de rire », « sang-froid »…).

Une liste de mots ne comprend pas le sens : elle rate des formulations et
peut bloquer à tort. C'est un premier filtre, gratuit et prévisible ; la
consigne de génération (ia/prompts.py) reste le second.
"""

import random
import re
import unicodedata

RACINES = (
    "empoisonn",
    "poison",
    "meurtr",
    "assassin",
    "cadavre",
    "sanglant",
    "couteau",
    "poignard",
    "pistolet",
    "bombe",
    "bless",
    "tortur",
    "suicid",
    "drogu",
    "decapit",
    "egorg",
    "etrangl",
    "strangul",
    "massacr",
    "terroris",
    "kidnapp",
    "otage",
)

MOTS = frozenset(
    {
        "tue",
        "tues",
        "tuee",
        "tuees",
        "tuer",
        "tuent",
        "tuant",
        "mort",
        "morts",
        "morte",
        "mortes",
        "meurt",
        "meurent",
        "mourir",
        "sang",
        "arme",
        "armes",
        "viol",
        "viols",
        "violer",
        "violee",
        "pendu",
        "pendus",
        "noye",
        "noyee",
        "noyes",
        "noyade",
        "guerre",
        "fusil",  # mot exact : « fusilli » (les pâtes) doit passer
        "fusils",
    }
)

# Expressions sans violence, écrites sans accents (le thème est normalisé avant).
EXCEPTIONS = (
    "mort de rire",
    "morte de rire",
    "morts de rire",
    "mourir de rire",
    "mort de faim",
    "mourir de faim",
    "sang froid",
    "nature morte",
    "point mort",
    "bombe de bain",
    "bombes de bain",
    "guerre des coussins",
    "guerre de coussins",
    "guerre des polochons",
)

# Idées proposées à la place : des méfaits de vie domestique de chats,
# comme ceux que l'IA choisissait quand elle écartait un thème (≤ 60 caractères).
# Ne pas nommer un outil du faux fournisseur (pelote de laine, plumeau…) : il recopie
# le thème dans le synopsis, et l'enquête serait refusée (D-004).
THEMES_SUGGERES = (
    "Le gâteau d'anniversaire disparu",
    "Qui a renversé le vase de Mamie ?",
    "Le mystère du canapé griffé",
    "Le saumon du dimanche envolé",
    "Le fromage du goûter volé",
    "Les croquettes mélangées au piment",
    "Le bocal du poisson rouge vide",
    "La plante verte grignotée",
    "Le rideau du salon déchiré",
    "Le jambon du pique-nique disparu",
    "La chaussette perdue de Papi",
    "L'herbe à chat cachée du voisin",
)
NB_SUGGESTIONS = 3


def _normaliser(texte: str) -> str:
    """Minuscules, sans accents, ponctuation remplacée par des espaces."""
    sans_accents = unicodedata.normalize("NFKD", texte.casefold())
    sans_accents = "".join(c for c in sans_accents if not unicodedata.combining(c))
    return " ".join(re.findall(r"\w+", sans_accents))


def mot_sombre(theme: str) -> str | None:
    """Renvoie le premier mot violent ou choquant du thème, ou None s'il n'y en a pas."""
    texte = _normaliser(theme)
    for expression in EXCEPTIONS:
        texte = re.sub(rf"\b{expression}\b", " ", texte)
    for mot in texte.split():
        if mot in MOTS or mot.startswith(RACINES):
            return mot
    return None


def suggestions(nombre: int = NB_SUGGESTIONS) -> list[str]:
    """`nombre` idées de thèmes, tirées au hasard et toutes différentes."""
    return random.sample(THEMES_SUGGERES, nombre)
