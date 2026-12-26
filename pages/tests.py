from pathlib import Path

from django.urls import reverse


def test_accueil_repond(client, db):
    reponse = client.get(reverse("pages:accueil"))
    assert reponse.status_code == 200
    assert "Crimes et Croquette" in reponse.content.decode()


def test_accueil_propose_la_demo(client, db):
    """Le bouton de l'accueil mène à l'écran de partie de démonstration."""
    contenu = client.get(reverse("pages:accueil")).content.decode()
    assert f'href="{reverse("jeu:partie_demo")}"' in contenu
    assert "Lancer l'enquête de démo" in contenu


def test_page_legale_publique(client):
    """O7 : la page légale s'ouvre sans être connecté et couvre ses quatre rubriques."""
    reponse = client.get(reverse("pages:legal"))
    assert reponse.status_code == 200
    contenu = reponse.content.decode()
    for ancre in ('id="mentions"', 'id="confidentialite"', 'id="ia"', 'id="cookies"'):
        assert ancre in contenu
    assert "Autorité de protection des données" in contenu


def test_page_legale_annonce_l_hebergement_aux_etats_unis(client):
    """Render (Oregon) et Neon (Ohio) sont aux États-Unis : la page le dit, avec l'encadrement."""
    contenu = client.get(reverse("pages:legal")).content.decode()
    assert "tous deux aux États-Unis (Oregon et Ohio)" in contenu
    assert "clauses contractuelles types de la Commission européenne" in contenu


def test_lien_legal_dans_le_pied_de_page(client, db):
    """Le pied de page de toutes les pages (base.html) mène à la page légale."""
    contenu = client.get(reverse("pages:accueil")).content.decode()
    assert f'href="{reverse("pages:legal")}"' in contenu


def test_mention_vous_parlez_a_une_ia():
    """AI Act art. 50 : la phrase est au-dessus du champ, avant le premier message."""
    source = (
        Path(__file__).resolve().parent.parent / "static/js/jeu/composants/Interrogatoire.js"
    ).read_text(encoding="utf-8")
    assert source.index("Vous parlez à une IA") < source.index('id="question"')
