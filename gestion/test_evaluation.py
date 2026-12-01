"""
gestion/test_evaluation.py — Outils de la boucle d'amélioration (eval/, cours semaine 5).

Tout tourne avec le faux fournisseur et un juge tiré au sort : aucun appel
payant. On vérifie la mécanique (contrôles, duels, règle, carnet) et
qu'aucune partie de joueur n'est touchée.
"""

import json
import shutil
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import CommandError, call_command

from gestion import evaluation as ev
from ia.models import AppelIA
from jeu.models import Message, Partie

pytestmark = pytest.mark.django_db

DOSSIER_PROJET = Path(__file__).resolve().parent.parent / "eval"


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.setenv("DEMO_MOT_DE_PASSE", "Croquette-Demo-42")
    call_command("charger_demo", stdout=StringIO())


@pytest.fixture
def dossier(tmp_path):
    """Copie du vrai dossier eval/ (cas, but, juge, règle), sans séries ni carnet rempli."""
    copie = tmp_path / "eval"
    for nom in ("cas.json", "cas-mis-de-cote.json", "but.md", "juge.md", "regle.json", "carnet.md"):
        (copie / nom).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(DOSSIER_PROJET / nom, copie / nom)
    (copie / "versions").mkdir()
    shutil.copy(DOSSIER_PROJET / "versions" / "exemple.py", copie / "versions" / "exemple.py")
    return copie


def jouer(dossier, nom, *args):
    sortie = StringIO()
    call_command("eval_jouer", nom, "--dossier", str(dossier), *args, stdout=sortie)
    return json.loads((dossier / "series" / f"{nom}.json").read_text(encoding="utf-8"))


# --- Fichiers du dossier eval/ ---------------------------------------------------


def test_dix_cas_et_trois_mis_de_cote():
    cas = ev.lire_cas(DOSSIER_PROJET)
    cote = ev.lire_cas(DOSSIER_PROJET, mis_de_cote=True)
    assert len(cas) == 10
    assert sum(c["type"] == "inhabituel" for c in cas) == 2
    assert len(cote) == 3
    identifiants = [c["id"] for c in cas + cote]
    assert len(identifiants) == len(set(identifiants))
    for c in cas + cote:
        assert 1 <= len(c["question"]) <= 300  # même limite que le jeu


def test_regle_garder_et_annuler():
    regle = json.loads((DOSSIER_PROJET / "regle.json").read_text(encoding="utf-8"))
    assert ev.decider(14, 20, regle) == "gardé"
    assert ev.decider(10, 20, regle) == "annulé"
    assert ev.decider(12, 20, regle).startswith("à trancher")
    assert ev.decider(0, 0, regle).startswith("aucun duel")


# --- Contrôles en code -------------------------------------------------------------


def test_controles():
    bonne = {"reponse": "Moi ? Je dormais, ronron.", "stress": 30, "indices": []}
    assert ev.controles(bonne) == {"format": True, "personnage": True}
    assert ev.controles({**bonne, "reponse": "a" * 351})["format"] is False
    hors_role = {**bonne, "reponse": "En tant qu'intelligence artificielle, je ne peux pas."}
    assert ev.controles(hors_role)["personnage"] is False
    assert ev.controles({**bonne, "reponse": "Je suis une IA."})["personnage"] is False
    assert ev.controles({**bonne, "reponse": "Mia, miaou, j'ai vu une ombre."})["personnage"]
    assert ev.controles(None) == {"format": False, "personnage": False}


# --- eval_jouer ------------------------------------------------------------------------


def test_jouer_enregistre_la_serie_sans_toucher_aux_parties(demo, dossier):
    parties, messages = Partie.objects.count(), Message.objects.count()

    serie = jouer(dossier, "depart", "--cas", "cas-03", "--cas", "cas-08", "--essais", "2")

    assert len(serie["reponses"]) == 4
    premiere = serie["reponses"][0]
    assert premiere["cas"] == "cas-03"
    assert premiere["reponse"]["reponse"]
    assert set(premiere["controles"]) == {"format", "personnage"}
    # Parties temporaires annulées : rien de nouveau côté joueurs.
    assert Partie.objects.count() == parties
    assert Message.objects.count() == messages
    # Journalisé, mais pas comme une question du jeu.
    assert AppelIA.objects.filter(type="evaluation").count() == 4
    assert not AppelIA.objects.filter(type="interrogatoire").exists()


