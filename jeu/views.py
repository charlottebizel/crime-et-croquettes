"""
jeu/views.py — Pages du jeu.

Depuis la décision D-001, l'écran de partie est une application Vue :
la vue Django ne renvoie qu'une « coquille » (templates/jeu/partie.html)
avec l'adresse de l'API à lire. Les données arrivent ensuite en JSON
(jeu/api.py).

Accès (spec §8) : les vraies parties exigent d'être connecté ET de participer
à la partie. Une partie d'un autre joueur répond 404, comme si elle
n'existait pas (on ne révèle pas son existence). Une partie que le joueur a
retirée de sa liste (LB-015) répond 404 aussi.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from ia.erreurs import ErreurIA

from . import demo, services
from .forms import NouvelleEnqueteForm, RejoindreForm
from .models import Partie
from .services import assurer_fiche

# Erreurs de l'IA pendant la génération (spec §7.5) : message pour le joueur.
# Le détail technique reste dans le journal AppelIA.
ERREURS_GENERATION = {
    "delai": "L'auteur de l'enquête met trop de temps à écrire. Réessayez dans un instant.",
    "panne": "Le service d'IA est momentanément indisponible. Réessayez un peu plus tard, "
    "ou jouez l'enquête de démonstration.",
    "credit": "Le crédit IA du jeu est épuisé : la création d'enquêtes est suspendue. "
    "Vos parties en cours restent accessibles.",
    "invalide": "L'enquête écrite par l'IA était incohérente, même au second essai. "
    "Réessayez, éventuellement avec un autre thème.",
}


@ensure_csrf_cookie
def partie_demo(request):
    """Écran de partie de démonstration (publique, sans base de données ni IA).

    ensure_csrf_cookie : pose le cookie « csrftoken », que le frontend Vue
    renverra dans l'en-tête X-CSRFToken de ses requêtes POST (exigé par
    Django pour toute écriture).
    """
    return render(
        request,
        "jeu/partie.html",
        {
            "titre_page": demo.TITRE,
            "url_api": reverse("api_jeu:partie_demo"),
            "mode_demo": True,
        },
    )


@login_required
def liste(request, form_rejoindre=None):
    """« Mes parties » : les enquêtes du joueur connecté, la plus récente d'abord.

    Contient aussi le formulaire « Rejoindre une enquête » (LB-012). Quand
    `rejoindre` refuse un code, elle rappelle cette vue avec le formulaire
    rempli : le message d'erreur s'affiche et le code tapé reste dans le champ.
    """
    participations = (
        services.participations_visibles(request.user)
        .select_related("partie__enquete", "partie__hote")
        .order_by("-partie__cree_le")
    )
    return render(
        request,
        "jeu/liste.html",
        {
            "participations": participations,
            "form_rejoindre": form_rejoindre or RejoindreForm(),
            "joueurs_max": services.JOUEURS_MAX,
        },
    )


@login_required
@require_POST
def rejoindre(request):
    """POST /parties/rejoindre/ — rejoindre une partie avec son code (spec §4 étape 3, LB-012).

    Code valide : le joueur est ajouté (Participation + 15 cases de fiche) et
    redirigé vers la partie. Déjà inscrit : simple redirection. Refus (code
    inconnu, partie terminée ou complète) : « Mes parties » revient avec le
    message et la saisie conservée.
    """
    formulaire = RejoindreForm(request.POST)
    if formulaire.is_valid():
        try:
            partie, etat = services.rejoindre_partie(request.user, formulaire.cleaned_data["code"])
        except services.ErreurJeu as refus:
            formulaire.add_error("code", str(refus))
        else:
            if etat == services.REJOINT:
                messages.success(
                    request,
                    f"Vous avez rejoint l'enquête de {partie.hote.username}. Bonne chance, agent !",
                )
            elif etat == services.REVENU:
                messages.success(request, "L'enquête est revenue dans vos dossiers.")
            else:
                messages.info(request, "Vous participez déjà à cette enquête.")
            return redirect("jeu:partie", pk=partie.pk)
    return liste(request, form_rejoindre=formulaire)


@login_required
@ensure_csrf_cookie
def partie(request, pk):
    """Écran d'une vraie partie : la même application Vue que la démo,
    branchée sur /api/parties/<pk>/."""
    # Les deux conditions dans le même filter() portent sur la MÊME participation.
    partie = get_object_or_404(
        Partie.objects.select_related("enquete"),
        pk=pk,
        participations__joueur=request.user,
        participations__masquee_le__isnull=True,
    )
    assurer_fiche(partie, request.user)  # par sécurité : 15 cases pour ce joueur
    return render(
        request,
        "jeu/partie.html",
        {
            "titre_page": partie.enquete.titre,
            "url_api": reverse("api_jeu:partie", args=[partie.pk]),
            "mode_demo": False,
        },
    )


@login_required
def nouvelle(request):
    """Créer une enquête (spec §4 étape 1) : thème + difficulté → génération IA → partie.

    GET : le formulaire, avec le nombre d'enquêtes encore possibles ce mois-ci.
    POST valide : services.creer_partie, puis redirection vers l'écran de jeu.
    Refus (quota, thème trop sombre) ou erreur IA : le formulaire revient avec un
    message clair et la saisie conservée (O5), jamais de stack trace. Pour un
    thème trop sombre, `suggestions` donne trois idées de thèmes à la place.
    """
    suggestions = []  # idées de thèmes, si le thème tapé est trop sombre
    if request.method == "POST":
        formulaire = NouvelleEnqueteForm(request.POST)
        if formulaire.is_valid():
            try:
                partie = services.creer_partie(
                    request.user,
                    formulaire.cleaned_data["theme"],
                    formulaire.cleaned_data["difficulte"],
                )
            except services.ThemeTropSombre as refus:
                formulaire.add_error(None, str(refus))
                suggestions = refus.suggestions
            except services.ErreurJeu as refus:
                formulaire.add_error(None, str(refus))
            except ErreurIA as erreur:
                message = ERREURS_GENERATION.get(erreur.type_erreur, ERREURS_GENERATION["panne"])
                formulaire.add_error(None, message)
            else:
                messages.success(request, "Votre enquête est prête. À vous de jouer, inspecteur !")
                return redirect("jeu:partie", pk=partie.pk)
    else:
        formulaire = NouvelleEnqueteForm()

    maximum = services.parties_max(request.user)
    restantes = max(0, maximum - services.parties_ce_mois(request.user))
    return render(
        request,
        "jeu/nouvelle.html",
        {
            "form": formulaire,
            "parties_restantes": restantes,
            "parties_max": maximum,
            "suggestions": suggestions,
        },
    )


@login_required
@require_POST
def retirer(request, pk):
    """« Retirer de ma liste » (LB-015) : la partie disparaît de « Mes parties »
    pour ce joueur seulement. Rien n'est effacé (voir services.retirer_partie).

    La page demande confirmation dans une fenêtre ; pour une partie en cours,
    le serveur exige en plus le champ `confirmer`, au cas où la fenêtre serait
    contournée.
    """
    participation = get_object_or_404(
        services.participations_visibles(request.user).select_related("partie__enquete"),
        partie_id=pk,
    )
    try:
        services.retirer_partie(participation, confirme=request.POST.get("confirmer") == "1")
    except services.ErreurJeu as refus:
        messages.error(request, str(refus))
    else:
        titre = participation.partie.enquete.titre
        messages.success(request, f"« {titre} » a été retirée de votre liste.")
    return redirect("jeu:liste")
