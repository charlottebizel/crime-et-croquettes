"""
jeu/test_api_cartes.py — Tirer une pièce à conviction (spec §4 étape 5, §5.4 ; LB-009).

POST /api/parties/<pk>/cartes/tirer/
Vérifie le contrat JSON, l'ordre des cartes, l'entrée créée dans le carnet,
le plafond du palier de l'hôte, les refus et la sécurité (spec §8).
Aucun appel à l'IA : aucun AppelIA ne doit être créé.
"""

import json

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from ia.models import AppelIA
from jeu.fabriques import creer_enquete, lancer_partie
from jeu.models import CarteTiree, EntreeCarnet, Participation, Partie

pytestmark = pytest.mark.django_db


@pytest.fixture
def joueur():
    return User.objects.create_user("moustache", "m@example.com", "x")


@pytest.fixture
def partie(joueur):
    # Enquête de la fabrique : 6 cartes A1 à A6, dans cet ordre.
    return lancer_partie(creer_enquete(), joueur)


@pytest.fixture
def client_connecte(client, joueur):
    client.force_login(joueur)
    return client


def url_tirer(partie):
    return reverse("api_jeu:cartes_tirer", args=[partie.pk])


def tirer(client, partie):
    return client.post(url_tirer(partie), json.dumps({}), content_type="application/json")


# --- Cas normal -----------------------------------------------------------------


def test_tirer_renvoie_carte_entree_et_compteurs(client_connecte, partie):
    reponse = tirer(client_connecte, partie)
    assert reponse.status_code == 200
    donnees = reponse.json()
    assert set(donnees) == {"carte", "entree", "compteurs"}
    assert set(donnees["carte"]) == {"code", "titre", "texte", "etiquette"}
    assert donnees["carte"]["code"] == "A1"
    assert donnees["entree"]["type"] == "preuve"
    assert donnees["entree"]["source"] == "Pièce n° A1"
    assert donnees["entree"]["est_nouvelle"] is False
    assert donnees["entree"]["avis"] is None
    assert donnees["compteurs"]["cartes_tirees"] == 1
    assert donnees["compteurs"]["cartes_max"] == 6
    assert donnees["compteurs"]["peut_tirer_carte"] is True


def test_la_fiche_appelle_les_objets_outils_du_mefait(client_connecte, partie):
    """Décision D-004 : la fiche affiche « Outils du méfait », pas « Objets »."""
    etat = client_connecte.get(reverse("api_jeu:partie", args=[partie.pk])).json()
    titres = {g["type"]: g["titre"] for g in etat["fiche"]}
    assert titres["objets"] == "Outils du méfait"


def test_le_verrou_ne_porte_que_sur_la_partie(client_connecte, partie, monkeypatch):
    """Régression : erreur 500 en production à chaque tirage (PostgreSQL).

    Le tirage verrouille la partie (select_for_update) et y joint le profil de
    l'hôte par un LEFT OUTER JOIN. PostgreSQL refuse « FOR UPDATE » sur le côté
    nullable d'une jointure externe : le verrou doit viser la partie seule
    (of=("self",)). SQLite ignore le verrou, d'où ce test sur l'appel lui-même.
    """
    from django.db.models.query import QuerySet

    appels = []
    original = QuerySet.select_for_update

    def espion(self, *args, **kwargs):
        appels.append(kwargs.get("of", ()))
        return original(self, *args, **kwargs)

    monkeypatch.setattr(QuerySet, "select_for_update", espion)
    assert tirer(client_connecte, partie).status_code == 200
    assert appels == [("self",)]


def test_les_cartes_sortent_dans_l_ordre(client_connecte, partie):
    codes = [tirer(client_connecte, partie).json()["carte"]["code"] for _ in range(3)]
    assert codes == ["A1", "A2", "A3"]


def test_tirer_enregistre_la_carte_et_l_entree_avec_ses_liens(client_connecte, partie, joueur):
    tirer(client_connecte, partie)
    tirage = CarteTiree.objects.get(partie=partie)
    assert tirage.carte.code == "A1"
    assert tirage.tiree_par == joueur
    entree = EntreeCarnet.objects.get(partie=partie, type=EntreeCarnet.Type.PREUVE)
    assert entree.carte == tirage.carte
    assert entree.texte == tirage.carte.texte
    # A1 pointe vers le coupable (fabrique) : l'entrée porte le même lien.
    assert list(entree.liens_suspects.all()) == [tirage.carte.suspect]
    assert not entree.liens_objets.exists()
    assert not entree.liens_lieux.exists()


def test_tirer_n_appelle_pas_l_ia(client_connecte, partie):
    tirer(client_connecte, partie)
    assert AppelIA.objects.count() == 0


def test_un_invite_tire_dans_le_paquet_commun(client, partie):
    invite = User.objects.create_user("pistache", "p@example.com", "x")
    Participation.objects.create(partie=partie, joueur=invite, role=Participation.Role.JOUEUR)
    CarteTiree.objects.create(
        partie=partie, carte=partie.enquete.cartes.get(code="A1"), tiree_par=partie.hote
    )
    client.force_login(invite)
    reponse = tirer(client, partie)
    assert reponse.status_code == 200
    assert reponse.json()["carte"]["code"] == "A2"
    assert CarteTiree.objects.get(partie=partie, carte__code="A2").tiree_par == invite


# --- Plafond et refus -------------------------------------------------------------


def test_plus_de_carte_apres_la_sixieme(client_connecte, partie):
    for _ in range(6):
        derniere = tirer(client_connecte, partie)
    assert derniere.json()["compteurs"]["peut_tirer_carte"] is False
    reponse = tirer(client_connecte, partie)
    assert reponse.status_code == 403
    assert reponse.json()["erreur"]["type"] == "quota"
    assert CarteTiree.objects.filter(partie=partie).count() == 6


def test_le_plafond_vient_du_palier_de_l_hote(client_connecte, partie, joueur):
    palier = joueur.profil.palier
    palier.cartes_par_partie = 2
    palier.save()
    tirer(client_connecte, partie)
    deuxieme = tirer(client_connecte, partie)
    assert deuxieme.json()["compteurs"]["cartes_max"] == 2
    reponse = tirer(client_connecte, partie)
    assert reponse.status_code == 403
    assert reponse.json()["erreur"]["type"] == "quota"


def test_partie_terminee(client_connecte, partie):
    Partie.objects.filter(pk=partie.pk).update(statut=Partie.Statut.GAGNEE)
    reponse = tirer(client_connecte, partie)
    assert reponse.status_code == 403
    assert reponse.json()["erreur"]["type"] == "interdit"
    assert not CarteTiree.objects.filter(partie=partie).exists()


# --- Sécurité (spec §8) ---------------------------------------------------------


def test_non_connecte(client, partie):
    reponse = tirer(client, partie)
    assert reponse.status_code == 401
    assert reponse.json()["erreur"]["type"] == "connexion"


def test_partie_d_un_autre_joueur(client, partie):
    intrus = User.objects.create_user("intrus", "i@example.com", "x")
    client.force_login(intrus)
    reponse = tirer(client, partie)
    assert reponse.status_code == 404
    assert reponse.json()["erreur"]["type"] == "introuvable"
    assert not CarteTiree.objects.filter(partie=partie).exists()


def test_get_refuse(client_connecte, partie):
    assert client_connecte.get(url_tirer(partie)).status_code == 405


def test_demo_en_lecture_seule(client):
    reponse = client.post(
        reverse("api_jeu:cartes_tirer_demo"), json.dumps({}), content_type="application/json"
    )
    assert reponse.status_code == 405
    assert reponse.json()["erreur"]["type"] == "demo"
