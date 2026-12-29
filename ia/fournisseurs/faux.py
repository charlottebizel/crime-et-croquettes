"""
ia/fournisseurs/faux.py — Faux fournisseur (spec §7.6).

Aucun appel réseau, coût 0 : utilisé en local, dans la CI et les tests.
`FauxFournisseur(invalide=True)` renvoie volontairement un JSON cassé (pour
tester la gestion d'erreur).

Il fait semblant d'être le modèle en lisant UNIQUEMENT les messages qu'il
reçoit, comme le vrai : il ne connaît d'un suspect que sa fiche dans le
prompt (règle IA n° 4). Ses réponses passent toujours la validation
(ia/validation.py). LB-014 : réponses propres à chaque suspect, enquêtes
et cartes moins répétitives.

Interrogatoire : il lit la fiche (nom, alibi, ce que sait le suspect,
secret, « SECRET ABSOLU » s'il est coupable), le stress et la question,
devine de quoi parle la question (alibi, témoignage, accusation, secret,
compliment, autre) et répond avec la fiche. Le coupable n'avoue jamais.
Les réponses ne dépendent que des messages reçus : même entrée, même sortie.

Génération : une enquête ajustée à la solution lue dans la ligne
« SOLUTION IMPOSÉE » du prompt, dont le méfait dépend du thème du joueur.
"""

import json
import re
import zlib
from decimal import Decimal

from . import ReponseIA

# --- Données communes -------------------------------------------------------------
# Noms et apparences inchangés : d'autres tests et fabriques s'en servent.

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
# Article de chaque objet, pour écrire « le plumeau » et pas « la plumeau ».
ARTICLES = {"Plumeau": "le"}
SOLUTION = re.compile(r"coupable=(\d) ; objet=(\d) ; lieu=(\d)")
THEME = re.compile(r"<theme_du_joueur>(.*?)</theme_du_joueur>", re.DOTALL)

# Une fiche par place (0 à 4), dans l'ordre de NOMS_SUSPECTS.
FICHES = [
    {
        "role": "Reine de la maison",
        "personnalite": "Hautaine, parle d'elle à la troisième personne "
        "et méprise les croquettes premier prix.",
        "secret": "Je dors en cachette dans le panier du chien.",
        "couleur": "roux",
        "activite": "faisais ma toilette royale",
    },
    {
        "role": "Gourmand officiel de la cuisine",
        "personnalite": "Bon vivant, toujours affamé, change de sujet "
        "dès qu'on parle de nourriture.",
        "secret": "J'ai caché trois croquettes sous le frigo.",
        "couleur": "noirs",
        "activite": "digérais mon déjeuner au soleil",
    },
    {
        "role": "Chaton curieux et bavard",
        "personnalite": "Hyperactive, répond aux questions par d'autres questions.",
        "secret": "J'ai peur de l'aspirateur, et je le cache à tout le monde.",
        "couleur": "blancs",
        "activite": "chassais une mouche",
    },
    {
        "role": "Ancien chat de gouttière",
        "personnalite": "Bourru, phrases courtes, se méfie de la police.",
        "secret": "Je rends visite en secret au chat des voisins.",
        "couleur": "bruns",
        "activite": "surveillais les pigeons",
    },
    {
        "role": "Chasseuse de pelotes",
        "personnalite": "Rêveuse et distraite, perd souvent le fil de la conversation.",
        "secret": "J'ai griffé le canapé la semaine dernière.",
        "couleur": "gris",
        "activite": "faisais la sieste",
    },
]

# Le méfait dépend du thème tapé par le joueur (mots-clés, sans hasard).
SCENARIOS = [
    {
        "titre": "Le vase de Mamie",
        "mots": ("vase", "mamie", "fleur", "porcelaine", "bibelot"),
        "mefait": "Le vase préféré de Mamie gît en morceaux sur le carrelage.",
        "trace": "porcelaine",
        "restes": "des éclats de porcelaine",
    },
    {
        "titre": "Qui a volé le saumon du dimanche ?",
        "mots": ("saumon", "poisson", "cuisine", "repas", "dîner", "manger", "vol"),
        "mefait": "Le saumon du repas de dimanche a disparu du plat.",
        "trace": "saumon",
        "restes": "une arête de saumon",
    },
    {
        "titre": "L'affaire du canapé lacéré",
        "mots": ("canapé", "griff", "fauteuil", "tissu", "rideau", "nuit"),
        "mefait": "Le canapé neuf a été lacéré pendant la nuit.",
        "trace": "tissu du canapé",
        "restes": "des lambeaux de tissu",
    },
]


