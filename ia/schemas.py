"""
ia/schemas.py — Schémas JSON imposés au modèle (spec §7).

Envoyés en `response_format: json_schema` strict : le modèle ne peut
répondre qu'avec un JSON de cette forme. Le mode strict exige que tous
les champs soient « required » et interdit les champs en plus
(additionalProperties: false).

Les limites de longueur et les règles du jeu (stress, identifiants…)
sont vérifiées ensuite en Python, dans ia/validation.py.
"""

SCHEMA_INTERROGATOIRE = {
    "type": "object",
    "properties": {
        "reponse": {"type": "string", "description": "Réplique du suspect, 600 caractères max"},
        "stress": {"type": "integer", "description": "Nouveau stress du suspect, de 0 à 100"},
        "indices": {
            "type": "array",
            "description": "0 à 2 informations utiles pour l'enquête, tirées de la réponse",
            "items": {
                "type": "object",
                "properties": {
                    "texte": {"type": "string", "description": "200 caractères max"},
                    "liens": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "type": {"type": "string", "enum": ["suspect", "objet", "lieu"]},
                                "id": {"type": "integer"},
                            },
                            "required": ["type", "id"],
                            "additionalProperties": False,
                        },
                    },
                },
                "required": ["texte", "liens"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["reponse", "stress", "indices"],
    "additionalProperties": False,
}


def _objet(proprietes: dict) -> dict:
    """Objet JSON strict : tous les champs obligatoires, aucun champ en plus."""
    return {
        "type": "object",
        "properties": proprietes,
        "required": list(proprietes),
        "additionalProperties": False,
    }


def _texte(description: str) -> dict:
    return {"type": "string", "description": description}


COULEUR = _texte("Couleur au format #RRGGBB")
ACCESSOIRES = ["couronne", "serviette", "pelote", "monocle", "bandana", "aucun"]

_ELEMENT = _objet({"nom": _texte("30 caractères max"), "description": _texte("200 caractères max")})

# Génération d'une enquête (spec §7.1). Les comptes exacts (5/5/5/6), les
# longueurs et la cohérence avec la solution imposée sont vérifiés dans
# ia/validation.py : le mode strict ne garantit que la forme.
SCHEMA_GENERATION = _objet(
    {
        "titre": _texte("Titre de l'enquête, 80 caractères max"),
        "synopsis": _texte("Le crime, raconté au joueur, 600 caractères max"),
        "suspects": {
            "type": "array",
            "description": "Exactement 5 chats suspects",
            "items": _objet(
                {
                    "nom": _texte("30 caractères max"),
                    "role": _texte("40 caractères max, ex. « La persane snob »"),
                    "personnalite": _texte("Façon de parler et caractère, 300 caractères max"),
                    "apparence": _objet(
                        {
                            "pelage": COULEUR,
                            "rayures": COULEUR,
                            "rayures_opacite": {
                                "type": "number",
                                "description": "Opacité des rayures, de 0 à 1",
                            },
                            "yeux": COULEUR,
                            "museau": COULEUR,
                            "accessoire": {"type": "string", "enum": ACCESSOIRES},
                        }
                    ),
                    "alibi": _texte("300 caractères max"),
                    "alibi_est_vrai": {"type": "boolean"},
                    "connaissances": _texte("Ce qu'il a vu ou sait, 500 caractères max"),
                    "secret": _texte("Ce qu'il cache, 300 caractères max"),
                    "stress_initial": {"type": "integer", "description": "De 0 à 100"},
                }
            ),
        },
        "objets": {"type": "array", "description": "Exactement 5 objets", "items": _ELEMENT},
        "lieux": {"type": "array", "description": "Exactement 5 lieux", "items": _ELEMENT},
        "cartes": {
            "type": "array",
            "description": "Exactement 6 pièces à conviction, toutes vraies",
            "items": _objet(
                {
                    "titre": _texte("40 caractères max"),
                    "texte": _texte("200 caractères max"),
                    "lien": _objet(
                        {
                            "type": {"type": "string", "enum": ["suspect", "objet", "lieu"]},
                            "index": {"type": "integer", "description": "Position, de 0 à 4"},
                        }
                    ),
                }
            ),
        },
    }
)
