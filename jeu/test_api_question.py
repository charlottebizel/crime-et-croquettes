"""
jeu/test_api_question.py — POST /api/parties/<pk>/suspects/<id>/question/ (LB-007).

Vérifie le contrat de la spec §5.4 : réponse en cas de succès, et chaque
cas d'erreur (statut HTTP, type, message), avec la garantie qu'une
question refusée n'enregistre RIEN dans la partie (spec §7.5).
Aucun appel réel à l'IA : fournisseur « scripté » ou faux fournisseur.
"""

import json

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from ia import services as ia_services
from ia.erreurs import ErreurFournisseur
from ia.fournisseurs import ReponseIA
from ia.fournisseurs.faux import FauxFournisseur
from ia.models import AppelIA
from jeu.fabriques import creer_enquete, lancer_partie
from jeu.models import EntreeCarnet, EtatSuspect, Message, Partie

pytestmark = pytest.mark.django_db


class FournisseurScripte:
    """Renvoie toujours la même réponse JSON, choisie par le test."""

    def __init__(self, donnees):
        self.contenu = json.dumps(donnees)

    def completer(self, modele, messages, nom_schema, schema):
        return ReponseIA(contenu=self.contenu, modele="scripte", jetons_entree=10)


class FournisseurEnPanne:
    """Imite OpenRouter qui ne répond pas (erreur pas encore classée)."""

    def completer(self, modele, messages, nom_schema, schema):
        raise ErreurFournisseur("connexion refusée par le serveur distant")


def utiliser(monkeypatch, fournisseur):
    """Remplace le fournisseur choisi par IA_FOURNISSEUR, le temps d'un test."""
    monkeypatch.setattr(ia_services, "obtenir_fournisseur", lambda: fournisseur)


@pytest.fixture
def joueur():
    return User.objects.create_user("moustache", "m@example.com", "x")


@pytest.fixture
def partie(joueur):
    return lancer_partie(creer_enquete(coupable_index=1), joueur)


@pytest.fixture
def client_connecte(client, joueur):
    client.force_login(joueur)
    return client


def suspect(partie, nom="Duchesse"):
    return partie.enquete.suspects.get(nom=nom)


def url(partie, suspect_):
    return reverse("api_jeu:question", args=[partie.pk, suspect_.pk])


def poster(client, adresse, corps):
    contenu = corps if isinstance(corps, str) else json.dumps(corps)
    return client.post(adresse, contenu, content_type="application/json")


def rien_enregistre(partie):
    """Aucune trace de la question dans la partie (spec §7.5)."""
    partie.refresh_from_db()
    return (
        partie.questions_posees == 0
        and not Message.objects.filter(partie=partie).exists()
        and not EntreeCarnet.objects.filter(partie=partie).exists()
    )


# --- Succès --------------------------------------------------------------------


