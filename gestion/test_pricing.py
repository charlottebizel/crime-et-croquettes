"""
gestion/test_pricing.py — Calcul du pricing (spec §10) et page /tarifs/ (O6).

Le journal AppelIA est rempli à la main avec des coûts connus : on vérifie
le calcul à la main. Aucun appel IA, aucun appel réseau (taux imposé).
"""

from decimal import Decimal

import pytest
from django.core.management import call_command
from django.urls import reverse

from comptes.models import Palier
from gestion.pricing import calculer
from ia.models import AppelIA

pytestmark = pytest.mark.django_db

TAUX = Decimal("2")  # 1 € = 2 $ : les calculs se font de tête


def appel(type_, cout, succes=True, modele="openai/gpt-6-luna"):
    AppelIA.objects.create(type=type_, modele=modele, cout_usd=Decimal(cout), succes=succes)


@pytest.fixture
def paliers():
    Palier.objects.all().delete()
    Palier.objects.create(
        nom="Free", prix_mensuel_eur=Decimal("0"), parties_par_mois=3, questions_par_partie=20
    )
    Palier.objects.create(
        nom="Pro", prix_mensuel_eur=Decimal("4.99"), parties_par_mois=30, questions_par_partie=40
    )


def test_calcul_a_partir_du_journal(paliers):
    appel(AppelIA.Type.GENERATION, "0.02")
    appel(AppelIA.Type.GENERATION, "0.04")  # G = 0,03 $ = 0,015 €
    appel(AppelIA.Type.INTERROGATOIRE, "0.002")  # Q = 0,002 $ = 0,001 €
    p = calculer(TAUX)

    assert p.donnees_suffisantes
    assert p.cout_moyen_generation_eur == Decimal("0.015")
    assert p.cout_moyen_question_eur == Decimal("0.001")
    assert p.facteur_echecs == 1
    free, pro = p.paliers
    assert free.cout_partie_eur == Decimal("0.035")  # 0,015 + 20 × 0,001
    assert free.cout_mois_max_eur == Decimal("0.105")  # 3 parties
    assert free.marge_eur == Decimal("-0.105")  # le gratuit nous coûte
    assert pro.cout_partie_eur == Decimal("0.055")  # 0,015 + 40 × 0,001
    assert pro.cout_mois_max_eur == Decimal("1.650")  # 30 parties
    assert pro.marge_eur == Decimal("3.340")


def test_les_echecs_payants_augmentent_le_cout(paliers):
    appel(AppelIA.Type.GENERATION, "0.03")
    appel(AppelIA.Type.INTERROGATOIRE, "0.001")
    appel(AppelIA.Type.GENERATION, "0.031", succes=False)  # réponse invalide, payée quand même
    p = calculer(TAUX)
    assert p.facteur_echecs == Decimal("2")  # 0,062 payés pour 0,031 réussis
    assert p.paliers[0].cout_partie_eur == (Decimal("0.015") + 20 * Decimal("0.0005")) * 2


def test_le_faux_fournisseur_est_ignore(paliers):
    appel(AppelIA.Type.INTERROGATOIRE, "0", modele="faux/openai/gpt-6-luna")
    p = calculer(TAUX)
    assert p.nb_questions == 0
    assert not p.donnees_suffisantes


def test_journal_vide_sans_erreur(paliers):
    p = calculer(TAUX)
    assert p.cout_moyen_generation_eur == 0
    assert all(ligne.cout_partie_eur == 0 for ligne in p.paliers)


def test_commande_affiche_un_tableau(paliers, capsys, settings):
    settings.TAUX_CHANGE_URL = ""  # pas d'appel réseau : taux de secours
    appel(AppelIA.Type.GENERATION, "0.02")
    appel(AppelIA.Type.INTERROGATOIRE, "0.002")
    call_command("calcul_pricing")
    sortie = capsys.readouterr().out
    assert "| Palier |" in sortie
    assert "| Pro | 4.99 € | 30 | 40 |" in sortie
    assert "insuffisantes" not in sortie


# --- Page publique /tarifs/ ---------------------------------------------------------


def test_page_tarifs_publique_depuis_la_base(client, paliers):
    Palier.objects.filter(nom="Pro").update(parties_par_mois=12)
    reponse = client.get(reverse("pages:tarifs"))
    assert reponse.status_code == 200
    contenu = reponse.content.decode()
    assert "Free" in contenu and "Pro" in contenu
    assert "<strong>12</strong> enquêtes par mois" in contenu  # lu en base, pas en dur
    assert "Gratuit" in contenu
    assert f'href="{reverse("comptes:inscription")}"' in contenu


def test_page_tarifs_dit_que_rien_n_est_vendu(client, paliers):
    # La page légale dit « Rien n'est vendu » : la page tarifs ne doit pas la contredire.
    contenu = client.get(reverse("pages:tarifs")).content.decode()
    assert "Prix indicatif" in contenu
    assert "rien n'est vendu" in contenu
    assert "c'est gratuit" in contenu


def test_lien_tarifs_dans_l_entete(client):
    contenu = client.get(reverse("pages:accueil")).content.decode()
    assert f'href="{reverse("pages:tarifs")}"' in contenu
