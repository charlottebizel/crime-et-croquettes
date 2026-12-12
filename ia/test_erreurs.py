"""
ia/test_erreurs.py — Les quatre erreurs IA (exigence O5, spec §7.5).

1. Les erreurs du SDK OpenRouter sont classées en délai / panne / crédit.
2. Le réglage admin ModeErreurIA simule chaque erreur sans appeler le modèle,
   et l'appel simulé est journalisé.
3. Côté joueur (API de l'écran de partie) : message clair, statut HTTP,
   rien d'enregistré dans la partie, compteur de questions inchangé.

Aucun appel réseau : les erreurs du SDK sont fabriquées à la main.
"""

import json
from unittest import mock

import openai
import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from ia.erreurs import ErreurCredit, ErreurDelai, ErreurPanne, ReponseInvalide
from ia.fournisseurs.openrouter import classer_erreur
from ia.models import AppelIA, ModeErreurIA
from ia.services import appeler
from jeu.fabriques import creer_enquete, lancer_partie
from jeu.models import Message

REQUETE = mock.Mock(headers={}, method="POST", url="https://openrouter.ai/api/v1")


class ErreurStatut(openai.APIStatusError):
    """Erreur HTTP du SDK avec un statut choisi, sans vraie réponse réseau."""

    def __init__(self, statut: int):
        Exception.__init__(self, f"Error code: {statut}")
        self.status_code = statut


class FournisseurInterdit:
    """Échoue le test s'il est appelé : la simulation ne doit rien appeler."""

    def completer(self, *args):
        raise AssertionError("le modèle a été appelé alors que l'erreur est simulée")


def regler_mode(mode: str) -> None:
    ModeErreurIA(mode=mode).save()


# --- 1. Classement des erreurs du fournisseur ----------------------------------


@pytest.mark.parametrize(
    ("erreur", "attendue"),
    [
        (openai.APITimeoutError(request=REQUETE), ErreurDelai),
        (openai.APIConnectionError(request=REQUETE), ErreurPanne),
        (ErreurStatut(402), ErreurCredit),
        (ErreurStatut(500), ErreurPanne),
        (ErreurStatut(502), ErreurPanne),
        (ErreurStatut(401), ErreurPanne),
        (ErreurStatut(429), ErreurPanne),
    ],
)
def test_classement_des_erreurs_openrouter(erreur, attendue):
    classee = classer_erreur(erreur)
    assert type(classee) is attendue
    assert type(erreur).__name__ in classee.detail  # le détail reste pour le journal


def test_openrouter_leve_l_erreur_classee(settings):
    settings.OPENROUTER_API_KEY = "cle-de-test"
    from ia.fournisseurs.openrouter import FournisseurOpenRouter

    fournisseur = FournisseurOpenRouter()
    fournisseur.client = mock.Mock()
    fournisseur.client.chat.completions.create.side_effect = ErreurStatut(402)
    with pytest.raises(ErreurCredit):
        fournisseur.completer("m", [{"role": "user", "content": "?"}], "interrogatoire", {})


def test_openrouter_envoie_max_tokens(settings):
    settings.OPENROUTER_API_KEY = "cle-de-test"
    settings.IA_MAX_JETONS_SORTIE = 1234
    from ia.fournisseurs.openrouter import FournisseurOpenRouter

    fournisseur = FournisseurOpenRouter()
    fournisseur.client = mock.Mock()
    fournisseur.client.chat.completions.create.side_effect = ErreurStatut(500)
    with pytest.raises(ErreurPanne):
        fournisseur.completer("m", [{"role": "user", "content": "?"}], "interrogatoire", {})
    assert fournisseur.client.chat.completions.create.call_args.kwargs["max_tokens"] == 1234


# --- 2. Simulation par le réglage admin ----------------------------------------


@pytest.mark.django_db
def test_mode_normal_par_defaut():
    assert ModeErreurIA.actuel() == "normal"


@pytest.mark.django_db
def test_le_reglage_reste_une_seule_ligne():
    regler_mode("panne")
    regler_mode("credit")
    assert ModeErreurIA.objects.count() == 1
    assert ModeErreurIA.actuel() == "credit"


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("mode", "erreur"),
    [
        ("delai", ErreurDelai),
        ("panne", ErreurPanne),
        ("credit", ErreurCredit),
        ("invalide", ReponseInvalide),
    ],
)
def test_erreur_simulee_sans_appel_et_journalisee(mode, erreur):
    regler_mode(mode)
    with pytest.raises(erreur):
        appeler(
            type_appel=AppelIA.Type.INTERROGATOIRE,
            modele="openai/gpt-6-luna",
            messages=[{"role": "user", "content": "?"}],
            nom_schema="interrogatoire",
            schema={},
            fournisseur=FournisseurInterdit(),
        )
    journal = AppelIA.objects.get()
    assert journal.succes is False
    assert journal.erreur_type == mode
    assert journal.cout_usd == 0
    assert "simulée" in journal.erreur_detail


@pytest.mark.django_db
def test_seul_un_admin_voit_le_reglage(client):
    url_admin = reverse("admin:ia_modeerreuria_changelist")
    joueur = User.objects.create_user("pistache", "p@example.com", "x")
    client.force_login(joueur)
    assert client.get(url_admin).status_code == 302  # renvoyé vers la connexion admin

    admin = User.objects.create_superuser("chef", "c@example.com", "x")
    client.force_login(admin)
    assert client.get(url_admin).status_code == 200


# --- 3. Ce que voit le joueur ---------------------------------------------------


@pytest.fixture
def joueur():
    return User.objects.create_user("moustache", "m@example.com", "x")


@pytest.fixture
def partie(joueur):
    return lancer_partie(creer_enquete(coupable_index=1), joueur)


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("mode", "statut", "extrait"),
    [
        ("delai", 503, "trop de temps"),
        ("panne", 503, "momentanément indisponible"),
        ("credit", 402, "crédit IA du jeu est épuisé"),
        ("invalide", 502, "Reformulez votre question"),
    ],
)
def test_le_joueur_recoit_un_message_clair(client, joueur, partie, mode, statut, extrait):
    regler_mode(mode)
    client.force_login(joueur)
    suspect = partie.enquete.suspects.get(nom="Duchesse")
    adresse = reverse("api_jeu:question", args=[partie.pk, suspect.pk])

    reponse = client.post(
        adresse, json.dumps({"question": "Où étiez-vous ?"}), content_type="application/json"
    )

    assert reponse.status_code == statut
    erreur = reponse.json()["erreur"]
    assert erreur["type"] == mode
    assert extrait in erreur["message"]
    assert "simulée" not in erreur["message"]  # aucun détail technique à l'écran
    partie.refresh_from_db()
    assert partie.questions_posees == 0  # la question ne compte pas
    assert not Message.objects.exists()  # rien n'est enregistré dans la partie
