"""
jeu/test_api_carnet_fiche.py — Avis sur le carnet et fiche de déduction (spec §5.4).

POST /api/parties/<pk>/carnet/<id>/avis/  et  POST /api/parties/<pk>/fiche/<id>/
Vérifie le contrat JSON, les refus (saisie, partie terminée) et surtout la
sécurité (spec §8) : un joueur ne touche qu'aux données de SES parties, et
la fiche est personnelle. Aucun appel à l'IA.
"""

import json

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from jeu.fabriques import creer_enquete, lancer_partie
from jeu.models import AvisCarnet, CaseFiche, EntreeCarnet, Participation, Partie
from jeu.services import assurer_fiche

pytestmark = pytest.mark.django_db


@pytest.fixture
def joueur():
    return User.objects.create_user("moustache", "m@example.com", "x")


@pytest.fixture
def partie(joueur):
    partie = lancer_partie(creer_enquete(), joueur)
    assurer_fiche(partie, joueur)
    return partie


@pytest.fixture
def entree(partie):
    suspect = partie.enquete.suspects.first()
    entree = EntreeCarnet.objects.create(
        partie=partie,
        type=EntreeCarnet.Type.TEMOIGNAGE,
        suspect_source=suspect,
        texte="J'ai vu une queue rousse près de l'aquarium.",
    )
    entree.liens_suspects.add(suspect)
    return entree


@pytest.fixture
def client_connecte(client, joueur):
    client.force_login(joueur)
    return client


def poster(client, adresse, corps=None):
    contenu = corps if isinstance(corps, str) else json.dumps(corps or {})
    return client.post(adresse, contenu, content_type="application/json")


def url_avis(partie, entree):
    return reverse("api_jeu:avis", args=[partie.pk, entree.pk])


def url_case(partie, case):
    return reverse("api_jeu:fiche", args=[partie.pk, case.pk])


def ma_case(partie, joueur):
    return CaseFiche.objects.filter(partie=partie, joueur=joueur).first()


# --- Avis sur le carnet -------------------------------------------------------


def test_avis_enregistre_et_renvoie_l_entree(client_connecte, partie, entree, joueur):
    reponse = poster(
        client_connecte, url_avis(partie, entree), {"avis": "douteux", "note": " Il ment "}
    )
    assert reponse.status_code == 200
    donnees = reponse.json()["entree"]
    assert donnees["id"] == entree.pk
    assert donnees["avis"] == "douteux"
    assert donnees["note"] == "Il ment"
    assert donnees["est_nouvelle"] is False
    avis = AvisCarnet.objects.get(entree=entree, joueur=joueur)
    assert (avis.avis, avis.note) == ("douteux", "Il ment")


def test_changer_d_avis_garde_la_note_et_une_seule_ligne(client_connecte, partie, entree):
    poster(client_connecte, url_avis(partie, entree), {"avis": "fiable", "note": "Sûr"})
    reponse = poster(client_connecte, url_avis(partie, entree), {"avis": "faux"})
    assert reponse.json()["entree"]["note"] == "Sûr"
    assert AvisCarnet.objects.filter(entree=entree).count() == 1


def test_retirer_son_avis(client_connecte, partie, entree):
    poster(client_connecte, url_avis(partie, entree), {"avis": "fiable"})
    reponse = poster(client_connecte, url_avis(partie, entree), {"avis": ""})
    assert reponse.status_code == 200
    assert reponse.json()["entree"]["avis"] is None
    assert reponse.json()["entree"]["est_nouvelle"] is True


@pytest.mark.parametrize(
    "corps",
    [{}, {"avis": "peut-etre"}, {"avis": ["fiable"]}, {"avis": "fiable", "note": "x" * 201}, "[]"],
)
def test_avis_saisie_invalide(client_connecte, partie, entree, corps):
    reponse = poster(client_connecte, url_avis(partie, entree), corps)
    assert reponse.status_code == 400
    assert reponse.json()["erreur"]["type"] == "saisie"
    assert not AvisCarnet.objects.exists()


def test_avis_sur_une_partie_terminee(client_connecte, partie, entree):
    Partie.objects.filter(pk=partie.pk).update(statut=Partie.Statut.GAGNEE)
    reponse = poster(client_connecte, url_avis(partie, entree), {"avis": "fiable"})
    assert reponse.status_code == 403
    assert reponse.json()["erreur"]["type"] == "interdit"


