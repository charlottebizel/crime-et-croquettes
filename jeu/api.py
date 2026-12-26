"""
jeu/api.py — API JSON du jeu, lue par l'écran de partie en Vue.

Décision D-001 (docs/decisions/) : Django rend les pages de contenu, Vue rend
les écrans de jeu et dialogue avec le serveur en JSON. Le contrat complet
(adresses, corps des requêtes et des réponses, erreurs) est dans
docs/specification.md §5.4.

Contenu :
  - la partie de démonstration, sans base de données ni IA (jeu/demo.py),
    en lecture seule : ses actions répondent 405 ;
  - les vraies parties, lues en base (jeu/lecture.py), pour leurs joueurs ;
  - écriture, via jeu/services.py : poser une question à un suspect (LB-007),
    donner son avis sur une entrée du carnet, faire tourner une case de la
    fiche, tirer une pièce à conviction (LB-009), accuser (LB-011).

Format d'erreur commun à toute l'API :
    {"erreur": {"type": "<code court>", "message": "<phrase pour le joueur>"}}
Jamais de stack trace : le message est écrit pour être affiché tel quel.
"""

import json

from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from ia.erreurs import ErreurIA

from . import demo, lecture, services
from .models import CaseFiche, EntreeCarnet, Partie, Suspect
from .services import assurer_fiche

# Refus des règles du jeu (services.ErreurJeu) → statut HTTP (spec §5.4).
STATUT_ERREUR_JEU = {"saisie": 400, "interdit": 403, "quota": 403}

# Erreurs de l'IA (spec §7.5) : statut HTTP et message pour le joueur.
# Le détail technique reste dans le journal AppelIA, jamais dans la réponse.
ERREURS_IA = {
    "delai": (503, "Le suspect met trop de temps à répondre. Réessayez dans un instant."),
    "panne": (
        503,
        "Le service d'IA est momentanément indisponible. "
        "Vous pouvez continuer à consulter vos indices et votre fiche.",
    ),
    "credit": (
        402,
        "Le crédit IA du jeu est épuisé. "
        "Les interrogatoires sont suspendus, le reste du jeu fonctionne.",
    ),
    "invalide": (
        502,
        "Le suspect a marmonné une réponse incompréhensible. Reformulez votre question.",
    ),
}


def reponse_erreur(type_erreur: str, message: str, statut: int) -> JsonResponse:
    """Réponse d'erreur au format commun de l'API (spec §5.4)."""
    return JsonResponse({"erreur": {"type": type_erreur, "message": message}}, status=statut)


@require_GET
def partie_demo(request):
    """GET /api/parties/demo/ — état complet de la partie de démo (sans conversations)."""
    return JsonResponse(demo.etat_partie())


@require_GET
def interrogatoire_demo(request, suspect_id: int):
    """GET /api/parties/demo/suspects/<id>/ — un suspect et sa conversation."""
    donnees = demo.interrogatoire(suspect_id)
    if donnees is None:
        return reponse_erreur("introuvable", "Ce suspect ne fait pas partie de l'enquête.", 404)
    return JsonResponse(donnees)


def _partie_du_joueur(request, pk):
    """Renvoie (partie, None) si le joueur connecté y participe, sinon (None, erreur JSON).

    Une partie d'un autre joueur répond 404, comme si elle n'existait pas (spec §8).
    """
    if not request.user.is_authenticated:
        return None, reponse_erreur(
            "connexion", "Votre session a expiré : reconnectez-vous pour reprendre l'enquête.", 401
        )
    partie = (
        Partie.objects.select_related("enquete", "hote__profil__palier")
        # Même participation : le joueur y est ET ne l'a pas retirée de sa liste (LB-015).
        .filter(pk=pk, participations__joueur=request.user, participations__masquee_le__isnull=True)
        .first()
    )
    if partie is None:
        return None, reponse_erreur(
            "introuvable", "Cette enquête n'existe pas ou ne fait pas partie de vos dossiers.", 404
        )
    return partie, None


@require_GET
def partie(request, pk: int):
    """GET /api/parties/<pk>/ — état d'une vraie partie, vu par le joueur connecté."""
    partie, erreur = _partie_du_joueur(request, pk)
    if erreur:
        return erreur
    assurer_fiche(partie, request.user)
    return JsonResponse(lecture.etat_partie(partie, request.user))


