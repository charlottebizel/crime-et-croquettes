"""
pages/test_accueil.py — Tests de la landing page (exigence O6, LB-013).

La page est publique : elle doit s'ouvrir sans compte, proposer la démo,
adapter ses boutons au visiteur connecté ou non, afficher les formules lues
en base (pas écrites en dur) et mener aux pages tarifs et légale.
Aucun appel à l'IA ici : rien ne coûte.
"""

from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth.models import User
from django.urls import reverse

from comptes.models import Palier

pytestmark = pytest.mark.django_db

# Les trois captures du vrai jeu affichées dans la section « Dans le jeu ».
CAPTURES = ("partie.webp", "accusation.webp", "resultat.webp")


def page(client):
    """Contenu HTML de la page d'accueil."""
    reponse = client.get(reverse("pages:accueil"))
    assert reponse.status_code == 200
    return reponse.content.decode()


def test_visiteur_voit_inscription_et_demo(client):
    contenu = page(client)
    assert "Les suspects sont des chats. Et ils mentent." in contenu
    assert f'href="{reverse("jeu:partie_demo")}"' in contenu
    assert "Créer un compte gratuit" in contenu
    assert f'href="{reverse("comptes:inscription")}"' in contenu
    assert "Mes parties" not in contenu.split("<main", 1)[-1].split("</main>", 1)[0]


def test_connecte_voit_ses_parties_au_lieu_de_l_inscription(client):
    client.force_login(User.objects.create_user("moustache", password="Croquette-Secrete-42"))
    contenu = page(client)
    assert f'href="{reverse("jeu:liste")}"' in contenu
    assert f'href="{reverse("jeu:nouvelle")}"' in contenu
    assert "Créer un compte gratuit" not in contenu


def test_formules_lues_en_base(client):
    # Si le quota change en base, la page suit : rien n'est écrit en dur.
    Palier.objects.filter(nom="Pro").update(parties_par_mois=17)
    contenu = page(client)
    assert 'class="formule__nom">Free<' in contenu
    assert 'class="formule__nom">Pro<' in contenu
    assert "17 enquêtes par mois" in contenu
    assert "Gratuit" in contenu
    assert "Rien n'est vendu" in contenu


def test_liens_tarifs_et_legal(client):
    contenu = page(client)
    assert f'href="{reverse("pages:tarifs")}"' in contenu
    assert f'href="{reverse("pages:legal")}"' in contenu


def test_mini_scene_annonce_l_ia(client):
    # La scène est un exemple écrit à la main : la légende dit qu'en jeu, c'est l'IA.
    contenu = page(client)
    assert "Gros Minou" in contenu
    assert "les réponses des suspects sont générées par une IA" in contenu


def test_captures_presentes_et_decrites(client):
    contenu = page(client)
    dossier = Path(settings.BASE_DIR) / "static" / "img" / "accueil"
    for nom in CAPTURES:
        assert (dossier / nom).is_file(), f"capture manquante : {nom}"
        assert f"img/accueil/{nom}" in contenu
    # Chaque image a un texte alternatif non vide.
    assert contenu.count('alt="') >= len(CAPTURES)
    assert 'alt=""' not in contenu.split('class="captures"', 1)[1].split("</section>", 1)[0]
