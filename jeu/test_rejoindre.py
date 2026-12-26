"""
jeu/test_rejoindre.py — Rejoindre une partie avec son code (spec §4 étape 3, §5.2 ; LB-012).

POST /parties/rejoindre/ (champ `code`) et le formulaire sur « Mes parties ».
Vérifie : la participation et les 15 cases de fiche du nouveau joueur, la
saisie tolérante du code, les refus (code inconnu, partie terminée ou
complète), l'absence de doublon, la saisie conservée en cas d'erreur.
"""

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from jeu.fabriques import creer_enquete, lancer_partie
from jeu.models import CaseFiche, Participation, Partie
from jeu.services import JOUEURS_MAX

pytestmark = pytest.mark.django_db

URL = "/parties/rejoindre/"


@pytest.fixture
def hote():
    return User.objects.create_user("moustache", "m@example.com", "x")


@pytest.fixture
def partie(hote):
    partie = lancer_partie(creer_enquete(), hote)
    Partie.objects.filter(pk=partie.pk).update(code_invitation="SAUMON42")
    partie.refresh_from_db()
    return partie


@pytest.fixture
def invite(client):
    invite = User.objects.create_user("pistache", "p@example.com", "x")
    client.force_login(invite)
    return invite


def rejoindre(client, code):
    return client.post(URL, {"code": code})


# --- Cas normal -----------------------------------------------------------------


def test_l_adresse_est_celle_de_la_spec():
    assert reverse("jeu:rejoindre") == URL


def test_rejoindre_ajoute_le_joueur_et_sa_fiche(client, partie, invite):
    reponse = rejoindre(client, "SAUMON42")
    assert reponse.status_code == 302
    assert reponse.url == reverse("jeu:partie", args=[partie.pk])
    participation = Participation.objects.get(partie=partie, joueur=invite)
    assert participation.role == Participation.Role.JOUEUR
    assert CaseFiche.objects.filter(partie=partie, joueur=invite).count() == 15


def test_le_joueur_voit_ensuite_la_partie(client, partie, invite):
    rejoindre(client, "SAUMON42")
    assert client.get(reverse("jeu:partie", args=[partie.pk])).status_code == 200
    assert client.get(reverse("api_jeu:partie", args=[partie.pk])).status_code == 200


def test_message_de_bienvenue(client, partie, invite):
    reponse = rejoindre(client, "SAUMON42")
    contenu = client.get(reponse.url).content.decode()
    assert "Vous avez rejoint l&#x27;enquête de moustache" in contenu


@pytest.mark.parametrize("saisie", ["saumon42", " SAUM ON-42 ", "Saumon-42"])
def test_saisie_tolerante(client, partie, invite, saisie):
    assert rejoindre(client, saisie).status_code == 302
    assert Participation.objects.filter(partie=partie, joueur=invite).exists()


def test_deja_inscrit_pas_de_doublon(client, partie, invite):
    rejoindre(client, "SAUMON42")
    reponse = rejoindre(client, "SAUMON42")
    assert reponse.status_code == 302
    assert Participation.objects.filter(partie=partie, joueur=invite).count() == 1
    assert CaseFiche.objects.filter(partie=partie, joueur=invite).count() == 15


def test_l_hote_qui_tape_son_code_reste_hote(client, partie, hote):
    client.force_login(hote)
    assert rejoindre(client, "SAUMON42").status_code == 302
    assert Participation.objects.get(partie=partie, joueur=hote).role == Participation.Role.HOTE


# --- Refus : « Mes parties » revient avec le message et la saisie -----------------


def test_code_inconnu(client, partie, invite):
    reponse = rejoindre(client, "ZZZZ9999")
    assert reponse.status_code == 200
    contenu = reponse.content.decode()
    assert "Aucune enquête ne correspond à ce code" in contenu
    assert 'value="ZZZZ9999"' in contenu  # saisie conservée
    assert not Participation.objects.filter(joueur=invite).exists()


@pytest.mark.parametrize("saisie", ["", "ABC", "SAUMON42X", "SAUMÔN42", "SAUM@N42"])
def test_code_mal_forme(client, partie, invite, saisie):
    reponse = rejoindre(client, saisie)
    assert reponse.status_code == 200
    assert not Participation.objects.filter(joueur=invite).exists()


def test_partie_terminee(client, partie, invite):
    Partie.objects.filter(pk=partie.pk).update(statut=Partie.Statut.GAGNEE)
    reponse = rejoindre(client, "SAUMON42")
    assert reponse.status_code == 200
    assert "on ne peut plus la rejoindre" in reponse.content.decode()
    assert not Participation.objects.filter(joueur=invite).exists()


def test_partie_complete(client, partie, invite):
    for i in range(JOUEURS_MAX - 1):  # l'hôte + 5 invités = 6
        autre = User.objects.create_user(f"agent{i}", f"a{i}@example.com", "x")
        Participation.objects.create(partie=partie, joueur=autre, role=Participation.Role.JOUEUR)
    reponse = rejoindre(client, "SAUMON42")
    assert reponse.status_code == 200
    assert f"complète ({JOUEURS_MAX} enquêteurs au maximum)" in reponse.content.decode()
    assert partie.participations.count() == JOUEURS_MAX


# --- Accès ----------------------------------------------------------------------


def test_non_connecte_redirige_vers_la_connexion(client, partie):
    reponse = rejoindre(client, "SAUMON42")
    assert reponse.status_code == 302
    assert reverse("comptes:connexion") in reponse.url
    assert partie.participations.count() == 1


def test_get_refuse(client, invite):
    assert client.get(URL).status_code == 405


# --- Page « Mes parties » ---------------------------------------------------------


def test_le_formulaire_est_sur_mes_parties(client, invite):
    contenu = client.get(reverse("jeu:liste")).content.decode()
    assert f'action="{URL}"' in contenu
    assert "Rejoindre une enquête" in contenu


def test_phrase_d_invitation_pour_l_hote_seulement(client, partie, hote, invite):
    rejoindre(client, "SAUMON42")
    contenu_invite = client.get(reverse("jeu:liste")).content.decode()
    assert "Donnez le code" not in contenu_invite
    assert "Invité par moustache" in contenu_invite

    client.force_login(hote)
    contenu_hote = client.get(reverse("jeu:liste")).content.decode()
    assert "Donnez le code" in contenu_hote
    assert f"({JOUEURS_MAX} enquêteurs au maximum)" in contenu_hote


def test_pas_d_invitation_pour_une_partie_terminee(client, partie, hote):
    Partie.objects.filter(pk=partie.pk).update(statut=Partie.Statut.PERDUE)
    client.force_login(hote)
    assert "Donnez le code" not in client.get(reverse("jeu:liste")).content.decode()
