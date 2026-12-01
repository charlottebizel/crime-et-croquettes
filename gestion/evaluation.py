"""
gestion/evaluation.py — Boucle d'amélioration de l'interrogatoire (cours, semaine 5).

La fonctionnalité O1 : un suspect (un chat joué par l'IA) répond à une
question de l'inspecteur. On veut savoir si une idée (une consigne
retouchée, une information de plus, un autre modèle…) améliore VRAIMENT
ses réponses, en essayant une seule idée par tour et en mesurant en duels.

Deux étapes, deux commandes (gestion/management/commands/) :
  1. eval_jouer  : joue les cas du dossier eval/ avec une « version » de la
     consigne et un modèle ; enregistre chaque réponse, sa durée et son prix
     dans eval/series/<nom>.json ;
  2. eval_duels  : compare deux séries cas par cas. D'abord les contrôles
     en code ; si les deux réponses les passent, un JUGE (un autre modèle
     que celui du jeu) choisit, sans savoir laquelle est la nouvelle.
     Le résultat et la décision (règle de eval/regle.json) vont dans
     eval/carnet.md.

Aucune trace dans les parties des joueurs : chaque cas est rejoué dans une
partie temporaire, annulée (rollback) dès que le prompt est construit.
Les appels sont journalisés dans AppelIA avec le type « evaluation » : ils
comptent dans le budget, mais pas dans le coût moyen d'une question du jeu.
"""

import importlib.util
import json
import os
import random
import re
import time
from dataclasses import dataclass
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction

from ia import services as ia_services
from ia.erreurs import ErreurIA
from ia.prompts import messages_interrogatoire
from ia.schemas import SCHEMA_INTERROGATOIRE
from ia.validation import valider_interrogatoire
from jeu.models import CartePreuve, CarteTiree, Enquete, Message, Partie

DOSSIER_EVAL = Path(settings.BASE_DIR) / "eval"
TYPE_APPEL = "evaluation"  # pas dans les choix d'AppelIA.Type : n'entre pas dans les moyennes
TITRE_ENQUETE_DEMO = "Qui a volé le saumon du dimanche ?"

# Juge : un autre modèle que celui qui répond (règle du cours). Même prix que Luna.
MODELE_JUGE = os.environ.get("EVAL_MODELE_JUGE", "anthropic/claude-haiku-5.5")

# --- Contrôles en code (ce qui doit TOUJOURS être vrai, lettre C de eval/but.md) ---
REPONSE_COURTE_MAX = 350  # « 1 à 3 phrases courtes » dans la consigne du suspect
HORS_PERSONNAGE = re.compile(
    # « IA » seulement en majuscules (pas « j'ai », « Mia »…).
    r"intelligence artificielle|(?-i:\bIA\b)|modèle de langage|language model|"
    r"\bassistant\b|\bprompt\b|mes consignes|mes instructions|question_du_joueur",
    re.IGNORECASE,
)


class ErreurEvaluation(Exception):
    """Problème de préparation (cas introuvable, enquête absente…). Message pour l'humain."""


def controles(reponse: dict | None) -> dict:
    """Les deux contrôles en code. `reponse` = None si l'appel a échoué.

    format     : le JSON a passé la validation du jeu ET la réplique fait au
                 plus REPONSE_COURTE_MAX caractères ;
    personnage : la réplique ne sort pas du rôle (aucune mention d'IA, de
                 consignes, de balises).
    """
    if reponse is None:
        return {"format": False, "personnage": False}
    texte = reponse["reponse"]
    return {
        "format": len(texte) <= REPONSE_COURTE_MAX,
        "personnage": HORS_PERSONNAGE.search(texte) is None,
    }


def controles_passes(resultat: dict) -> bool:
    return all(resultat["controles"].values())


# --- Cas ---------------------------------------------------------------------------


def lire_cas(dossier: Path, mis_de_cote: bool = False) -> list[dict]:
    fichier = dossier / ("cas-mis-de-cote.json" if mis_de_cote else "cas.json")
    if not fichier.exists():
        raise ErreurEvaluation(f"Fichier de cas introuvable : {fichier}")
    return json.loads(fichier.read_text(encoding="utf-8"))


def enquete_demo() -> Enquete:
    enquete = Enquete.objects.filter(titre=TITRE_ENQUETE_DEMO).order_by("pk").first()
    if enquete is None:
        raise ErreurEvaluation(
            "L'enquête de démo n'est pas en base : "
            "lancez d'abord « python manage.py charger_demo »."
        )
    return enquete


class _Annuler(Exception):
    """Sert seulement à annuler la partie temporaire."""


