"""
jeu/test_retirer.py — « Retirer de ma liste » (LB-015).

La partie n'est jamais effacée : elle disparaît de « Mes parties » pour ce
joueur seulement. Le quota mensuel n'est pas rendu, les autres enquêteurs
continuent, et une partie en cours exige une confirmation.
Aucun appel à l'IA.
"""

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from jeu import services
from jeu.fabriques import creer_enquete, lancer_partie
from jeu.models import Participation, Partie

pytestmark = pytest.mark.django_db


@pytest.fixture
def joueur():
    return User.objects.create_user("moustache", "m@example.com", "x")


@pytest.fixture
def partie(joueur):
    return lancer_partie(creer_enquete(), joueur)


@pytest.fixture
def client_connecte(client, joueur):
    client.force_login(joueur)
    return client


def retirer(client, partie, confirmer=True):
    donnees = {"confirmer": "1"} if confirmer else {}
    return client.post(reverse("jeu:retirer", args=[partie.pk]), donnees)


def ma_participation(partie, joueur):
    return Participation.objects.get(partie=partie, joueur=joueur)


# --- Cas normal -------------------------------------------------------------------


def test_partie_en_cours_retiree_avec_confirmation(client_connecte, partie, joueur):
    reponse = retirer(client_connecte, partie)
    assert reponse.status_code == 302
    assert reponse.url == reverse("jeu:liste")
    assert ma_participation(partie, joueur).masquee_le is not None
    # Rien n'est effacé : la partie existe toujours en base.
    assert Partie.objects.filter(pk=partie.pk).exists()

    liste = client_connecte.get(reverse("jeu:liste")).content.decode()
    assert "a été retirée de votre liste" in liste
    assert reverse("jeu:partie", args=[partie.pk]) not in liste


def test_partie_en_cours_refusee_sans_confirmation(client_connecte, partie, joueur):
    reponse = retirer(client_connecte, partie, confirmer=False)
    assert reponse.status_code == 302
    assert ma_participation(partie, joueur).masquee_le is None
    liste = client_connecte.get(reverse("jeu:liste")).content.decode()
    assert "encore en cours : confirmez" in liste
    assert reverse("jeu:partie", args=[partie.pk]) in liste


def test_partie_terminee_sans_confirmation_serveur(client_connecte, partie, joueur):
    # Terminée : la fenêtre suffit, le serveur n'exige pas `confirmer`.
    partie.statut = Partie.Statut.GAGNEE
    partie.save()
    retirer(client_connecte, partie, confirmer=False)
    assert ma_participation(partie, joueur).masquee_le is not None


# --- Après le retrait ---------------------------------------------------------------


def test_partie_retiree_inaccessible(client_connecte, partie):
    retirer(client_connecte, partie)
    assert client_connecte.get(reverse("jeu:partie", args=[partie.pk])).status_code == 404
    api = client_connecte.get(reverse("api_jeu:partie", args=[partie.pk]))
    assert api.status_code == 404
    assert api.json()["erreur"]["type"] == "introuvable"
    # La retirer une seconde fois : elle n'est plus dans ses dossiers.
    assert retirer(client_connecte, partie).status_code == 404


def test_le_quota_n_est_pas_rendu(client_connecte, partie, joueur):
    avant = services.parties_ce_mois(joueur)
    retirer(client_connecte, partie)
    assert services.parties_ce_mois(joueur) == avant == 1


def test_l_invite_continue_quand_l_hote_retire(client, partie, joueur):
    invite = User.objects.create_user("pistache", "p@example.com", "x")
    Participation.objects.create(partie=partie, joueur=invite, role=Participation.Role.JOUEUR)
    client.force_login(joueur)
    retirer(client, partie)

    client.force_login(invite)
    assert client.get(reverse("jeu:partie", args=[partie.pk])).status_code == 200
    assert (
        reverse("jeu:partie", args=[partie.pk]) in client.get(reverse("jeu:liste")).content.decode()
    )


# --- Accès ----------------------------------------------------------------------------


def test_partie_d_un_autre_joueur(client, partie):
    autre = User.objects.create_user("felix", "f@example.com", "x")
    client.force_login(autre)
    assert retirer(client, partie).status_code == 404


def test_non_connecte_redirige_vers_la_connexion(client, partie, joueur):
    reponse = retirer(client, partie)
    assert reponse.status_code == 302
    assert reverse("comptes:connexion") in reponse.url
    assert ma_participation(partie, joueur).masquee_le is None


def test_get_refuse(client_connecte, partie):
    assert client_connecte.get(reverse("jeu:retirer", args=[partie.pk])).status_code == 405


# --- Page « Mes parties » -------------------------------------------------------------


def test_liste_affiche_le_bouton_et_l_alerte(client_connecte, partie):
    contenu = client_connecte.get(reverse("jeu:liste")).content.decode()
    assert f'action="{reverse("jeu:retirer", args=[partie.pk])}"' in contenu
    assert "Retirer de ma liste" in contenu
    assert 'data-en-cours="oui"' in contenu
    assert '<dialog id="alerte-retirer"' in contenu
    assert "Cette enquête est encore en cours" in contenu
