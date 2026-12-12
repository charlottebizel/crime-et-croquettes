from django.shortcuts import render

from comptes.models import Palier


def accueil(request):
    """Landing page publique (template remplacé par le frontend)."""
    return render(request, "pages/accueil.html")


def legal(request):
    """Mentions légales, confidentialité, transparence IA et cookies (exigence O7).

    Page publique, sans connexion : elle est liée depuis le pied de page de toutes
    les pages. Chaque promesse qu'elle fait est reliée à sa preuve dans
    docs/fiche-legale.md.
    """
    return render(request, "pages/legal.html")


def tarifs(request):
    """Page publique des paliers (O6), lus en base : l'admin peut changer prix et quotas.

    Aucun paiement en ligne pour l'instant : c'est l'administrateur qui change
    le palier d'un joueur (pas de vente à distance, voir docs/fiche-legale.md).
    """
    return render(request, "pages/tarifs.html", {"paliers": Palier.objects.all()})
