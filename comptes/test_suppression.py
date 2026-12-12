"""
comptes/test_suppression.py — « Supprimer mon compte » (exigence O7, spec §8, issue #25).

Le cours demande de vérifier en base ce qui reste après la suppression :
on crée un joueur avec des données partout, on le supprime, puis on compte.
Aucun appel à l'IA : le journal AppelIA est créé à la main.
"""

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from comptes.models import Profil
from ia.models import AppelIA
from jeu.fabriques import creer_enquete, lancer_partie
from jeu.models import CaseFiche, Message, Participation, Partie

pytestmark = pytest.mark.django_db

MOT_DE_PASSE = "Croquette-Secrete-42"
URL = reverse("comptes:supprimer")


@pytest.fixture
def joueur():
    return User.objects.create_user("moustache", "m@example.com", MOT_DE_PASSE)


@pytest.fixture
def client_connecte(client, joueur):
    client.force_login(joueur)
    return client


def remplir(joueur):
    """Donne au joueur une partie à lui, une place dans la partie d'un autre et un appel IA."""
    sa_partie = lancer_partie(creer_enquete(), joueur)
    suspect = sa_partie.enquete.suspects.first()
    CaseFiche.objects.create(partie=sa_partie, joueur=joueur, suspect=suspect)
    Message.objects.create(partie=sa_partie, suspect=suspect, auteur=joueur, texte="Où étiez-vous")

    autre = User.objects.create_user("griffe", "g@example.com", MOT_DE_PASSE)
    partie_autre = lancer_partie(creer_enquete(), autre)
    Participation.objects.create(partie=partie_autre, joueur=joueur)
    suspect_autre = partie_autre.enquete.suspects.first()
    question = Message.objects.create(
        partie=partie_autre, suspect=suspect_autre, auteur=joueur, texte="Et le poisson ?"
    )

    appel = AppelIA.objects.create(
        utilisateur=joueur, type=AppelIA.Type.INTERROGATOIRE, modele="faux", succes=True
    )
    return sa_partie, partie_autre, question, appel


def test_connexion_obligatoire(client):
    reponse = client.get(URL)
    assert reponse.status_code == 302
    assert reverse("comptes:connexion") in reponse["Location"]


def test_page_de_confirmation(client_connecte):
    reponse = client_connecte.get(URL)
    assert reponse.status_code == 200
    contenu = reponse.content.decode()
    assert "Supprimer mon compte" in contenu
    assert 'name="mot_de_passe"' in contenu


def test_mauvais_mot_de_passe_ne_supprime_rien(client_connecte, joueur):
    reponse = client_connecte.post(URL, {"mot_de_passe": "pas-le-bon"})
    assert reponse.status_code == 200
    assert "Mot de passe incorrect" in reponse.content.decode()
    assert User.objects.filter(pk=joueur.pk).exists()


def test_suppression_efface_les_donnees_et_garde_le_journal_anonyme(client_connecte, joueur):
    sa_partie, partie_autre, question, appel = remplir(joueur)
    pk = joueur.pk

    reponse = client_connecte.post(URL, {"mot_de_passe": MOT_DE_PASSE})

    assert reponse.status_code == 302
    assert reponse["Location"] == reverse("pages:accueil")
    # Plus rien qui mène au joueur.
    assert not User.objects.filter(pk=pk).exists()
    assert not Profil.objects.filter(utilisateur_id=pk).exists()
    assert not Participation.objects.filter(joueur_id=pk).exists()
    assert not CaseFiche.objects.filter(joueur_id=pk).exists()
    assert not Message.objects.filter(auteur_id=pk).exists()
    # Sa partie disparaît avec lui, avec ses messages.
    assert not Partie.objects.filter(pk=sa_partie.pk).exists()
    # La partie de l'autre joueur n'est pas cassée : la question reste, sans auteur.
    assert Partie.objects.filter(pk=partie_autre.pk).exists()
    question.refresh_from_db()
    assert question.auteur is None
    # Le journal des coûts reste exact, mais anonyme.
    appel.refresh_from_db()
    assert appel.utilisateur is None


def test_deconnecte_apres_suppression(client_connecte):
    client_connecte.post(URL, {"mot_de_passe": MOT_DE_PASSE})
    assert "_auth_user_id" not in client_connecte.session


def test_lien_dans_le_pied_de_page_seulement_connecte(client, joueur):
    lien = f'href="{URL}"'
    assert lien not in client.get(reverse("pages:accueil")).content.decode()
    client.force_login(joueur)
    assert lien in client.get(reverse("pages:accueil")).content.decode()