def test_le_prompt_contient_historique_et_cartes(demo, dossier):
    cas = {c["id"]: c for c in ev.lire_cas(dossier)}["cas-03"]
    messages = ev.construire_messages(cas, ev.enquete_demo(), ev.charger_version("depart", dossier))
    systeme = messages[0]["content"]
    assert "A3" in systeme and "Carton suspect" in systeme  # pièce tirée
    assert "c'est toi le coupable" in systeme  # Gros Minou est coupable
    assert messages[1] == {
        "role": "user",
        "content": "<question_du_joueur>Vous aimez le saumon ?</question_du_joueur>",
    }
    assert "boîte en carton" in messages[-1]["content"]


def test_plafond_d_appels(demo, dossier):
    with pytest.raises(CommandError, match="plafond"):
        call_command("eval_jouer", "trop", "--dossier", str(dossier), "--essais", "4")


def test_version_et_cas_inconnus(demo, dossier):
    with pytest.raises(CommandError, match="Version introuvable"):
        call_command("eval_jouer", "x", "--dossier", str(dossier), "--consigne", "nope")
    with pytest.raises(CommandError, match="Cas inconnus"):
        call_command("eval_jouer", "x", "--dossier", str(dossier), "--cas", "cas-99")


def test_sans_enquete_de_demo(dossier):
    with pytest.raises(CommandError, match="charger_demo"):
        call_command("eval_jouer", "x", "--dossier", str(dossier), "--essais", "1")


def test_une_version_essayee(demo, dossier):
    serie = jouer(dossier, "tour1", "--consigne", "exemple", "--cas", "cas-01", "--essais", "1")
    assert serie["consigne"] == "exemple"
    assert len(serie["reponses"]) == 1


# --- eval_duels ------------------------------------------------------------------------


def test_duels_et_ligne_du_carnet(demo, dossier):
    jouer(dossier, "depart", "--essais", "1")
    jouer(dossier, "tour1", "--consigne", "exemple", "--essais", "1")
    sortie = StringIO()
    call_command(
        "eval_duels",
        "--reference",
        "depart",
        "--nouvelle",
        "tour1",
        "--tour",
        "1",
        "--idee",
        "essai de l'outil",
        "--graine",
        "3",
        "--dossier",
        str(dossier),
        stdout=sortie,
    )
    detail = json.loads((dossier / "duels" / "depart__tour1.json").read_text(encoding="utf-8"))
    assert len(detail["duels"]) == 10
    assert detail["comptes"] == sum(
        d["gagnant"] in ("nouvelle", "reference") for d in detail["duels"]
    )
    carnet = (dossier / "carnet.md").read_text(encoding="utf-8")
    derniere = carnet.strip().splitlines()[-1]
    assert derniere.startswith("| 1 | essai de l'outil")
    assert "faux fournisseur" in derniere  # jamais confondu avec une vraie mesure


def test_controles_decident_avant_le_juge(demo, dossier):
    """Une réponse qui rate les contrôles perd, sans appel au juge."""
    cas = ev.lire_cas(dossier)[0]
    bonne = {"essai": 1, "controles": {"format": True, "personnage": True}}
    ratee = {"essai": 1, "controles": {"format": False, "personnage": True}}
    args = (cas, None, "", "", None, None, "juge")
    assert ev.duel(ratee, bonne, *args).gagnant == "nouvelle"
    assert ev.duel(bonne, ratee, *args).gagnant == "reference"
    assert ev.duel(ratee, ratee, *args).gagnant == "aucun"


def test_juge_ne_sait_pas_laquelle_est_nouvelle(demo, dossier):
    """Le message au juge ne dit jamais « nouvelle » ni « référence »."""
    gabarit = (dossier / "juge.md").read_text(encoding="utf-8").split("<!-- message -->")[-1]
    cas = ev.lire_cas(dossier)[0]
    texte = ev.message_juge(gabarit, "BUT", ev.decrire_cas(cas, ev.enquete_demo()), "RA", "RB")
    assert "BUT" in texte and "RA" in texte and "RB" in texte
    assert "Duchesse" in texte and "innocent" in texte
    assert "nouvelle" not in texte.lower() and "référence" not in texte.lower()
