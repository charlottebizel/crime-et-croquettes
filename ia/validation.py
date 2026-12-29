"""
ia/validation.py — Vérification des réponses du modèle (spec §7.3).

On ne fait jamais confiance au modèle : même avec un schéma strict, il peut
renvoyer un stress à 250, un identifiant d'une autre enquête, un texte trop
long… Une réponse refusée lève ReponseInvalide (erreur `invalide`) : elle
est journalisée dans AppelIA et rien n'est enregistré dans la partie.

Deux validations : valider_interrogatoire (une réplique de suspect) et
valider_generation (une enquête complète, en bas du fichier).
"""

import re

from .erreurs import ReponseInvalide

REPONSE_MAX = 600
INDICE_MAX = 200
INDICES_MAX = 2
VARIATION_STRESS_MAX = 40


def _entier(valeur) -> bool:
    # bool est une sous-classe de int en Python : True ne doit pas passer pour 1.
    return isinstance(valeur, int) and not isinstance(valeur, bool)


def valider_interrogatoire(donnees: dict, enquete, stress_actuel: int) -> dict:
    """Renvoie une réponse propre ou lève ReponseInvalide.

    Résultat : {"reponse": str, "stress": int, "indices": [
        {"texte": str, "suspects": [ids], "objets": [ids], "lieux": [ids]}]}
    """
    reponse = donnees.get("reponse")
    if not isinstance(reponse, str) or not reponse.strip():
        raise ReponseInvalide("reponse vide ou absente")
    if len(reponse) > REPONSE_MAX:
        raise ReponseInvalide(f"reponse trop longue ({len(reponse)} > {REPONSE_MAX})")

    stress = donnees.get("stress")
    if not _entier(stress) or not 0 <= stress <= 100:
        raise ReponseInvalide(f"stress invalide : {stress!r}")
    # Variation bornée à 40 points (on corrige au lieu de refuser).
    stress = max(
        stress_actuel - VARIATION_STRESS_MAX, min(stress, stress_actuel + VARIATION_STRESS_MAX)
    )

    indices = donnees.get("indices")
    if not isinstance(indices, list):
        raise ReponseInvalide("indices n'est pas une liste")
    if len(indices) > INDICES_MAX:
        raise ReponseInvalide(f"trop d'indices ({len(indices)} > {INDICES_MAX})")

    # Identifiants autorisés : uniquement ceux de CETTE enquête, par type.
    autorises = {
        "suspect": set(enquete.suspects.values_list("pk", flat=True)),
        "objet": set(enquete.objets.values_list("pk", flat=True)),
        "lieu": set(enquete.lieux.values_list("pk", flat=True)),
    }

    indices_propres = []
    for indice in indices:
        if not isinstance(indice, dict):
            raise ReponseInvalide("indice mal formé")
        texte = indice.get("texte")
        if not isinstance(texte, str) or not texte.strip():
            raise ReponseInvalide("texte d'indice vide")
        if len(texte) > INDICE_MAX:
            raise ReponseInvalide(f"indice trop long ({len(texte)} > {INDICE_MAX})")
        liens = indice.get("liens")
        if not isinstance(liens, list):
            raise ReponseInvalide("liens n'est pas une liste")

        ids = {"suspect": [], "objet": [], "lieu": []}
        for lien in liens:
            if not isinstance(lien, dict):
                raise ReponseInvalide("lien mal formé")
            type_lien, id_lien = lien.get("type"), lien.get("id")
            if type_lien not in autorises:
                raise ReponseInvalide(f"type de lien inconnu : {type_lien!r}")
            if not _entier(id_lien) or id_lien not in autorises[type_lien]:
                raise ReponseInvalide(f"{type_lien} {id_lien!r} absent de cette enquête")
            if id_lien not in ids[type_lien]:
                ids[type_lien].append(id_lien)

        indices_propres.append(
            {
                "texte": texte.strip(),
                "suspects": ids["suspect"],
                "objets": ids["objet"],
                "lieux": ids["lieu"],
            }
        )

    return {"reponse": reponse.strip(), "stress": stress, "indices": indices_propres}


# --- Génération d'une enquête (spec §7.3) --------------------------------------