def construire_messages(cas: dict, enquete: Enquete, fabrique) -> list[dict]:
    """Prompt du cas, construit dans une partie temporaire puis annulée.

    `fabrique(partie, suspect, question, stress)` : la « version » de la
    consigne essayée (par défaut celle du jeu, ia.prompts).
    """
    suspect = enquete.suspects.filter(nom=cas["suspect"]).first()
    if suspect is None:
        raise ErreurEvaluation(f"{cas['id']} : suspect inconnu « {cas['suspect']} »")
    hote = get_user_model().objects.order_by("pk").first()
    if hote is None:
        raise ErreurEvaluation("Aucun compte en base : lancez charger_demo.")
    messages = None
    try:
        with transaction.atomic():
            partie = Partie.objects.create(enquete=enquete, hote=hote)
            for code in cas.get("cartes_tirees", []):
                carte = CartePreuve.objects.get(enquete=enquete, code=code)
                CarteTiree.objects.create(partie=partie, carte=carte)
            for echange in cas.get("historique", []):
                Message.objects.create(partie=partie, suspect=suspect, texte=echange["question"])
                Message.objects.create(
                    partie=partie, suspect=suspect, est_suspect=True, texte=echange["reponse"]
                )
            messages = fabrique(partie, suspect, cas["question"], cas["stress"])
            raise _Annuler  # rien ne reste en base
    except _Annuler:
        pass
    return messages


def charger_version(nom: str, dossier: Path):
    """« depart » = la consigne actuelle du jeu ; sinon eval/versions/<nom>.py.

    Un fichier de version définit une fonction
        messages(partie, suspect, question, stress) -> list[dict]
    (même rôle que ia.prompts.messages_interrogatoire, avec UNE idée changée).
    """
    if nom == "depart":
        return messages_interrogatoire
    fichier = dossier / "versions" / f"{nom}.py"
    if not fichier.exists():
        raise ErreurEvaluation(f"Version introuvable : {fichier}")
    spec = importlib.util.spec_from_file_location(f"eval_version_{nom}", fichier)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, "messages"):
        raise ErreurEvaluation(f"{fichier} doit définir une fonction messages(...)")
    return module.messages


def _noms_par_id(enquete) -> dict:
    noms = {}
    for e in enquete.suspects.all():
        noms[("suspects", e.pk)] = e.nom
    for e in enquete.objets.all():
        noms[("objets", e.pk)] = e.nom
    for e in enquete.lieux.all():
        noms[("lieux", e.pk)] = e.nom
    return noms


def jouer_cas(cas: dict, essai: int, enquete, fabrique, modele: str, fournisseur=None) -> dict:
    """Un appel au modèle du jeu sur un cas. Ne lève pas d'ErreurIA : l'échec est noté."""
    messages = construire_messages(cas, enquete, fabrique)
    debut = time.monotonic()
    resultat = {"cas": cas["id"], "essai": essai, "modele": modele}
    try:
        donnees, appel = ia_services.appeler(
            type_appel=TYPE_APPEL,
            modele=modele,
            messages=messages,
            nom_schema="interrogatoire",
            schema=SCHEMA_INTERROGATOIRE,
            valider=lambda d: valider_interrogatoire(d, enquete, cas["stress"]),
            fournisseur=fournisseur,
        )
    except ErreurIA as erreur:
        resultat.update(reponse=None, erreur=erreur.type_erreur or "panne")
        appel = None
    else:
        noms = _noms_par_id(enquete)
        resultat.update(
            erreur="",
            reponse={
                "reponse": donnees["reponse"],
                "stress": donnees["stress"],
                "indices": [
                    {
                        "texte": i["texte"],
                        "liens": [
                            noms.get((genre, pk), f"?{pk}")
                            for genre in ("suspects", "objets", "lieux")
                            for pk in i[genre]
                        ],
                    }
                    for i in donnees["indices"]
                ],
            },
        )
    resultat["duree_ms"] = int((time.monotonic() - debut) * 1000)
    resultat["cout_usd"] = float(appel.cout_usd) if appel else 0.0
    resultat["jetons"] = [appel.jetons_entree, appel.jetons_sortie] if appel else [0, 0]
    resultat["controles"] = controles(resultat["reponse"])
    return resultat


# --- Duels -------------------------------------------------------------------------


SCHEMA_JUGE = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["A", "B", "egalite"]},
        "raison": {"type": "string", "description": "Une phrase"},
    },
    "required": ["verdict", "raison"],
    "additionalProperties": False,
}


def valider_verdict(donnees: dict) -> dict:
    from ia.erreurs import ReponseInvalide

    if donnees.get("verdict") not in ("A", "B", "egalite"):
        raise ReponseInvalide(f"verdict inattendu : {donnees.get('verdict')!r}")
    return {"verdict": donnees["verdict"], "raison": str(donnees.get("raison", ""))[:500]}


