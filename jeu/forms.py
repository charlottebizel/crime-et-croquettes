"""
jeu/forms.py — Formulaire « Nouvelle enquête » (spec §4 étape 1, §5.2).

Le formulaire ne vérifie que la saisie ; le quota et la génération sont dans
jeu/services.creer_partie, qui revérifie aussi la saisie (défense en profondeur).
"""

from django import forms

from .models import Enquete
from .services import THEME_MAX


class NouvelleEnqueteForm(forms.Form):
    theme = forms.CharField(
        label="Thème de l'enquête",
        max_length=THEME_MAX,
        help_text="Par exemple : le gâteau d'anniversaire disparu, le canapé griffé…",
        widget=forms.TextInput(attrs={"class": "champ", "autocomplete": "off"}),
    )
    difficulte = forms.ChoiceField(
        label="Difficulté",
        choices=Enquete.Difficulte.choices,
        initial=Enquete.Difficulte.NORMAL,
        widget=forms.Select(attrs={"class": "champ"}),
    )
