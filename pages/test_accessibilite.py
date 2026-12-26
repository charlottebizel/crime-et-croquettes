"""
pages/test_accessibilite.py — Garde-fous d'accessibilité sur le HTML servi (LB-016).

L'audit complet (axe-core, clavier, téléphone) se fait dans un navigateur :
voir docs/loic/audit-accessibilite.md. Ces tests vérifient seulement, à
chaque CI, ce qui se lit dans le HTML : langue, un seul h1, texte
alternatif des images, étiquette de chaque champ, icône d'onglet.
Aucun appel à l'IA.
"""

from html.parser import HTMLParser
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth.models import User
from django.urls import reverse

pytestmark = pytest.mark.django_db

PAGES_PUBLIQUES = [
    "pages:accueil",
    "pages:tarifs",
    "pages:legal",
    "comptes:connexion",
    "comptes:inscription",
    "jeu:partie_demo",
]
PAGES_JOUEUR = ["jeu:liste", "jeu:nouvelle", "comptes:supprimer"]
# Coquilles de l'application Vue : leur h1 est affiché par JavaScript (vérifié
# dans le navigateur par l'audit), il n'est donc pas dans le HTML du serveur.
COQUILLES_VUE = {"jeu:partie_demo"}


class Analyse(HTMLParser):
    """Relève dans une page ce que les tests vérifient."""

    def __init__(self):
        super().__init__()
        self.lang = None
        self.h1 = 0
        self.images_sans_alt = []
        self.champs = []  # (type, id, aria-label)
        self.labels_for = set()
        self.icone = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "h1":
            self.h1 += 1
        elif tag == "img" and a.get("alt") is None:
            self.images_sans_alt.append(a.get("src"))
        elif tag in ("input", "select", "textarea") and a.get("type") not in ("hidden", "submit"):
            self.champs.append((a.get("type", tag), a.get("id"), a.get("aria-label")))
        elif tag == "label" and a.get("for"):
            self.labels_for.add(a["for"])
        elif tag == "link" and a.get("rel") == "icon":
            self.icone = a.get("href")


def analyser(client, nom_url):
    reponse = client.get(reverse(nom_url))
    assert reponse.status_code == 200, nom_url
    analyse = Analyse()
    analyse.feed(reponse.content.decode())
    return analyse


def verifier(analyse, nom_url):
    assert analyse.lang == "fr", f"{nom_url} : <html lang> absent"
    h1_attendus = 0 if nom_url in COQUILLES_VUE else 1
    assert analyse.h1 == h1_attendus, f"{nom_url} : {analyse.h1} titres h1 ({h1_attendus} attendu)"
    assert not analyse.images_sans_alt, f"{nom_url} : images sans alt {analyse.images_sans_alt}"
    for type_, id_, aria_label in analyse.champs:
        etiquete = (id_ and id_ in analyse.labels_for) or aria_label
        assert etiquete, f"{nom_url} : champ {type_} #{id_} sans étiquette"


@pytest.mark.parametrize("nom_url", PAGES_PUBLIQUES)
def test_pages_publiques(client, nom_url):
    verifier(analyser(client, nom_url), nom_url)


@pytest.mark.parametrize("nom_url", PAGES_JOUEUR)
def test_pages_du_joueur(client, nom_url):
    client.force_login(User.objects.create_user("moustache", "m@example.com", "x"))
    verifier(analyser(client, nom_url), nom_url)


def test_icone_d_onglet_declaree_et_presente(client):
    # Sans <link rel="icon">, le navigateur demande /favicon.ico, qui répond 404.
    icone = analyser(client, "pages:accueil").icone
    assert icone and icone.endswith("img/favicon.svg")
    assert (Path(settings.BASE_DIR) / "static" / "img" / "favicon.svg").is_file()


def test_numeros_de_section_caches_aux_lecteurs_d_ecran(client):
    # « 01 Comment ça marche » : le numéro est décoratif, il ne doit pas être lu.
    contenu = client.get(reverse("pages:accueil")).content.decode()
    assert '<span class="titre-section__num">' not in contenu
    assert '<span class="titre-section__num" aria-hidden="true">01</span>' in contenu
