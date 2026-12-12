"""
ia/services.py — Point d'entrée UNIQUE vers le modèle d'IA (règle IA n°1).

Aucune vue, aucun template, aucun JavaScript n'appelle le modèle
directement : tout passe par `appeler()`, qui
  1. demande la réponse au fournisseur choisi (faux ou OpenRouter) ;
  2. lit le JSON renvoyé et le fait valider ;
  3. enregistre l'appel dans AppelIA, qu'il réussisse ou non (O4).

Si un admin a choisi une erreur dans ModeErreurIA (O5), `appeler()` la
simule sans contacter le modèle : même journal, même message au joueur.
"""

import json
import time
from collections.abc import Callable

from django.conf import settings

from .erreurs import ERREUR_PAR_TYPE, ErreurIA, ReponseInvalide
from .fournisseurs import obtenir_fournisseur
from .models import AppelIA, ModeErreurIA
from .prompts import messages_interrogatoire
from .schemas import SCHEMA_INTERROGATOIRE
from .validation import valider_interrogatoire


def appeler(
    *,
    type_appel: str,
    modele: str,
    messages: list[dict],
    nom_schema: str,
    schema: dict,
    valider: Callable[[dict], dict] | None = None,
    utilisateur=None,
    partie=None,
    fournisseur=None,
) -> tuple[dict, AppelIA]:
    """Fait un appel IA journalisé et renvoie (données validées, AppelIA).

    `valider` reçoit le dict lu dans le JSON et renvoie les données propres,
    ou lève ReponseInvalide. En cas d'échec, l'AppelIA est enregistré avec
    succes=False, puis l'ErreurIA est relancée pour que la vue l'affiche.
    """
    journal = AppelIA(type=type_appel, modele=modele, utilisateur=utilisateur, partie=partie)
    debut = time.monotonic()
    try:
        mode = ModeErreurIA.actuel()
        if mode != ModeErreurIA.Mode.NORMAL:
            # Démo O5 : erreur simulée, aucun appel au modèle, coût nul.
            raise ERREUR_PAR_TYPE[mode](f"Erreur simulée par l'admin (ModeErreurIA = {mode})")
        fournisseur = fournisseur or obtenir_fournisseur()
        reponse = fournisseur.completer(modele, messages, nom_schema, schema)
        journal.modele = reponse.modele
        journal.jetons_entree = reponse.jetons_entree
        journal.jetons_sortie = reponse.jetons_sortie
        journal.cout_usd = reponse.cout_usd

        try:
            donnees = json.loads(reponse.contenu)
        except json.JSONDecodeError as erreur:
            raise ReponseInvalide(f"JSON illisible : {erreur}") from erreur
        if not isinstance(donnees, dict):
            raise ReponseInvalide("Le JSON n'est pas un objet")
        if valider is not None:
            donnees = valider(donnees)
    except ErreurIA as erreur:
        journal.succes = False
        journal.erreur_type = erreur.type_erreur
        journal.erreur_detail = erreur.detail[:2000]
        raise
    else:
        journal.succes = True
        return donnees, journal
    finally:
        # Exécuté dans tous les cas : l'appel est toujours journalisé.
        journal.duree_ms = int((time.monotonic() - debut) * 1000)
        journal.save()


def interroger(
    *, partie, suspect, question: str, stress: int, utilisateur=None, fournisseur=None
) -> tuple[dict, AppelIA]:
    """Interrogatoire v1 (spec §7.2) : prompt → appel → validation → journal.

    Renvoie la réponse validée ({"reponse", "stress", "indices"}) et l'AppelIA.
    N'enregistre rien dans la partie : c'est le rôle de jeu/services.py.
    """
    return appeler(
        type_appel=AppelIA.Type.INTERROGATOIRE,
        modele=settings.IA_MODELE_INTERROGATOIRE,
        messages=messages_interrogatoire(partie, suspect, question, stress),
        nom_schema="interrogatoire",
        schema=SCHEMA_INTERROGATOIRE,
        valider=lambda donnees: valider_interrogatoire(donnees, partie.enquete, stress),
        utilisateur=utilisateur,
        partie=partie,
        fournisseur=fournisseur,
    )