@require_GET
def interrogatoire(request, pk: int, suspect_id: int):
    """GET /api/parties/<pk>/suspects/<id>/ — un suspect de la partie et sa conversation."""
    partie, erreur = _partie_du_joueur(request, pk)
    if erreur:
        return erreur
    suspect = Suspect.objects.filter(pk=suspect_id, enquete_id=partie.enquete_id).first()
    if suspect is None:
        return reponse_erreur("introuvable", "Ce suspect ne fait pas partie de l'enquête.", 404)
    return JsonResponse(lecture.interrogatoire(partie, suspect))


def demo_lecture_seule(request, **parametres):
    """Actions de la démo (question, carte…) : refusées, la démo ne s'enregistre pas."""
    return reponse_erreur(
        "demo",
        "La partie de démonstration est en lecture seule : créez un compte pour mener l'enquête.",
        405,
    )


def _lire_corps(request) -> dict | None:
    """Corps JSON de la requête, ou None s'il est illisible ou n'est pas un objet."""
    try:
        corps = json.loads(request.body or b"{}")
    except (ValueError, UnicodeDecodeError):
        return None
    return corps if isinstance(corps, dict) else None


@require_POST
def poser_question(request, pk: int, suspect_id: int):
    """POST /api/parties/<pk>/suspects/<id>/question/ — interroger un suspect (spec §5.4).

    Corps : {"question": "…"} (1 à 300 caractères).
    Réponse : {"echange": [question, réponse], "suspect", "nouvelles_entrees", "compteurs"}.
    En cas d'erreur, rien n'est enregistré dans la partie et le compteur de
    questions ne bouge pas ; l'écran garde la question dans le champ (O5).
    """
    partie, erreur = _partie_du_joueur(request, pk)
    if erreur:
        return erreur
    suspect = Suspect.objects.filter(pk=suspect_id, enquete_id=partie.enquete_id).first()
    if suspect is None:
        return reponse_erreur("introuvable", "Ce suspect ne fait pas partie de l'enquête.", 404)

    corps = _lire_corps(request)
    question = corps.get("question") if corps else None
    if not isinstance(question, str):
        return reponse_erreur("saisie", "Écrivez votre question avant de l'envoyer.", 400)

    try:
        resultat = services.interroger_suspect(partie, suspect, question, request.user)
    except services.ErreurJeu as refus:
        statut = STATUT_ERREUR_JEU.get(refus.type_erreur, 400)
        return reponse_erreur(refus.type_erreur, str(refus), statut)
    except ErreurIA as panne:
        # Les erreurs sont classées par ia/ (délai, panne, crédit, invalide) ;
        # par sécurité, un type inconnu est présenté comme une panne.
        type_erreur = panne.type_erreur if panne.type_erreur in ERREURS_IA else "panne"
        statut, message = ERREURS_IA[type_erreur]
        return reponse_erreur(type_erreur, message, statut)

    # La réponse « a ajouté au carnet » si elle a produit au moins un indice.
    avec_carnet = {resultat.reponse.pk} if resultat.entrees else set()
    return JsonResponse(
        {
            "echange": [
                lecture.message(resultat.question, avec_carnet),
                lecture.message(resultat.reponse, avec_carnet),
            ],
            "suspect": lecture.suspect_dans_partie(partie, suspect),
            "nouvelles_entrees": lecture.nouvelles_entrees(resultat.entrees),
            "compteurs": lecture.compteurs(partie),
        }
    )


def _refus(refus: services.ErreurJeu) -> JsonResponse:
    """Traduit un refus des règles du jeu en réponse JSON (spec §5.4)."""
    return reponse_erreur(
        refus.type_erreur, str(refus), STATUT_ERREUR_JEU.get(refus.type_erreur, 400)
    )


@require_POST
def donner_avis(request, pk: int, entree_id: int):
    """POST /api/parties/<pk>/carnet/<id>/avis/ — avis et note sur une entrée (spec §5.4).

    Corps : {"avis": "fiable"|"douteux"|"faux"|"", "note"?: "…"}.
    Réponse : {"entree": dict entrée §6.4, avec l'avis du joueur connecté}.
    """
    partie, erreur = _partie_du_joueur(request, pk)
    if erreur:
        return erreur
    entree = (
        EntreeCarnet.objects.filter(pk=entree_id, partie=partie)
        .select_related("partie", "carte", "suspect_source")
        .prefetch_related("liens_suspects", "liens_objets", "liens_lieux")
        .first()
    )
    if entree is None:
        return reponse_erreur(
            "introuvable", "Cette entrée n'est pas dans le carnet de l'enquête.", 404
        )

    corps = _lire_corps(request)
    if corps is None or "avis" not in corps:
        return reponse_erreur("saisie", "Choisissez un avis : fiable, douteux ou faux.", 400)
    avis = corps["avis"] if corps["avis"] is not None else ""

    try:
        avis_carnet = services.donner_avis(entree, request.user, avis, corps.get("note"))
    except services.ErreurJeu as refus:
        return _refus(refus)
    return JsonResponse({"entree": lecture.entree(entree, avis_carnet)})


