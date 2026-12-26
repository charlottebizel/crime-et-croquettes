"""
jeu/test_api_accusation.py — Accuser et résultat (spec §4 étape 7, §5.4, §6.8, §6.9 ; D-002).

POST /api/parties/<pk>/accuser/  et les clés `accusation` / `resultat` de GET /api/parties/<pk>/
Règle D-002 : accusation juste → partie gagnée ; fausse → le joueur est
éliminé, la partie est perdue quand tous les joueurs se sont trompés.
Sécurité (spec §8) : la solution ne sort jamais tant que la partie est en cours.
Aucun appel à l'IA.
"""

import json

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from ia.models import AppelIA
from jeu.fabriques import creer_enquete, lancer_partie
from jeu.models import Accusation, Participation, Partie

pytestmark = pytest.mark.django_db


@pytest.fixture
def joueur():
    return User.objects.create_user("moustache", "m@example.com", "x")


@pytest.fixture
def partie(joueur):
    # Fabrique : coupable = suspect n° 1 (index 1), objet n° 0, lieu n° 0.
    return lancer_partie(creer_enquete(), joueur)


@pytest.fixture
def client_connecte(client, joueur):
    client.force_login(joueur)
    return client


@pytest.fixture
def invite(partie):
    invite = User.objects.create_user("pistache", "p@example.com", "x")
    Participation.objects.create(partie=partie, joueur=invite, role=Participation.Role.JOUEUR)
    return invite


def solution(partie):
    e = partie.enquete
    return {"suspect": e.coupable_id, "objet": e.objet_crime_id, "lieu": e.lieu_crime_id}


def fausse(partie):
    """Même objet et même lieu, mais un innocent."""
    innocent = partie.enquete.suspects.exclude(pk=partie.enquete.coupable_id).first()
    return {**solution(partie), "suspect": innocent.pk}


def accuser(client, partie, corps):
    contenu = corps if isinstance(corps, str) else json.dumps(corps)
    return client.post(
        reverse("api_jeu:accuser", args=[partie.pk]), contenu, content_type="application/json"
    )


def etat(client, partie):
    return client.get(reverse("api_jeu:partie", args=[partie.pk])).json()


# --- Accusation juste -------------------------------------------------------------


def test_accusation_juste_gagne_la_partie(client_connecte, partie, joueur):
    reponse = accuser(client_connecte, partie, solution(partie))
    assert reponse.status_code == 200
    donnees = reponse.json()
    assert donnees["correcte"] is True
    assert donnees["statut"] == "gagnee"
    assert donnees["accusation"]["peut_accuser"] is False
    resultat = donnees["resultat"]
    assert resultat["statut"] == "gagnee"
    assert resultat["solution"]["suspect"]["id"] == partie.enquete.coupable_id
    assert resultat["solution"]["objet"] == partie.enquete.objet_crime.nom
    assert resultat["solution"]["lieu"] == partie.enquete.lieu_crime.nom
    assert resultat["trouve_par"] == "moustache"
    partie.refresh_from_db()
    assert partie.statut == Partie.Statut.GAGNEE
    assert partie.terminee_le is not None
    assert Accusation.objects.get(partie=partie, joueur=joueur).correcte is True


def test_le_resultat_liste_les_preuves_et_le_bilan(client_connecte, partie):
    resultat = accuser(client_connecte, partie, solution(partie)).json()["resultat"]
    # Fabrique : les cartes paires pointent vers le coupable, les impaires vers le lieu
    # du crime : les 6 cartes prouvent un élément de la solution.
    assert [p["code"] for p in resultat["preuves"]] == ["A1", "A2", "A3", "A4", "A5", "A6"]
    assert all(p["tiree"] is False for p in resultat["preuves"])
    assert resultat["bilan"] == {"questions_posees": 0, "cartes_tirees": 0, "accusations": 1}
    assert resultat["accusations"][0]["correcte"] is True


def test_accuser_n_appelle_pas_l_ia(client_connecte, partie):
    accuser(client_connecte, partie, solution(partie))
    assert AppelIA.objects.count() == 0


# --- Accusation fausse (D-002) ------------------------------------------------------


def test_seul_joueur_qui_se_trompe_perd_la_partie(client_connecte, partie):
    donnees = accuser(client_connecte, partie, fausse(partie)).json()
    assert donnees["correcte"] is False
    assert donnees["statut"] == "perdue"
    assert donnees["accusation"]["eliminee"] is True
    assert donnees["resultat"]["trouve_par"] is None
    partie.refresh_from_db()
    assert partie.statut == Partie.Statut.PERDUE
    assert partie.terminee_le is not None


