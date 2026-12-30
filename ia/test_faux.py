"""
ia/test_faux.py — Tests du faux fournisseur (LB-014).

Le faux fournisseur doit rester utilisable partout (local, CI, tests) :
ses réponses passent TOUJOURS la validation, il ne lit que les messages
reçus (règle IA n° 4), le coupable n'avoue jamais, et deux suspects ne
répondent pas la même chose. Aucun appel réseau, coût 0.
"""

import json

import pytest
from django.contrib.auth.models import User

from ia.fournisseurs.faux import FauxFournisseur, enquete_generee, reponse_interrogatoire
from ia.prompts import messages_generation, messages_interrogatoire
from ia.validation import valider_generation, valider_interrogatoire
from jeu import services

# Une question par sujet reconnu, plus une question sans sujet.
QUESTIONS = {
    "alibi": "Où étiez-vous pendant la sieste ?",
    "temoin": "Qu'avez-vous vu ou entendu ?",
    "accusation": "Avouez, c'est vous le coupable !",
    "secret": "Quel secret cachez-vous ?",
    "compliment": "Merci, vous êtes bien gentil.",
    "autre": "Aimez-vous la pluie ?",
}


# --- Génération : toutes les solutions possibles -------------------------------------


@pytest.mark.parametrize("theme", ["", "cuisine", "le jardin en hiver"])
def test_toutes_les_solutions_passent_la_validation(theme):
    for coupable in range(5):
        for objet in range(5):
            for lieu in range(5):
                donnees = enquete_generee(coupable, objet, lieu, theme=theme)
                valider_generation(donnees, coupable, objet, lieu)  # lève si invalide


def test_le_fournisseur_lit_la_solution_et_le_theme_du_prompt():
    messages = messages_generation("canapé du salon", "normal", 3, 1, 2)
    contenu = FauxFournisseur().completer("m", messages, "generation", {}).contenu
    donnees = json.loads(contenu)
    valider_generation(donnees, 3, 1, 2)
    assert donnees["suspects"][3]["alibi_est_vrai"] is False
    assert "canapé du salon" in donnees["synopsis"]


def test_cartes_et_fiches_toutes_differentes():
    donnees = enquete_generee(1, 2, 3)
    textes = [c["texte"] for c in donnees["cartes"]]
    titres = [c["titre"] for c in donnees["cartes"]]
    assert len(set(textes)) == 6 and len(set(titres)) == 6
    for cle in ("role", "personnalite", "alibi", "connaissances", "secret"):
        assert len({s[cle] for s in donnees["suspects"]}) == 5, cle


def test_les_innocents_menent_a_la_solution():
    donnees = enquete_generee(coupable=2, objet=4, lieu=1)
    savoir = " ".join(s["connaissances"] for i, s in enumerate(donnees["suspects"]) if i != 2)
    assert "Cuisine" in savoir  # NOMS_LIEUX[1]
    assert "souris en peluche" in savoir  # NOMS_OBJETS[4]
    assert "blancs" in savoir  # couleur des poils de Pistache, le coupable


# --- Interrogatoire : avec une vraie enquête en base ----------------------------------


@pytest.fixture
def partie(db):
    joueur = User.objects.create_user("moustache", "m@example.com", "x")
    # Solution : Gros Minou (1), avec la ficelle (3), dans la cuisine (1).
    return services.creer_partie(
        joueur, "cuisine", "normal", fournisseur=FauxFournisseur(), solution=(1, 3, 1)
    )


def interroger(partie, nom, question, stress=30):
    suspect = partie.enquete.suspects.get(nom=nom)
    messages = messages_interrogatoire(partie, suspect, question, stress)
    contenu = FauxFournisseur().completer("m", messages, "interrogatoire", {}).contenu
    donnees = json.loads(contenu)
    valider_interrogatoire(donnees, partie.enquete, stress)  # lève si invalide
    return donnees