def _stable(texte: str) -> int:
    """Un nombre qui dépend du texte seulement (hash() de Python change à chaque lancement)."""
    return zlib.crc32(texte.encode("utf-8"))


def _scenario(theme: str) -> dict:
    """Le méfait qui colle au thème (mots-clés), sinon un choix stable selon le texte."""
    theme = theme.casefold()
    for scenario in SCENARIOS:
        if any(mot in theme for mot in scenario["mots"]):
            return scenario
    return SCENARIOS[_stable(theme) % len(SCENARIOS)]


def _objet(nom: str) -> str:
    """« la pelote de laine », « le plumeau » : l'objet avec son article."""
    return f"{ARTICLES.get(nom, 'la')} {nom.lower()}"


def _couper(texte: str, longueur: int) -> str:
    """Coupe un texte trop long à la fin d'un mot, avec des points de suspension."""
    if len(texte) <= longueur:
        return texte
    return texte[: longueur - 1].rsplit(" ", 1)[0] + "…"


# --- Génération d'une enquête -------------------------------------------------------


def enquete_generee(coupable: int, objet: int, lieu: int, theme: str = "") -> dict:
    """Une enquête valide dont la solution est (coupable, objet, lieu)."""
    scenario = _scenario(theme)
    innocents = [i for i in range(5) if i != coupable]
    autres_lieux = [i for i in range(5) if i != lieu]

    # Ce que sait chaque innocent (par rang) : une petite chose VRAIE. Le premier
    # confirme l'alibi d'un autre innocent ; les trois suivants mènent au lieu,
    # à l'objet et au coupable.
    temoignages = [
        f"J'ai croisé {NOMS_SUSPECTS[innocents[1]]} du côté de "
        f"« {NOMS_LIEUX[autres_lieux[1]]} » : son alibi tient.",
        f"J'ai entendu un grand bruit du côté de « {NOMS_LIEUX[lieu]} ».",
        f"Ce matin, {_objet(NOMS_OBJETS[objet])} n'était plus à sa place.",
        f"J'ai vu filer une silhouette aux poils {FICHES[coupable]['couleur']}.",
    ]

    suspects = []
    for i, (nom, (pelage, rayures, yeux, museau, accessoire)) in enumerate(
        zip(NOMS_SUSPECTS, APPARENCES, strict=True)
    ):
        fiche = FICHES[i]
        if i == coupable:
            # Alibi faux, et un mensonge qui envoie un innocent sur le lieu du méfait.
            alibi = f"Je {fiche['activite']}, du côté de « {NOMS_LIEUX[autres_lieux[0]]} »."
            sait = f"J'ai vu {NOMS_SUSPECTS[innocents[2]]} rôder du côté de « {NOMS_LIEUX[lieu]} »."
        else:
            rang = innocents.index(i)
            # Chaque innocent était ailleurs que sur le lieu du méfait.
            alibi = f"Je {fiche['activite']}, du côté de « {NOMS_LIEUX[autres_lieux[rang]]} »."
            sait = temoignages[rang]
        suspects.append(
            {
                "nom": nom,
                "role": fiche["role"],
                "personnalite": fiche["personnalite"],
                "apparence": {
                    "pelage": pelage,
                    "rayures": rayures,
                    "rayures_opacite": 0.8,
                    "yeux": yeux,
                    "museau": museau,
                    "accessoire": accessoire,
                },
                "alibi": alibi,
                "alibi_est_vrai": i != coupable,
                "connaissances": sait,
                "secret": fiche["secret"],
                "stress_initial": 20 + 10 * i,
            }
        )

    innocent = innocents[0]
    faux_lieu = (lieu + 1) % 5
    faux_objet = (objet + 1) % 5
    # De la moins à la plus révélatrice (consigne du prompt de génération).
    cartes = [
        (
            "Alibi confirmé",
            f"Une photo du voisin montre {NOMS_SUSPECTS[innocent]} "
            "en pleine sieste au moment des faits.",
            ("suspect", innocent),
        ),
        (
            f"Fouille : {NOMS_LIEUX[faux_lieu]}",
            f"La brigade a fouillé « {NOMS_LIEUX[faux_lieu]} » : aucune trace, tout est en ordre.",
            ("lieu", faux_lieu),
        ),
        (
            f"{NOMS_OBJETS[faux_objet]} : hors de cause",
            f"La poussière sur {_objet(NOMS_OBJETS[faux_objet])} est intacte : "
            "personne n'y a touché.",
            ("objet", faux_objet),
        ),
        (
            "La scène du méfait",
            f"On a retrouvé {scenario['restes']} dans « {NOMS_LIEUX[lieu]} ».",
            ("lieu", lieu),
        ),
        (
            f"Traces sur : {NOMS_OBJETS[objet]}",
            f"{_objet(NOMS_OBJETS[objet]).capitalize()} porte des traces de {scenario['trace']}.",
            ("objet", objet),
        ),
        (
            "Des poils suspects",
            f"Des poils {FICHES[coupable]['couleur']} près des traces de {scenario['trace']} : "
            f"ils ressemblent à ceux de {NOMS_SUSPECTS[coupable]}.",
            ("suspect", coupable),
        ),
    ]

    synopsis = f"{scenario['mefait']} Cinq chats étaient à la maison. Qui a fait le coup ?"
    if theme.strip():
        synopsis += f" (Thème choisi : {_couper(theme.strip(), 80)}.)"
    return {
        "titre": scenario["titre"],
        "synopsis": synopsis,
        "suspects": suspects,
        "objets": [{"nom": nom, "description": "Un outil possible."} for nom in NOMS_OBJETS],
        "lieux": [{"nom": nom, "description": "Un coin de la maison."} for nom in NOMS_LIEUX],
        "cartes": [
            {"titre": titre, "texte": texte, "lien": {"type": type_, "index": index}}
            for titre, texte, (type_, index) in cartes
        ],
    }


