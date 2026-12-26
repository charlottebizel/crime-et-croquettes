"""
jeu/api_urls.py — Adresses de l'API JSON du jeu (préfixe /api/parties/).

Règle de forme, utilisée par le frontend Vue (spec §5.4) :
    <adresse de la partie>                 → état de la partie
    <adresse de la partie>suspects/<id>/   → un suspect et sa conversation
    <adresse de la partie>suspects/<id>/question/   → POST : poser une question
    <adresse de la partie>carnet/<id>/avis/         → POST : avis et note sur une entrée
    <adresse de la partie>fiche/<id>/               → POST : faire tourner une case
    <adresse de la partie>cartes/tirer/             → POST : tirer une pièce à conviction
    <adresse de la partie>accuser/                  → POST : désigner le coupable
La démo et les vraies parties suivent la même forme : seul le début change
(/api/parties/demo/ ou /api/parties/<pk>/). La démo est en lecture seule :
ses actions répondent 405.
"""

from django.urls import path

from . import api

app_name = "api_jeu"

urlpatterns = [
    path("demo/", api.partie_demo, name="partie_demo"),
    path(
        "demo/suspects/<int:suspect_id>/",
        api.interrogatoire_demo,
        name="interrogatoire_demo",
    ),
    path(
        "demo/suspects/<int:suspect_id>/question/",
        api.demo_lecture_seule,
        name="question_demo",
    ),
    path("demo/carnet/<int:entree_id>/avis/", api.demo_lecture_seule, name="avis_demo"),
    path("demo/fiche/<int:case_id>/", api.demo_lecture_seule, name="fiche_demo"),
    path("demo/cartes/tirer/", api.demo_lecture_seule, name="cartes_tirer_demo"),
    path("demo/accuser/", api.demo_lecture_seule, name="accuser_demo"),
    path("<int:pk>/", api.partie, name="partie"),
    path("<int:pk>/suspects/<int:suspect_id>/", api.interrogatoire, name="interrogatoire"),
    path(
        "<int:pk>/suspects/<int:suspect_id>/question/",
        api.poser_question,
        name="question",
    ),
    path("<int:pk>/carnet/<int:entree_id>/avis/", api.donner_avis, name="avis"),
    path("<int:pk>/fiche/<int:case_id>/", api.tourner_case, name="fiche"),
    path("<int:pk>/cartes/tirer/", api.tirer_carte, name="cartes_tirer"),
    path("<int:pk>/accuser/", api.accuser, name="accuser"),
]
