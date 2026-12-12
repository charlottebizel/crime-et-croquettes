"""
jeu/test_nouvelle.py — Créer une enquête et sa partie (spec §4 étapes 1-2, O1 et O4).

jeu.services.creer_partie et la page /parties/nouvelle/ : solution enregistrée
telle que tirée, partie prête à jouer (5 états, 15 cases), quota
`parties_par_mois` vérifié AVANT l'appel IA, erreurs IA présentées clairement
avec la saisie conservée. Aucun appel réel : faux fournisseur.
"""

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from comptes.models import Palier
from ia import services as ia_services
from ia.fournisseurs.faux import FauxFournisseur
from ia.models import AppelIA, ModeErreurIA
from jeu import services
from jeu.models import CaseFiche, Enquete, EtatSuspect, Partie

pytestmark = pytest.mark.django_db

URL = reverse("jeu:nouvelle")


@pytest.fixture
def joueur():
    return User.objects.create_user("moustache", "m@example.com", "x")


@pytest.fixture
def client_connecte(client, joueur):
    client.force_login(joueur)
    return client


def quota(joueur, nombre):
    palier = joueur.profil.palier
    Palier.objects.filter(pk=palier.pk).update(parties_par_mois=nombre)
    joueur.profil.refresh_from_db()


def simuler(mode):
    reglage = ModeErreurIA.objects.first() or ModeErreurIA()
    reglage.mode = mode
    reglage.save()


# --- Service --------------------------------------------------------------------------


def test_creer_partie_enregistre_la_solution_tiree(joueur):
    partie = services.creer_partie(
        joueur, " La cuisine ", "difficile", fournisseur=FauxFournisseur(), solution=(3, 1, 2)
    )
    enquete = partie.enquete
    assert enquete.statut == Enquete.Statut.PRETE
    assert (enquete.theme, enquete.difficulte, enquete.creee_par) == (
        "La cuisine",
        "difficile",
        joueur,
    )
    assert enquete.coupable.numero == 4  # index 3
    assert enquete.coupable.alibi_est_vrai is False
    assert enquete.objet_crime == list(enquete.objets.all())[1]
    assert enquete.lieu_crime == list(enquete.lieux.all())[2]
    assert enquete.cartes.count() == 6
    assert [c.code for c in enquete.cartes.order_by("ordre")] == [
        "A1",
        "A2",
        "A3",
        "A4",
        "A5",
        "A6",
    ]
    # La partie est prête à jouer.
    assert partie.hote == joueur
    assert EtatSuspect.objects.filter(partie=partie).count() == 5
    assert CaseFiche.objects.filter(partie=partie, joueur=joueur).count() == 15
    # Le journal relie l'appel à l'enquête et à la partie.
    assert enquete.appel_ia.partie == partie
    assert enquete.appel_ia.type == AppelIA.Type.GENERATION


def test_solution_tiree_au_hasard_par_le_code(joueur, monkeypatch):
    monkeypatch.setattr(services, "tirer_solution", lambda: (0, 4, 1))
    partie = services.creer_partie(joueur, "jardin", "normal", fournisseur=FauxFournisseur())
    assert partie.enquete.coupable.numero == 1


@pytest.mark.parametrize(
    "theme, difficulte",
    [("", "normal"), ("   ", "normal"), ("x" * 61, "normal"), ("ok", "extreme")],
)
def test_saisie_invalide_sans_appel(joueur, theme, difficulte):
    with pytest.raises(services.SaisieInvalide):
        services.creer_partie(joueur, theme, difficulte, fournisseur=FauxFournisseur())
    assert not AppelIA.objects.exists()
    assert not Enquete.objects.exists()


def test_quota_verifie_avant_l_appel(joueur):
    quota(joueur, 1)
    services.creer_partie(joueur, "salon", "normal", fournisseur=FauxFournisseur())
    with pytest.raises(services.QuotaAtteint):
        services.creer_partie(joueur, "salon", "normal", fournisseur=FauxFournisseur())
    assert AppelIA.objects.count() == 1  # le refus n'a rien coûté
    assert Partie.objects.count() == 1


def test_erreur_ia_laisse_une_enquete_en_erreur(joueur):
    simuler(ModeErreurIA.Mode.PANNE)
    with pytest.raises(ia_services.ErreurIA):
        services.creer_partie(joueur, "salon", "normal")
    enquete = Enquete.objects.get()
    assert enquete.statut == Enquete.Statut.ERREUR
    assert not enquete.suspects.exists()
    assert not Partie.objects.exists()  # une génération ratée ne compte pas dans le quota


# --- Page /parties/nouvelle/ --------------------------------------------------------------


def test_connexion_obligatoire(client):
    reponse = client.get(URL)
    assert reponse.status_code == 302
    assert reverse("comptes:connexion") in reponse["Location"]


def test_formulaire_affiche_le_quota(client_connecte, joueur):
    quota(joueur, 3)
    contenu = client_connecte.get(URL).content.decode()
    assert 'name="theme"' in contenu
    assert "3 / 3" in contenu


def test_creation_redirige_vers_la_partie(client_connecte, joueur):
    reponse = client_connecte.post(URL, {"theme": "Le canapé griffé", "difficulte": "facile"})
    partie = Partie.objects.get(hote=joueur)
    assert reponse.status_code == 302
    assert reponse["Location"] == reverse("jeu:partie", args=[partie.pk])


def test_quota_atteint_message_clair(client_connecte, joueur):
    quota(joueur, 0)
    reponse = client_connecte.post(URL, {"theme": "Le canapé griffé", "difficulte": "facile"})
    assert reponse.status_code == 200
    contenu = reponse.content.decode()
    assert "enquêtes de ce mois-ci" in contenu
    assert "Le canapé griffé" in contenu  # saisie conservée
    assert not AppelIA.objects.exists()


@pytest.mark.parametrize(
    "mode, extrait",
    [
        (ModeErreurIA.Mode.DELAI, "trop de temps"),
        (ModeErreurIA.Mode.PANNE, "indisponible"),
        (ModeErreurIA.Mode.CREDIT, "crédit IA"),
        (ModeErreurIA.Mode.INVALIDE, "incohérente"),
    ],
)
def test_erreurs_ia_message_clair_et_saisie_conservee(client_connecte, mode, extrait):
    simuler(mode)
    reponse = client_connecte.post(URL, {"theme": "Le canapé griffé", "difficulte": "facile"})
    assert reponse.status_code == 200
    contenu = reponse.content.decode()
    assert extrait in contenu
    assert "Le canapé griffé" in contenu
    assert "simulée" not in contenu and "Traceback" not in contenu
    assert not Partie.objects.exists()


def test_lien_depuis_mes_parties(client_connecte):
    contenu = client_connecte.get(reverse("jeu:liste")).content.decode()
    assert f'href="{URL}"' in contenu