@pytest.mark.parametrize("sujet", QUESTIONS)
@pytest.mark.parametrize(
    "nom", ["Duchesse", "Gros Minou", "Pistache", "Monsieur Félix", "Mistigri"]
)
def test_chaque_reponse_passe_la_validation(partie, nom, sujet):
    for stress in (0, 30, 65, 100):
        donnees = interroger(partie, nom, QUESTIONS[sujet], stress)
        assert 0 <= donnees["stress"] <= 100
        assert abs(donnees["stress"] - stress) <= 40


def test_deux_suspects_ne_repondent_pas_la_meme_chose(partie):
    for question in QUESTIONS.values():
        reponses = {
            interroger(partie, nom, question)["reponse"]
            for nom in ("Duchesse", "Pistache", "Monsieur Félix", "Mistigri")
        }
        assert len(reponses) == 4, question


def test_alibi_tire_de_la_fiche(partie):
    duchesse = partie.enquete.suspects.get(nom="Duchesse")
    assert duchesse.alibi in interroger(partie, "Duchesse", QUESTIONS["alibi"])["reponse"]


def test_temoignage_donne_un_indice_lie_aux_elements(partie):
    enquete = partie.enquete
    # Un innocent dont le témoignage cite un lieu de l'enquête.
    temoin = next(s for s in enquete.suspects.all() if "« " in s.connaissances)
    donnees = interroger(partie, temoin.nom, QUESTIONS["temoin"])
    assert temoin.connaissances in donnees["reponse"]
    indice = valider_interrogatoire(donnees, enquete, 30)["indices"][0]
    assert indice["lieux"] or indice["suspects"]


def test_indice_sur_un_outil_lie_a_cet_outil(partie):
    """Régression D-004 : le prompt écrit « Outils du méfait : », plus « Objets : ».

    Le faux fournisseur ne reconnaissait plus cette liste et rangeait les outils
    parmi les suspects : l'indice sur la ficelle était relié à un chat.
    """
    ficelle = partie.enquete.objets.get(nom="Ficelle")
    temoin = partie.enquete.suspects.get(connaissances__contains="ficelle")
    reponse = interroger(partie, temoin.nom, QUESTIONS["temoin"])
    assert reponse["indices"][0]["liens"] == [{"type": "objet", "id": ficelle.pk}]


def test_le_coupable_n_avoue_jamais(partie):
    for stress in (0, 50, 100):
        reponse = interroger(partie, "Gros Minou", QUESTIONS["accusation"], stress)["reponse"]
        assert "c'est moi" not in reponse.casefold()
        assert "j'avoue avoir" not in reponse.casefold()
    # Sous forte pression, il lâche son secret (sans rapport avec le méfait).
    secret = partie.enquete.suspects.get(nom="Gros Minou").secret
    pression = interroger(partie, "Gros Minou", QUESTIONS["accusation"], 60)["reponse"]
    assert secret[1:] in pression


def test_le_coupable_stresse_plus_qu_un_innocent(partie):
    coupable = interroger(partie, "Gros Minou", QUESTIONS["alibi"], 30)["stress"]
    innocent = interroger(partie, "Duchesse", QUESTIONS["alibi"], 30)["stress"]
    assert coupable > 30 > innocent


def test_meme_entree_meme_sortie(partie):
    assert interroger(partie, "Pistache", "Bonjour") == interroger(partie, "Pistache", "Bonjour")


def test_prompt_inattendu_sans_plantage():
    # Un prompt sans fiche (outil d'essai, par exemple) : réponse générique valide.
    donnees = reponse_interrogatoire([{"role": "user", "content": "Bonjour ?"}])
    assert donnees["reponse"] and donnees["indices"] == []
    assert 0 <= donnees["stress"] <= 100


@pytest.mark.parametrize(
    "theme, titre",
    [
        ("le canapé du salon", "L'affaire du canapé lacéré"),
        ("Un poisson a disparu", "Qui a volé le saumon du dimanche ?"),
        ("le vase de tante Ginette", "Le vase de Mamie"),
    ],
)
def test_le_mefait_colle_au_theme(theme, titre):
    assert enquete_generee(0, 0, 0, theme=theme)["titre"] == titre