def test_avis_est_personnel(client, partie, entree, joueur):
    """Deux joueurs de la même partie ont chacun leur avis (spec §3.4)."""
    autre = User.objects.create_user("griffe", "g@example.com", "x")
    Participation.objects.create(partie=partie, joueur=autre)
    client.force_login(joueur)
    poster(client, url_avis(partie, entree), {"avis": "fiable"})
    client.force_login(autre)
    reponse = poster(client, url_avis(partie, entree), {"avis": "faux"})
    assert reponse.json()["entree"]["avis"] == "faux"
    assert AvisCarnet.objects.get(joueur=joueur).avis == "fiable"


# --- Fiche de déduction -------------------------------------------------------


def test_case_tourne_inconnu_barre_valide_inconnu(client_connecte, partie, joueur):
    case = ma_case(partie, joueur)
    etats = [
        poster(client_connecte, url_case(partie, case)).json()["case"]["etat"] for _ in range(3)
    ]
    assert etats == ["barre", "valide", "inconnu"]
    element = case.suspect or case.objet or case.lieu
    reponse = poster(client_connecte, url_case(partie, case)).json()["case"]
    assert reponse == {"id": case.pk, "nom": element.nom, "etat": "barre"}


def test_case_sur_une_partie_terminee(client_connecte, partie, joueur):
    case = ma_case(partie, joueur)
    Partie.objects.filter(pk=partie.pk).update(statut=Partie.Statut.PERDUE)
    reponse = poster(client_connecte, url_case(partie, case))
    assert reponse.status_code == 403
    case.refresh_from_db()
    assert case.etat == "inconnu"


def test_la_case_d_un_autre_joueur_de_la_partie_est_introuvable(client, partie, joueur):
    """La fiche est personnelle : même dans la même partie, on ne touche pas celle d'un autre."""
    autre = User.objects.create_user("griffe", "g@example.com", "x")
    Participation.objects.create(partie=partie, joueur=autre)
    client.force_login(autre)
    case = ma_case(partie, joueur)
    reponse = poster(client, url_case(partie, case))
    assert reponse.status_code == 404
    case.refresh_from_db()
    assert case.etat == "inconnu"


# --- Sécurité commune ---------------------------------------------------------


def test_non_connecte(client, partie, entree, joueur):
    assert poster(client, url_avis(partie, entree), {"avis": "fiable"}).status_code == 401
    assert poster(client, url_case(partie, ma_case(partie, joueur))).status_code == 401


def test_partie_d_un_autre_joueur_introuvable(client, partie, entree, joueur):
    intrus = User.objects.create_user("intrus", "i@example.com", "x")
    client.force_login(intrus)
    assert poster(client, url_avis(partie, entree), {"avis": "fiable"}).status_code == 404
    assert poster(client, url_case(partie, ma_case(partie, joueur))).status_code == 404
    assert not AvisCarnet.objects.exists()


def test_element_d_une_autre_partie_introuvable(client_connecte, partie, joueur):
    """Une entrée ou une case existante, mais d'une autre partie du même joueur : 404."""
    autre_partie = lancer_partie(creer_enquete(), joueur)
    assurer_fiche(autre_partie, joueur)
    entree_ailleurs = EntreeCarnet.objects.create(
        partie=autre_partie, type=EntreeCarnet.Type.TEMOIGNAGE, texte="Ailleurs"
    )
    case_ailleurs = ma_case(autre_partie, joueur)
    reponse = poster(client_connecte, url_avis(partie, entree_ailleurs), {"avis": "faux"})
    assert reponse.status_code == 404
    assert poster(client_connecte, url_case(partie, case_ailleurs)).status_code == 404


def test_get_refuse(client_connecte, partie, entree):
    assert client_connecte.get(url_avis(partie, entree)).status_code == 405


def test_demo_en_lecture_seule(client):
    for adresse in (
        reverse("api_jeu:avis_demo", args=[1]),
        reverse("api_jeu:fiche_demo", args=[1]),
    ):
        reponse = poster(client, adresse, {"avis": "fiable"})
        assert reponse.status_code == 405
        assert reponse.json()["erreur"]["type"] == "demo"