@require_POST
def tourner_case(request, pk: int, case_id: int):
    """POST /api/parties/<pk>/fiche/<id>/ — fait tourner une case de SA fiche (spec §5.4).

    Corps : {} (ignoré). Réponse : {"case": {"id", "nom", "etat"}}.
    La case d'un autre joueur répond 404, comme si elle n'existait pas (spec §8).
    """
    partie, erreur = _partie_du_joueur(request, pk)
    if erreur:
        return erreur
    case = (
        CaseFiche.objects.filter(pk=case_id, partie=partie, joueur=request.user)
        .select_related("partie", "suspect", "objet", "lieu")
        .first()
    )
    if case is None:
        return reponse_erreur("introuvable", "Cette case ne fait pas partie de votre fiche.", 404)

    try:
        case = services.tourner_case(case)
    except services.ErreurJeu as refus:
        return _refus(refus)
    element = case.suspect or case.objet or case.lieu
    return JsonResponse({"case": {"id": case.pk, "nom": element.nom, "etat": case.etat}})


@require_POST
def tirer_carte(request, pk: int):
    """POST /api/parties/<pk>/cartes/tirer/ — tire la prochaine pièce à conviction (spec §5.4).

    Corps : {} (ignoré). Réponse : {"carte": {code, titre, texte, etiquette},
    "entree": dict entrée §6.4, "compteurs": §6.6}. Aucun appel à l'IA (LB-009).
    Refus : partie terminée → 403 « interdit », plus de carte permise → 403 « quota ».
    """
    partie, erreur = _partie_du_joueur(request, pk)
    if erreur:
        return erreur

    try:
        resultat = services.tirer_carte(partie, request.user)
    except services.ErreurJeu as refus:
        return _refus(refus)
    # Une pièce vient d'être tirée : personne n'a encore donné d'avis dessus.
    return JsonResponse(
        {
            "carte": lecture.carte(resultat.carte),
            "entree": lecture.entree(resultat.entree, None),
            "compteurs": lecture.compteurs(partie),
        }
    )


def _identifiant(valeur) -> int | None:
    """Un identifiant envoyé par l'écran : un entier positif, sinon None.

    `True` est un entier pour Python : on le refuse explicitement.
    """
    if isinstance(valeur, bool) or not isinstance(valeur, int) or valeur <= 0:
        return None
    return valeur


@require_POST
def accuser(request, pk: int):
    """POST /api/parties/<pk>/accuser/ — désigner le coupable, l'objet et le lieu (spec §5.4).

    Corps : {"suspect": id, "objet": id, "lieu": id}.
    Réponse : {"correcte": bool, "statut": "gagnee"|"perdue"|"en_cours",
    "accusation": §6.8, "resultat": §6.9 ou null}. La solution n'est dans
    `resultat` que si la partie est finie (spec §8). Aucun appel à l'IA.
    Règle d'une accusation fausse : décision D-002 (joueur éliminé).
    """
    partie, erreur = _partie_du_joueur(request, pk)
    if erreur:
        return erreur

    corps = _lire_corps(request) or {}
    ids = [_identifiant(corps.get(cle)) for cle in ("suspect", "objet", "lieu")]
    if None in ids:
        return reponse_erreur(
            "saisie", "Choisissez un suspect, un objet et un lieu avant d'accuser.", 400
        )

    try:
        faite = services.accuser(partie, request.user, *ids)
    except services.ErreurJeu as refus:
        return _refus(refus)

    partie.refresh_from_db(fields=["statut", "terminee_le"])
    return JsonResponse(
        {
            "correcte": faite.correcte,
            "statut": partie.statut,
            "accusation": lecture.accusation(partie, request.user),
            "resultat": lecture.resultat(partie),
        }
    )