def test_question_enregistree_et_renvoyee(client_connecte, partie, monkeypatch):
    duchesse = suspect(partie)
    gros_minou = suspect(partie, "Gros Minou")
    utiliser(
        monkeypatch,
        FournisseurScripte(
            {
                "reponse": "Je dormais, voyons. Mais Gros Minou sentait le poisson.",
                "stress": 35,
                "indices": [
                    {
                        "texte": "Gros Minou sentait le poisson.",
                        "liens": [{"type": "suspect", "id": gros_minou.pk}],
                    }
                ],
            }
        ),
    )

    reponse = poster(client_connecte, url(partie, duchesse), {"question": "  Où étiez-vous ?  "})

    assert reponse.status_code == 200
    donnees = reponse.json()
    question, reponse_suspect = donnees["echange"]
    assert question == {
        "est_suspect": False,
        "texte": "Où étiez-vous ?",  # espaces retirés
        "stress_avant": None,
        "stress_apres": None,
        "a_ajoute_au_carnet": False,
        "auteur": "moustache",
    }
    assert reponse_suspect["est_suspect"] is True
    assert reponse_suspect["stress_avant"] == 20
    assert reponse_suspect["stress_apres"] == 35
    assert reponse_suspect["a_ajoute_au_carnet"] is True
    assert donnees["suspect"]["id"] == duchesse.pk
    assert donnees["suspect"]["stress"] == 35
    assert donnees["suspect"]["interroge"] is True
    [entree] = donnees["nouvelles_entrees"]
    assert entree["type"] == "temoignage"
    assert entree["source"] == "Déposition de Duchesse"
    assert entree["liens"] == "Gros Minou"
    assert entree["est_nouvelle"] is True
    assert entree["avis"] is None
    assert donnees["compteurs"]["questions_posees"] == 1
    assert donnees["compteurs"]["questions_restantes"] == donnees["compteurs"]["questions_max"] - 1

    # En base : 2 messages, le stress, l'entrée du carnet, le compteur, le journal.
    partie.refresh_from_db()
    assert partie.questions_posees == 1
    assert Message.objects.filter(partie=partie).count() == 2
    assert EtatSuspect.objects.get(partie=partie, suspect=duchesse).stress == 35
    assert EntreeCarnet.objects.filter(partie=partie).count() == 1
    assert AppelIA.objects.get().succes is True


def test_faux_fournisseur_par_defaut(client_connecte, partie):
    """Sans rien remplacer : le faux fournisseur (IA_FOURNISSEUR=faux) répond."""
    reponse = poster(client_connecte, url(partie, suspect(partie)), {"question": "Bonjour ?"})
    assert reponse.status_code == 200
    assert reponse.json()["echange"][1]["texte"]


def test_la_reponse_ne_devoile_aucun_secret(client_connecte, partie):
    """Spec §8 : alibi, connaissances, secret et solution ne sortent jamais."""
    texte = poster(client_connecte, url(partie, suspect(partie)), {"question": "Alors ?"}).content
    texte = texte.decode()
    for cle in ("alibi", "connaissances", "secret", "coupable", "solution"):
        assert cle not in texte


# --- Saisie --------------------------------------------------------------------


@pytest.mark.parametrize(
    "corps",
    [{"question": ""}, {"question": "   "}, {}, {"question": 42}, "pas du json", "[1, 2]"],
)
def test_saisie_invalide(client_connecte, partie, corps):
    reponse = poster(client_connecte, url(partie, suspect(partie)), corps)
    assert reponse.status_code == 400
    assert reponse.json()["erreur"]["type"] == "saisie"
    assert rien_enregistre(partie)
    assert not AppelIA.objects.exists()  # aucun appel IA payé pour rien


def test_question_trop_longue(client_connecte, partie):
    reponse = poster(client_connecte, url(partie, suspect(partie)), {"question": "a" * 301})
    assert reponse.status_code == 400
    assert "300" in reponse.json()["erreur"]["message"]
    assert rien_enregistre(partie)


def test_300_caracteres_acceptes(client_connecte, partie):
    reponse = poster(client_connecte, url(partie, suspect(partie)), {"question": "a" * 300})
    assert reponse.status_code == 200


# --- Accès ---------------------------------------------------------------------


def test_non_connecte(client, partie):
    reponse = poster(client, url(partie, suspect(partie)), {"question": "Bonjour ?"})
    assert reponse.status_code == 401
    assert reponse.json()["erreur"]["type"] == "connexion"
    assert rien_enregistre(partie)


def test_partie_d_un_autre_joueur(client, partie):
    intrus = User.objects.create_user("intrus", "i@example.com", "x")
    client.force_login(intrus)
    reponse = poster(client, url(partie, suspect(partie)), {"question": "Bonjour ?"})
    assert reponse.status_code == 404
    assert reponse.json()["erreur"]["type"] == "introuvable"
    assert rien_enregistre(partie)


def test_suspect_d_une_autre_enquete(client_connecte, partie):
    autre = creer_enquete().suspects.first()
    reponse = poster(client_connecte, url(partie, autre), {"question": "Bonjour ?"})
    assert reponse.status_code == 404
    assert rien_enregistre(partie)