NB_ELEMENTS = 5  # suspects, objets, lieux
NB_CARTES = 6
COULEUR_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
ACCESSOIRES = {"couronne", "serviette", "pelote", "monocle", "bandana", "aucun"}
TYPES_LIEN = ("suspect", "objet", "lieu")

# Longueurs maximales, alignées sur les modèles (jeu/models.py) et la spec §7.1.
LONGUEURS = {
    "titre": 80,
    "synopsis": 600,
    "nom": 30,
    "role": 40,
    "personnalite": 300,
    "alibi": 300,
    "connaissances": 500,
    "secret": 300,
    "description": 200,
    "titre_carte": 40,
    "texte_carte": 200,
}


def _texte(valeur, cle: str, ou: str, vide_permis: bool = False) -> str:
    """Un texte propre (espaces retirés), non vide sauf permission, de longueur bornée."""
    if not isinstance(valeur, str):
        raise ReponseInvalide(f"{ou} : texte attendu")
    valeur = valeur.strip()
    if not valeur and not vide_permis:
        raise ReponseInvalide(f"{ou} : texte vide")
    if len(valeur) > LONGUEURS[cle]:
        raise ReponseInvalide(f"{ou} trop long ({len(valeur)} > {LONGUEURS[cle]})")
    return valeur


def _liste(donnees: dict, cle: str, nombre: int) -> list:
    valeur = donnees.get(cle)
    if not isinstance(valeur, list) or len(valeur) != nombre:
        compte = len(valeur) if isinstance(valeur, list) else "aucun"
        raise ReponseInvalide(f"{cle} : {nombre} éléments attendus, reçu {compte}")
    for element in valeur:
        if not isinstance(element, dict):
            raise ReponseInvalide(f"{cle} : élément mal formé")
    return valeur


def _noms_uniques(elements: list[dict], cle: str) -> None:
    noms = [e["nom"].casefold() for e in elements]
    if len(set(noms)) != len(noms):
        raise ReponseInvalide(f"{cle} : deux noms identiques")


def _apparence(apparence, ou: str) -> dict:
    if not isinstance(apparence, dict):
        raise ReponseInvalide(f"{ou} : apparence absente")
    propre = {}
    for cle in ("pelage", "rayures", "yeux", "museau"):
        couleur = apparence.get(cle)
        if not isinstance(couleur, str) or not COULEUR_HEX.match(couleur):
            raise ReponseInvalide(f"{ou} : couleur {cle} invalide ({couleur!r})")
        propre[cle] = couleur.upper()
    opacite = apparence.get("rayures_opacite")
    if isinstance(opacite, bool) or not isinstance(opacite, int | float) or not 0 <= opacite <= 1:
        raise ReponseInvalide(f"{ou} : rayures_opacite invalide ({opacite!r})")
    propre["rayures_opacite"] = opacite
    if apparence.get("accessoire") not in ACCESSOIRES:
        raise ReponseInvalide(f"{ou} : accessoire inconnu ({apparence.get('accessoire')!r})")
    propre["accessoire"] = apparence["accessoire"]
    return propre


def _suspect(brut: dict, numero: int) -> dict:
    ou = f"suspect {numero}"
    stress = brut.get("stress_initial")
    if not _entier(stress) or not 0 <= stress <= 100:
        raise ReponseInvalide(f"{ou} : stress_initial invalide ({stress!r})")
    if not isinstance(brut.get("alibi_est_vrai"), bool):
        raise ReponseInvalide(f"{ou} : alibi_est_vrai doit être vrai ou faux")
    return {
        "nom": _texte(brut.get("nom"), "nom", f"{ou} nom"),
        "role": _texte(brut.get("role"), "role", f"{ou} rôle"),
        "personnalite": _texte(brut.get("personnalite"), "personnalite", f"{ou} personnalité"),
        "apparence": _apparence(brut.get("apparence"), ou),
        "alibi": _texte(brut.get("alibi"), "alibi", f"{ou} alibi"),
        "alibi_est_vrai": brut["alibi_est_vrai"],
        "connaissances": _texte(brut.get("connaissances"), "connaissances", f"{ou} connaissances"),
        "secret": _texte(brut.get("secret"), "secret", f"{ou} secret", vide_permis=True),
        "stress_initial": stress,
    }