# --- Interrogatoire -----------------------------------------------------------------

# Tic de langage de chaque suspect connu ; les autres prennent un tic au hasard stable.
TICS = {
    "Duchesse": "Duchesse soupire. ",
    "Gros Minou": "*mâchonne quelque chose* ",
    "Pistache": "Ooh, un inspecteur ! ",
    "Monsieur Félix": "Hmpf. ",
    "Mistigri": "Hein ? Ah, pardon… ",
}
TICS_DIVERS = ["Miaou… ", "*s'étire* ", "Voyons, inspecteur… ", "Ronron… "]

# Mots qui trahissent le sujet de la question, du plus fort au plus faible.
SUJETS = [
    (
        "accusation",
        (
            "coupable",
            "menteur",
            "mens",
            "mentez",
            "avoue",
            "accuse",
            "c'est vous",
            "c'est toi",
            "arrêt",
            "prison",
            "c'est lui",
            "c'est elle",
        ),
    ),
    ("secret", ("secret", "cachez", "caches", "cache quelque")),
    ("alibi", ("où", "alibi", "faisiez", "faisais", "étiez", "étais", "pendant", "heure")),
    (
        "temoin",
        (
            "vu",
            "entendu",
            "remarqué",
            "sais",
            "savez",
            "senti",
            "témoin",
            "quelqu",
            "indice",
            "bruit",
        ),
    ),
    (
        "compliment",
        (
            "merci",
            "gentil",
            "beau",
            "belle",
            "magnifique",
            "croquette",
            "bravo",
            "s'il vous plaît",
            "calme",
            "rassure",
        ),
    ),
]

REPLIQUES_DIVERSES = [
    "Je ne vois pas le rapport avec moi. Demandez-moi plutôt où j'étais.",
    "Question étrange… Vous devriez interroger les autres, ils savent des choses.",
    "Je réfléchis. Non, vraiment, ça ne me dit rien.",
    "Si vous voulez mon avis, cherchez des poils sur la scène du méfait.",
]


def _champ(texte: str, etiquette: str) -> str:
    """La valeur d'une ligne « Étiquette : valeur » de la fiche, ou ''."""
    trouve = re.search(rf"^{re.escape(etiquette)} : (.*)$", texte, re.MULTILINE)
    return trouve.group(1).strip() if trouve else ""