def test_get_refuse(client_connecte, partie):
    assert client_connecte.get(url(partie, suspect(partie))).status_code == 405


def test_csrf_obligatoire(partie, joueur):
    """Sans le jeton X-CSRFToken, Django refuse l'écriture (pas de csrf_exempt)."""
    from django.test import Client

    client = Client(enforce_csrf_checks=True)
    client.force_login(joueur)
    reponse = poster(client, url(partie, suspect(partie)), {"question": "Bonjour ?"})
    assert reponse.status_code == 403
    assert rien_enregistre(partie)


def test_demo_en_lecture_seule(client):
    adresse = reverse("api_jeu:question_demo", args=[1])
    reponse = poster(client, adresse, {"question": "Bonjour ?"})
    assert reponse.status_code == 405
    assert reponse.json()["erreur"]["type"] == "demo"


# --- Règles du jeu ---------------------------------------------------------------


def test_quota_atteint_sans_appel_ia(client_connecte, partie, joueur):
    maximum = joueur.profil.palier.questions_par_partie
    Partie.objects.filter(pk=partie.pk).update(questions_posees=maximum)

    reponse = poster(client_connecte, url(partie, suspect(partie)), {"question": "Encore une ?"})

    assert reponse.status_code == 403
    erreur = reponse.json()["erreur"]
    assert erreur["type"] == "quota"
    assert str(maximum) in erreur["message"]
    assert not AppelIA.objects.exists()  # refusé avant de payer l'IA
    partie.refresh_from_db()
    assert partie.questions_posees == maximum


def test_quota_de_l_hote_pas_de_l_invite(client, partie, joueur):
    """Le plafond vient du palier de l'hôte (spec §6.6), même pour un invité."""
    from jeu.models import Participation

    invite = User.objects.create_user("invite", "v@example.com", "x")
    Participation.objects.create(partie=partie, joueur=invite, role=Participation.Role.JOUEUR)
    Partie.objects.filter(pk=partie.pk).update(
        questions_posees=joueur.profil.palier.questions_par_partie
    )
    client.force_login(invite)
    reponse = poster(client, url(partie, suspect(partie)), {"question": "Et moi ?"})
    assert reponse.json()["erreur"]["type"] == "quota"


def test_partie_terminee(client_connecte, partie):
    Partie.objects.filter(pk=partie.pk).update(statut=Partie.Statut.GAGNEE)
    reponse = poster(client_connecte, url(partie, suspect(partie)), {"question": "Bonjour ?"})
    assert reponse.status_code == 403
    assert reponse.json()["erreur"]["type"] == "interdit"
    assert not AppelIA.objects.exists()


# --- Erreurs de l'IA (spec §7.5) ---------------------------------------------------


def test_reponse_ia_invalide(client_connecte, partie, monkeypatch):
    utiliser(monkeypatch, FauxFournisseur(invalide=True))
    reponse = poster(client_connecte, url(partie, suspect(partie)), {"question": "Bonjour ?"})

    assert reponse.status_code == 502
    assert reponse.json() == {
        "erreur": {
            "type": "invalide",
            "message": "Le suspect a marmonné une réponse incompréhensible. "
            "Reformulez votre question.",
        }
    }
    assert rien_enregistre(partie)
    appel = AppelIA.objects.get()  # l'échec reste dans le journal des coûts
    assert appel.succes is False
    assert appel.erreur_type == "invalide"


def test_panne_du_fournisseur(client_connecte, partie, monkeypatch):
    utiliser(monkeypatch, FournisseurEnPanne())
    reponse = poster(client_connecte, url(partie, suspect(partie)), {"question": "Bonjour ?"})

    assert reponse.status_code == 503
    erreur = reponse.json()["erreur"]
    assert erreur["type"] == "panne"
    assert "connexion refusée" not in erreur["message"]  # pas de détail technique
    assert rien_enregistre(partie)
