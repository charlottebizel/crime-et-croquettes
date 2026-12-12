"""
ia/fournisseurs/faux.py — Faux fournisseur (spec §7.6).

Aucun appel réseau, coût 0 : utilisé en local, dans la CI et les tests.
Renvoie des JSON valides prédéfinis, qui changent à chaque appel pour
que l'écran de jeu ait l'air vivant. `FauxFournisseur(invalide=True)`
renvoie volontairement un JSON cassé (pour tester la gestion d'erreur).

Génération d'enquête : une enquête fixe (« Le vase de Mamie »), ajustée à
la solution tirée, lue dans la ligne « SOLUTION IMPOSÉE » du prompt : elle
passe donc toujours la validation (ia/validation.py).
"""

import itertools
import json
import re
from decimal import Decimal

from . import ReponseIA

REPONSES_INTERROGATOIRE = [
    {
        "reponse": "Moi ? Je faisais ma sieste au soleil, comme tout chat respectable.",
        "stress": 25,
        "indices": [],
    },
    {
        "reponse": "J'ai vu une ombre rousse filer vers la cuisine… mais je n'en dirai pas plus.",
        "stress": 40,
        "indices": [{"texte": "Une ombre rousse a filé vers la cuisine.", "liens": []}],
    },
    {
        "reponse": "Miaou ? Ces questions me donnent des poils hérissés, inspecteur.",
        "stress": 55,
        "indices": [],
    },
]

# Un compteur commun : les réponses tournent d'un appel à l'autre.
_suivante = itertools.cycle(range(len(REPONSES_INTERROGATOIRE)))


APPARENCES = [
    ("#F0A04B", "#C7741F", "#9BC53D", "#FBE3C4", "couronne"),
    ("#3B3B3B", "#1E1E1E", "#F2C14E", "#E8D5C4", "monocle"),
    ("#FFFFFF", "#D9D9D9", "#5AA9E6", "#FAD4D8", "serviette"),
    ("#8C6A4F", "#5E4330", "#7BC950", "#E9C9A8", "bandana"),
    ("#B5B5B5", "#7A7A7A", "#E07A5F", "#F4E1D2", "pelote"),
]
NOMS_SUSPECTS = ["Duchesse", "Gros Minou", "Pistache", "Monsieur Félix", "Mistigri"]
NOMS_OBJETS = ["Pelote de laine", "Plumeau", "Boîte en carton", "Ficelle", "Souris en peluche"]
NOMS_LIEUX = ["Salon", "Cuisine", "Bibliothèque", "Rebord de fenêtre", "Jardin"]
SOLUTION = re.compile(r"coupable=(\d) ; objet=(\d) ; lieu=(\d)")


def enquete_generee(coupable: int, objet: int, lieu: int) -> dict:
    """Une enquête valide dont la solution est (coupable, objet, lieu)."""
    suspects = [
        {
            "nom": nom,
            "role": f"Le chat n° {i + 1} de la maison",
            "personnalite": "Parle lentement, s'étire entre deux phrases.",
            "apparence": {
                "pelage": pelage,
                "rayures": rayures,
                "rayures_opacite": 0.8,
                "yeux": yeux,
                "museau": museau,
                "accessoire": accessoire,
            },
            "alibi": "Je dormais sur le radiateur, demandez à la plante verte.",
            "alibi_est_vrai": i != coupable,
            "connaissances": f"J'ai entendu un bruit du côté de : {NOMS_LIEUX[lieu]}.",
            "secret": "J'ai mangé les croquettes du chien.",
            "stress_initial": 20 + 10 * i,
        }
        for i, (nom, (pelage, rayures, yeux, museau, accessoire)) in enumerate(
            zip(NOMS_SUSPECTS, APPARENCES, strict=True)
        )
    ]
    innocent = (coupable + 1) % 5
    liens = [
        ("suspect", innocent),
        ("lieu", (lieu + 1) % 5),
        ("objet", objet),
        ("lieu", lieu),
        ("objet", (objet + 1) % 5),
        ("suspect", coupable),
    ]
    return {
        "titre": "Le vase de Mamie",
        "synopsis": "Le vase préféré de Mamie gît en morceaux. Qui a fait le coup ?",
        "suspects": suspects,
        "objets": [{"nom": nom, "description": "Un objet de la maison."} for nom in NOMS_OBJETS],
        "lieux": [{"nom": nom, "description": "Une pièce de la maison."} for nom in NOMS_LIEUX],
        "cartes": [
            {
                "titre": f"Indice n° {i + 1}",
                "texte": "Une preuve irréfutable, trouvée par la brigade.",
                "lien": {"type": type_, "index": index},
            }
            for i, (type_, index) in enumerate(liens)
        ],
    }


class FauxFournisseur:
    nom = "faux"

    def __init__(self, invalide: bool = False):
        self.invalide = invalide

    def completer(
        self, modele: str, messages: list[dict], nom_schema: str, schema: dict, **options
    ):
        if self.invalide:
            contenu = "{ ceci n'est pas du JSON"
        elif nom_schema == "interrogatoire":
            contenu = json.dumps(REPONSES_INTERROGATOIRE[next(_suivante)], ensure_ascii=False)
        elif nom_schema == "generation":
            solution = SOLUTION.search(messages[-1]["content"])
            indices = [int(x) for x in solution.groups()] if solution else [0, 0, 0]
            contenu = json.dumps(enquete_generee(*indices), ensure_ascii=False)
        else:
            raise NotImplementedError(f"Pas de réponse prédéfinie pour le schéma {nom_schema!r}")

        # Jetons simulés : à peu près 1 jeton pour 4 caractères.
        taille_prompt = sum(len(m["content"]) for m in messages)
        return ReponseIA(
            contenu=contenu,
            modele=f"faux/{modele or 'modele'}",
            jetons_entree=taille_prompt // 4,
            jetons_sortie=len(contenu) // 4,
            cout_usd=Decimal("0"),
        )