def _elements(texte: str) -> dict[str, list[tuple[int, str]]]:
    """Les éléments listés dans le prompt (« - id 12 : Cuisine »), par type."""
    elements = {"suspect": [], "objet": [], "lieu": []}
    type_courant = None
    for ligne in texte.splitlines():
        entete = {"Suspects :": "suspect", "Outils du méfait :": "objet", "Lieux :": "lieu"}.get(
            ligne.strip()
        )
        if entete:
            type_courant = entete
            continue
        trouve = re.match(r"- id (\d+) : (.+)$", ligne.strip())
        if trouve and type_courant:
            elements[type_courant].append((int(trouve.group(1)), trouve.group(2).strip()))
    return elements


def _sujet(question: str) -> str:
    question = question.casefold()
    for sujet, mots in SUJETS:
        if any(mot in question for mot in mots):
            return sujet
    return "autre"


def reponse_interrogatoire(messages: list[dict]) -> dict:
    """Une réplique de suspect, construite à partir des messages envoyés au modèle."""
    systeme = messages[0]["content"] if messages and messages[0]["role"] == "system" else ""
    derniere = messages[-1]["content"] if messages else ""
    question = re.search(r"<question_du_joueur>(.*?)</question_du_joueur>", derniere, re.DOTALL)
    question = question.group(1).strip() if question else derniere
    stress_lu = re.search(r"Ton stress actuel : (\d+)/100", derniere)
    stress = int(stress_lu.group(1)) if stress_lu else 30
    deja_repondu = sum(1 for m in messages if m["role"] == "assistant")

    nom = _champ(systeme, "Nom") or "Le suspect"
    alibi = _champ(systeme, "Ton alibi") or "Je dormais, comme tout chat respectable."
    sait = _champ(systeme, "Ce que tu sais")
    secret = _champ(systeme, "Ton secret (à cacher, sauf si on te pousse vraiment)")
    secret = "" if secret == "aucun" else secret
    coupable = "SECRET ABSOLU" in systeme
    tic = TICS.get(nom, TICS_DIVERS[_stable(nom) % len(TICS_DIVERS)])

    sujet = _sujet(question)
    indices = []
    if sujet == "alibi":
        if coupable:
            texte, variation = f"Euh… {alibi} Enfin, il me semble. Pourquoi cette question ?", 15
        else:
            texte, variation = f"{alibi} Vous pouvez vérifier.", -5
    elif sujet == "temoin" and sait:
        texte, variation = f"Ce que je sais ? {sait}", 5
        # L'indice est lié aux éléments de l'enquête cités dans ce que sait le suspect.
        liens = [
            {"type": type_, "id": id_}
            for type_, liste in _elements(systeme).items()
            for id_, nom_element in liste
            if nom_element.casefold() in sait.casefold() and nom_element != nom
        ]
        indices = [{"texte": _couper(f"{nom} : {sait}", 200), "liens": liens}]
    elif sujet == "accusation":
        if coupable:
            texte = "Qu… quoi ? Vous n'avez aucune preuve ! *sa queue se gonfle*"
            variation = 30
        else:
            texte, variation = "Moi ? Jamais ! Mon alibi est en béton, demandez aux autres.", 20
        if stress + variation >= 70 and secret:
            # Sous la pression, il lâche son secret… jamais le crime.
            texte += f" Bon, d'accord, j'avoue une chose : {secret[0].lower()}{secret[1:]}"
    elif sujet == "secret":
        if stress >= 50 and secret:
            texte, variation = f"Bon… Puisque vous insistez : {secret}", 10
        else:
            texte, variation = "Un secret ? Moi ? Je suis un livre ouvert.", 10
    elif sujet == "compliment":
        texte, variation = "Ronron… Vous êtes bien aimable, inspecteur.", -15
    else:
        # Une réplique qui change d'une question à l'autre, et d'un suspect à l'autre.
        rang = (_stable(nom) + deja_repondu) % len(REPLIQUES_DIVERSES)
        texte, variation = REPLIQUES_DIVERSES[rang], 0

    return {
        "reponse": _couper(tic + texte, 600),
        "stress": max(0, min(100, stress + variation)),
        "indices": indices,
    }


# --- Le fournisseur -----------------------------------------------------------------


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
            contenu = json.dumps(reponse_interrogatoire(messages), ensure_ascii=False)
        elif nom_schema == "generation":
            demande = messages[-1]["content"]
            solution = SOLUTION.search(demande)
            indices = [int(x) for x in solution.groups()] if solution else [0, 0, 0]
            theme = THEME.search(demande)
            contenu = json.dumps(
                enquete_generee(*indices, theme=theme.group(1) if theme else ""),
                ensure_ascii=False,
            )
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
