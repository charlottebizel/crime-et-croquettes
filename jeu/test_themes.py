"""
jeu/test_themes.py — Thème trop sombre refusé avant l'IA, avec trois idées (jeu/themes.py).

Vérifie la détection (racines, mots exacts, majuscules et accents, exceptions),
les idées proposées, et l'écran « Nouvelle enquête » : message clair, saisie
conservée, aucun appel à l'IA, aucune enquête comptée dans le quota.
"""

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from ia.models import AppelIA
from jeu import services, themes
from jeu.models import Enquete

URL = reverse("jeu:nouvelle")


# --- Détection -------------------------------------------------------------------


@pytest.mark.parametrize(
    "theme",
    [
        "Les croquettes empoisonnées",
        "LES CROQUETTES EMPOISONNÉES",
        "Le poison dans la gamelle",
        "Qui a tué le canari ?",
        "Le meurtre du hamster",
        "Une flaque de sang dans la cuisine",
        "Le chat blessé",
        "Mort sur le canapé",
        "Le chat étranglé",
        "Le fusil du chasseur",
        "La guerre des gangs",
    ],
)
def test_theme_sombre_detecte(theme):
    assert themes.mot_sombre(theme) is not None


@pytest.mark.parametrize(
    "theme",
    [
        "Le gâteau d'anniversaire disparu",
        "Le poisson rouge a disparu",  # « poisson » n'est pas « poison »
        "La pelote violette du salon",  # « violette » n'est pas « viol »
        "Le chat mort de rire",  # exception
        "Garder son sang-froid devant le vase",  # exception
        "Les croquettes mélangées au piment",
        "Les fusilli volés",  # pâtes, pas « fusil »
        "La bombe de bain disparue",  # exception
        "La guerre des coussins",  # exception
    ],
)
def test_theme_leger_accepte(theme):
    assert themes.mot_sombre(theme) is None


def test_les_idees_proposees_sont_toutes_acceptees_et_assez_courtes():
    for idee in themes.THEMES_SUGGERES:
        assert themes.mot_sombre(idee) is None, idee
        assert len(idee) <= services.THEME_MAX, idee


def test_trois_idees_differentes():
    idees = themes.suggestions()
    assert len(idees) == 3 and len(set(idees)) == 3
    assert set(idees) <= set(themes.THEMES_SUGGERES)


# --- Service et écran ------------------------------------------------------------


@pytest.fixture
def joueur(db):
    return User.objects.create_user("moustache", "m@example.com", "x")


def test_service_refuse_avant_l_ia(joueur):
    with pytest.raises(services.ThemeTropSombre) as refus:
        services.creer_partie(joueur, "Les croquettes empoisonnées", "normal")
    assert len(refus.value.suggestions) == 3
    assert not AppelIA.objects.exists()
    assert not Enquete.objects.exists()  # rien n'est compté dans le quota


def test_ecran_message_idees_et_saisie_conservee(client, joueur):
    client.force_login(joueur)
    reponse = client.post(URL, {"theme": "Les croquettes empoisonnées", "difficulte": "normal"})
    assert reponse.status_code == 200
    contenu = reponse.content.decode()
    assert "risque d&#x27;effrayer nos petits chats" in contenu
    assert "Les croquettes empoisonnées" in contenu  # saisie conservée
    assert contenu.count("suggestions-theme__idee") >= 3  # trois boutons (+ le script)
    for idee in reponse.context["suggestions"]:
        assert f'data-theme="{idee}"'.replace("'", "&#x27;") in contenu
    assert not AppelIA.objects.exists()


@pytest.mark.parametrize("idee", themes.THEMES_SUGGERES)
def test_chaque_idee_proposee_donne_une_enquete(joueur, idee):
    """Régression : « La pelote de laine volée » nommait un outil du méfait.

    Le faux fournisseur recopie le thème dans le synopsis : la règle D-004
    refusait alors l'enquête, et l'idée cliquée menait à une erreur.
    """
    partie = services.creer_partie(joueur, idee, "normal")
    assert partie.enquete.theme == idee


def test_sans_theme_sombre_pas_d_idees(client, joueur):
    client.force_login(joueur)
    assert client.get(URL).context["suggestions"] == []