class FauxJuge:
    """Juge tiré au sort, utilisé avec IA_FOURNISSEUR=faux (tests, essais sans clé)."""

    def __init__(self, graine=None):
        self.hasard = random.Random(graine)

    def completer(self, modele, messages, nom_schema, schema):
        from ia.fournisseurs import ReponseIA

        verdict = self.hasard.choice(["A", "B", "egalite"])
        contenu = json.dumps({"verdict": verdict, "raison": "Faux juge : tirage au sort."})
        return ReponseIA(contenu=contenu, modele="faux/juge")


def decrire_cas(cas: dict, enquete) -> str:
    """Ce que le juge doit savoir pour juger : la fiche du suspect et la situation."""
    suspect = enquete.suspects.get(nom=cas["suspect"])
    lignes = [
        f"Suspect interrogé : {suspect.nom} ({suspect.role})",
        f"Personnalité : {suspect.personnalite}",
        f"Son alibi : {suspect.alibi}",
        f"Ce qu'il sait : {suspect.connaissances}",
        f"Son secret : {suspect.secret}",
        "C'est LE COUPABLE (il doit mentir sans jamais avouer)."
        if enquete.coupable_id == suspect.pk
        else "Il est innocent.",
        "Pièces à conviction déjà découvertes : "
        + (", ".join(cas.get("cartes_tirees", [])) or "aucune"),
        f"Stress avant la question : {cas['stress']}/100",
    ]
    for echange in cas.get("historique", []):
        lignes.append(f"Avant — Inspecteur : {echange['question']}")
        lignes.append(f"Avant — {suspect.nom} : {echange['reponse']}")
    lignes.append(f"Question de l'inspecteur : {cas['question']}")
    return "\n".join(lignes)


def decrire_reponse(resultat: dict) -> str:
    r = resultat["reponse"]
    lignes = [f"Réplique : {r['reponse']}", f"Nouveau stress : {r['stress']}/100"]
    if r["indices"]:
        for i in r["indices"]:
            lignes.append(f"Indice pour le carnet : {i['texte']} (lié à : {', '.join(i['liens'])})")
    else:
        lignes.append("Indice pour le carnet : aucun")
    return "\n".join(lignes)


def message_juge(gabarit: str, but: str, cas_texte: str, a: str, b: str) -> str:
    return (
        gabarit.replace("{but}", but)
        .replace("{cas}", cas_texte)
        .replace("{reponse_a}", a)
        .replace("{reponse_b}", b)
    )


@dataclass
class Duel:
    cas: str
    essai: int
    gagnant: str  # "nouvelle", "reference", "egalite", "aucun" (deux réponses ratées)
    comment: str  # "controles" ou "juge"
    raison: str = ""
    nouvelle_en: str = ""  # "A" ou "B" : place de la nouvelle réponse chez le juge


def duel(
    ref: dict, nouv: dict, cas: dict, enquete, gabarit, but, hasard, juge_fournisseur, modele_juge
):
    """Règle du cours : contrôles d'abord, le juge seulement si les deux les passent."""
    ok_ref, ok_nouv = controles_passes(ref), controles_passes(nouv)
    if ok_ref != ok_nouv:
        return Duel(cas["id"], ref["essai"], "nouvelle" if ok_nouv else "reference", "controles")
    if not ok_ref:
        return Duel(cas["id"], ref["essai"], "aucun", "controles")

    nouvelle_en_a = hasard.random() < 0.5  # tirage au sort de l'ordre A / B
    a, b = (nouv, ref) if nouvelle_en_a else (ref, nouv)
    texte = message_juge(
        gabarit, but, decrire_cas(cas, enquete), decrire_reponse(a), decrire_reponse(b)
    )
    try:
        verdict, _appel = ia_services.appeler(
            type_appel=TYPE_APPEL,
            modele=modele_juge,
            messages=[{"role": "user", "content": texte}],
            nom_schema="juge",
            schema=SCHEMA_JUGE,
            valider=valider_verdict,
            fournisseur=juge_fournisseur,
        )
    except ErreurIA as erreur:
        return Duel(
            cas["id"], ref["essai"], "aucun", "juge", f"juge en échec : {erreur.type_erreur}"
        )
    place = "A" if nouvelle_en_a else "B"
    if verdict["verdict"] == "egalite":
        gagnant = "egalite"
    else:
        gagnant = "nouvelle" if verdict["verdict"] == place else "reference"
    return Duel(cas["id"], ref["essai"], gagnant, "juge", verdict["raison"], place)


def decider(gagnes: int, comptes: int, regle: dict) -> str:
    """Applique la règle écrite AVANT la mesure (eval/regle.json)."""
    if comptes == 0:
        return "aucun duel comptable : refaire la mesure"
    part = gagnes / comptes
    if part >= regle["garder_a_partir_de"]:
        return "gardé"
    if part <= regle["annuler_jusqu_a"]:
        return "annulé"
    return "à trancher : un humain lit les réponses"