def test_a_plusieurs_le_joueur_qui_se_trompe_est_elimine(client_connecte, partie, invite):
    donnees = accuser(client_connecte, partie, fausse(partie)).json()
    assert donnees["correcte"] is False
    assert donnees["statut"] == "en_cours"
    assert donnees["accusation"]["peut_accuser"] is False
    assert donnees["accusation"]["eliminee"] is True
    assert donnees["resultat"] is None  # partie en cours : pas de solution (spec §8)
    # Il ne peut plus accuser…
    reponse = accuser(client_connecte, partie, solution(partie))
    assert reponse.status_code == 403
    assert reponse.json()["erreur"]["type"] == "interdit"


def test_un_coequipier_peut_encore_gagner(client, partie, joueur, invite):
    client.force_login(joueur)
    accuser(client, partie, fausse(partie))
    client.force_login(invite)
    donnees = accuser(client, partie, solution(partie)).json()
    assert donnees["statut"] == "gagnee"
    assert donnees["resultat"]["trouve_par"] == "pistache"
    assert len(donnees["resultat"]["accusations"]) == 2


def test_tous_se_trompent_la_partie_est_perdue(client, partie, joueur, invite):
    client.force_login(joueur)
    accuser(client, partie, fausse(partie))
    client.force_login(invite)
    donnees = accuser(client, partie, fausse(partie)).json()
    assert donnees["statut"] == "perdue"


# --- État de la partie (GET) ------------------------------------------------------


def test_etat_en_cours_sans_solution(client_connecte, partie):
    donnees = etat(client_connecte, partie)
    assert donnees["accusation"]["peut_accuser"] is True
    assert donnees["accusation"]["eliminee"] is False
    assert len(donnees["accusation"]["choix"]["suspects"]) == 5
    assert len(donnees["accusation"]["choix"]["objets"]) == 5
    assert len(donnees["accusation"]["choix"]["lieux"]) == 5
    assert donnees["resultat"] is None


def test_un_joueur_elimine_ne_voit_pas_la_solution(client, partie, joueur, invite):
    client.force_login(joueur)
    accuser(client, partie, fausse(partie))
    donnees = etat(client, partie)
    assert donnees["resultat"] is None
    assert donnees["accusation"]["eliminee"] is True


def test_apres_la_fin_le_resultat_reste_au_rechargement(client, partie, joueur, invite):
    client.force_login(joueur)
    accuser(client, partie, solution(partie))
    client.force_login(invite)  # l'autre joueur recharge sa page
    donnees = etat(client, partie)
    assert donnees["resultat"]["statut"] == "gagnee"
    assert donnees["accusation"]["peut_accuser"] is False


# --- Refus --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "corps",
    [
        {},
        {"suspect": 1, "objet": 1},
        {"suspect": "1", "objet": 1, "lieu": 1},
        {"suspect": True, "objet": 1, "lieu": 1},
        {"suspect": -3, "objet": 1, "lieu": 1},
        "pas du json",
    ],
)
def test_saisie_incomplete_ou_invalide(client_connecte, partie, corps):
    reponse = accuser(client_connecte, partie, corps)
    assert reponse.status_code == 400
    assert reponse.json()["erreur"]["type"] == "saisie"
    assert not Accusation.objects.exists()


def test_element_d_une_autre_enquete(client_connecte, partie, joueur):
    autre = creer_enquete()
    corps = {**solution(partie), "suspect": autre.suspects.first().pk}
    reponse = accuser(client_connecte, partie, corps)
    assert reponse.status_code == 400
    assert reponse.json()["erreur"]["type"] == "saisie"


def test_partie_deja_terminee(client_connecte, partie):
    Partie.objects.filter(pk=partie.pk).update(statut=Partie.Statut.GAGNEE)
    reponse = accuser(client_connecte, partie, solution(partie))
    assert reponse.status_code == 403
    assert reponse.json()["erreur"]["type"] == "interdit"


# --- Sécurité (spec §8) ---------------------------------------------------------


def test_non_connecte(client, partie):
    reponse = accuser(client, partie, solution(partie))
    assert reponse.status_code == 401


def test_partie_d_un_autre_joueur(client, partie):
    client.force_login(User.objects.create_user("intrus", "i@example.com", "x"))
    reponse = accuser(client, partie, solution(partie))
    assert reponse.status_code == 404
    assert "solution" not in reponse.content.decode()
    assert not Accusation.objects.exists()


def test_get_refuse(client_connecte, partie):
    assert client_connecte.get(reverse("api_jeu:accuser", args=[partie.pk])).status_code == 405


def test_demo_en_lecture_seule(client):
    reponse = client.post(
        reverse("api_jeu:accuser_demo"), json.dumps({}), content_type="application/json"
    )
    assert reponse.status_code == 405
