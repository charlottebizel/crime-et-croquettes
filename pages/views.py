from django.shortcuts import render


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
