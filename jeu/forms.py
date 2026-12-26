"""
jeu/forms.py — Formulaires « Nouvelle enquête » (spec §4 étape 1) et « Rejoindre » (étape 3, §5.2).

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


class RejoindreForm(forms.Form):
    """« Rejoindre une enquête » (spec §4 étape 3, LB-012) : le code d'invitation.

    Saisie tolérante : minuscules, espaces et tirets sont acceptés
    (« saum on-42 » → « SAUMON42 »), puis le code est vérifié : 8 lettres ou
    chiffres. On ne vérifie pas l'alphabet des codes générés (ALPHABET_CODE) :
    le code de démo SAUMON42, fixé à la main, contient un O.
    L'existence de la partie est vérifiée par jeu.services.rejoindre_partie.
    """

    code = forms.CharField(
        label="Code d'invitation",
        max_length=20,  # avant nettoyage : on laisse la place aux espaces et tirets
        widget=forms.TextInput(
            attrs={
                "class": "champ",
                "autocomplete": "off",
                "autocapitalize": "characters",
                "spellcheck": "false",
                "placeholder": "Ex. SAUMON42",
            }
        ),
    )

    def clean_code(self):
        code = "".join(c for c in self.cleaned_data["code"].upper() if c not in " -")
        if len(code) != 8 or not (code.isascii() and code.isalnum()):
            raise forms.ValidationError(
                "Un code d'invitation compte 8 lettres et chiffres, par exemple SAUMON42."
            )
        return code