def _element(brut: dict, ou: str) -> dict:
    return {
        "nom": _texte(brut.get("nom"), "nom", f"{ou} nom"),
        "description": _texte(
            brut.get("description"), "description", f"{ou} description", vide_permis=True
        ),
    }


def _carte(brut: dict, numero: int) -> dict:
    ou = f"carte {numero}"
    lien = brut.get("lien")
    if not isinstance(lien, dict):
        raise ReponseInvalide(f"{ou} : lien absent")
    type_lien, index = lien.get("type"), lien.get("index")
    if type_lien not in TYPES_LIEN:
        raise ReponseInvalide(f"{ou} : type de lien inconnu ({type_lien!r})")
    if not _entier(index) or not 0 <= index < NB_ELEMENTS:
        raise ReponseInvalide(f"{ou} : index hors limites ({index!r})")
    return {
        "titre": _texte(brut.get("titre"), "titre_carte", f"{ou} titre"),
        "texte": _texte(brut.get("texte"), "texte_carte", f"{ou} texte"),
        "type": type_lien,
        "index": index,
    }


def _outils_non_reveles(titre: str, synopsis: str, objets: list[dict]) -> None:
    """Le titre et le synopsis ne nomment aucun des 5 outils du méfait (décision D-004).

    Sinon le texte d'introduction donne déjà une partie de la solution (« Qui a
    volé le saumon ? » avec le saumon parmi les objets). On cherche le nom
    entier, sans tenir compte des majuscules, et seulement en mot complet :
    « Os » ne doit pas être trouvé dans « osé ».
    """
    texte = f"{titre} {synopsis}".casefold()
    for objet in objets:
        motif = r"(?<!\w)" + re.escape(objet["nom"].casefold()) + r"(?!\w)"
        if re.search(motif, texte):
            raise ReponseInvalide(f"le synopsis nomme un outil du méfait ({objet['nom']!r})")


def valider_generation(donnees: dict, coupable: int, objet: int, lieu: int) -> dict:
    """Renvoie une enquête propre ou lève ReponseInvalide.

    `coupable`, `objet`, `lieu` : la solution tirée par le code (index 0 à 4).
    Règles (spec §7.3) : comptes exacts 5/5/5/6, longueurs, couleurs #RRGGBB,
    accessoire connu, noms uniques par liste, coupable avec un alibi faux,
    aucun outil du méfait nommé dans le titre ou le synopsis (D-004),
    index de cartes valides, et au moins une carte vers CHAQUE élément de la
    solution (règle stricte : l'enquête doit pouvoir se résoudre).
    """
    titre = _texte(donnees.get("titre"), "titre", "titre")
    synopsis = _texte(donnees.get("synopsis"), "synopsis", "synopsis")

    suspects = [_suspect(s, i + 1) for i, s in enumerate(_liste(donnees, "suspects", NB_ELEMENTS))]
    objets = [
        _element(o, f"objet {i + 1}") for i, o in enumerate(_liste(donnees, "objets", NB_ELEMENTS))
    ]
    lieux = [
        _element(lieu_, f"lieu {i + 1}")
        for i, lieu_ in enumerate(_liste(donnees, "lieux", NB_ELEMENTS))
    ]
    cartes = [_carte(c, i + 1) for i, c in enumerate(_liste(donnees, "cartes", NB_CARTES))]

    _noms_uniques(suspects, "suspects")
    _noms_uniques(objets, "objets")
    _noms_uniques(lieux, "lieux")

    if suspects[coupable]["alibi_est_vrai"]:
        raise ReponseInvalide("le coupable a un alibi vrai")

    _outils_non_reveles(titre, synopsis, objets)

    pointees = {(c["type"], c["index"]) for c in cartes}
    for solution in (("suspect", coupable), ("objet", objet), ("lieu", lieu)):
        if solution not in pointees:
            raise ReponseInvalide(f"aucune carte ne pointe vers la solution {solution}")

    return {
        "titre": titre,
        "synopsis": synopsis,
        "suspects": suspects,
        "objets": objets,
        "lieux": lieux,
        "cartes": cartes,
    }
