from django.shortcuts import render

from comptes.models import Palier


def accueil(request):
    """Landing page publique (template remplacé par le frontend)."""
    return render(request, "pages/accueil.html")


def tarifs(request):
    """Page publique des paliers (O6), lus en base : l'admin peut changer prix et quotas.

    Aucun paiement en ligne pour l'instant : c'est l'administrateur qui change
    le palier d'un joueur (pas de vente à distance, voir docs/fiche-legale.md).
    """
    return render(request, "pages/tarifs.html", {"paliers": Palier.objects.all()})
