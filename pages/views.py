from decimal import Decimal

from django.shortcuts import render

from comptes.models import Palier
from gestion.pricing import calculer
from gestion.taux import taux_du_jour
from jeu import demo


def accueil(request):
    """Landing page publique (exigence O6, LB-013).

    Contexte :
      - paliers : les formules Free / Pro lues en base (O6 : au moins deux
        paliers, présentés aussi sur la landing) ;
      - suspect_scene : Gros Minou, suspect de l'enquête de démo, pour la
        mini-scène d'interrogatoire animée (son portrait vient de son apparence).
    """
    contexte = {"paliers": Palier.objects.all(), "suspect_scene": demo.SUSPECTS[1]}
    return render(request, "pages/accueil.html", contexte)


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

    La page montre aussi le coût IA MESURÉ de chaque palier (LB-010) : le même
    calcul que `python manage.py calcul_pricing`, lu dans le journal AppelIA.
    Chaque palier reçoit `cout_ia` (sa ligne du calcul), ou None tant que le
    journal ne contient pas au moins une génération et une question réelles :
    la page dit alors « pas encore mesuré » au lieu d'afficher 0 €.
    """
    # Taux du tableau de bord : en cache 6 h, taux de secours si l'API ne
    # répond pas. La page ne tombe donc jamais à cause du taux de change.
    taux = taux_du_jour()
    pricing = calculer(Decimal(str(taux["usd_pour_1_eur"])))
    lignes = {ligne.nom: ligne for ligne in pricing.paliers}  # nom de palier unique
    paliers = list(Palier.objects.all())
    for palier in paliers:
        palier.cout_ia = lignes.get(palier.nom) if pricing.donnees_suffisantes else None
    contexte = {"paliers": paliers, "pricing": pricing, "taux": taux}
    return render(request, "pages/tarifs.html", contexte)
