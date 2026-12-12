"""
gestion/pricing.py — Calcul du pricing à partir du journal AppelIA (spec §10, O6).

Les chiffres viennent des appels RÉELS (jamais d'estimation en dur) :
  - G = coût moyen d'une génération d'enquête réussie ;
  - Q = coût moyen d'une question réussie ;
  - facteur d'échecs = coût total / coût des appels réussis (un appel raté,
    par exemple une réponse invalide puis un second essai, coûte aussi) ;
  - partie type d'un palier = (G + questions_par_partie × Q) × facteur ;
  - mois maximal = parties_par_mois × partie type (le pire cas pour nous) ;
  - marge = prix mensuel − mois maximal (négative = on perd de l'argent).

Les appels du faux fournisseur (modèle « faux/… », coût 0) sont ignorés :
ils feraient baisser les moyennes.

Montants du journal en dollars (facturation OpenRouter), convertis en euros
avec le taux du tableau de bord (gestion/taux.py).
Utilisé par la commande `python manage.py calcul_pricing` (pour le rapport).
"""

from dataclasses import dataclass
from decimal import Decimal

from django.db.models import Avg, Count, Q, Sum

from comptes.models import Palier
from ia.models import AppelIA

from .taux import taux_du_jour

ZERO = Decimal("0")


@dataclass
class LignePalier:
    nom: str
    prix_mensuel_eur: Decimal
    parties_par_mois: int
    questions_par_partie: int
    cout_partie_eur: Decimal
    cout_mois_max_eur: Decimal
    marge_eur: Decimal


@dataclass
class Pricing:
    nb_generations: int
    nb_questions: int
    cout_moyen_generation_eur: Decimal
    cout_moyen_question_eur: Decimal
    facteur_echecs: Decimal
    usd_pour_1_eur: Decimal
    paliers: list[LignePalier]

    @property
    def donnees_suffisantes(self) -> bool:
        """Au moins une génération et une question réussies : sinon G ou Q vaut 0."""
        return self.nb_generations > 0 and self.nb_questions > 0


def calculer(usd_pour_1_eur: Decimal | None = None) -> Pricing:
    """Calcule le pricing de chaque palier à partir de tout le journal AppelIA."""
    if usd_pour_1_eur is None:
        usd_pour_1_eur = Decimal(str(taux_du_jour()["usd_pour_1_eur"]))

    appels = AppelIA.objects.exclude(modele__startswith="faux/")
    reussis = appels.filter(succes=True).aggregate(
        g=Avg("cout_usd", filter=Q(type=AppelIA.Type.GENERATION)),
        q=Avg("cout_usd", filter=Q(type=AppelIA.Type.INTERROGATOIRE)),
        nb_g=Count("id", filter=Q(type=AppelIA.Type.GENERATION)),
        nb_q=Count("id", filter=Q(type=AppelIA.Type.INTERROGATOIRE)),
        cout=Sum("cout_usd"),
    )
    cout_total = appels.aggregate(t=Sum("cout_usd"))["t"] or ZERO
    cout_reussis = reussis["cout"] or ZERO
    facteur = (cout_total / cout_reussis) if cout_reussis else Decimal("1")

    g_eur = (reussis["g"] or ZERO) / usd_pour_1_eur
    q_eur = (reussis["q"] or ZERO) / usd_pour_1_eur

    lignes = []
    for palier in Palier.objects.all():
        partie = (g_eur + palier.questions_par_partie * q_eur) * facteur
        mois_max = palier.parties_par_mois * partie
        lignes.append(
            LignePalier(
                nom=palier.nom,
                prix_mensuel_eur=palier.prix_mensuel_eur,
                parties_par_mois=palier.parties_par_mois,
                questions_par_partie=palier.questions_par_partie,
                cout_partie_eur=partie,
                cout_mois_max_eur=mois_max,
                marge_eur=palier.prix_mensuel_eur - mois_max,
            )
        )

    return Pricing(
        nb_generations=reussis["nb_g"],
        nb_questions=reussis["nb_q"],
        cout_moyen_generation_eur=g_eur,
        cout_moyen_question_eur=q_eur,
        facteur_echecs=facteur,
        usd_pour_1_eur=usd_pour_1_eur,
        paliers=lignes,
    )
