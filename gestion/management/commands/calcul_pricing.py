"""
python manage.py calcul_pricing — Tableau du pricing (spec §10), prêt pour le rapport.

Lit tout le journal AppelIA (gestion/pricing.py) et affiche un tableau
Markdown par palier : coût d'une partie type, coût d'un mois maximal, marge.
N'appelle jamais l'IA et ne modifie rien.
"""

from decimal import Decimal

from django.core.management.base import BaseCommand

from gestion.pricing import calculer


def euros(montant: Decimal) -> str:
    return f"{montant:.4f} €"


class Command(BaseCommand):
    help = "Calcule le pricing de chaque palier à partir des coûts réels du journal AppelIA."

    def handle(self, *args, **options):
        p = calculer()
        ecrire = self.stdout.write
        if not p.donnees_suffisantes:
            ecrire(
                self.style.WARNING(
                    "Données insuffisantes : il faut au moins une génération ET une question "
                    "réussies avec le vrai modèle (IA_FOURNISSEUR=openrouter)."
                )
            )
        ecrire(f"Taux : 1 € = {p.usd_pour_1_eur} $")
        ecrire(f"G (génération, {p.nb_generations} appels) : {euros(p.cout_moyen_generation_eur)}")
        ecrire(f"Q (question, {p.nb_questions} appels) : {euros(p.cout_moyen_question_eur)}")
        ecrire(f"Facteur d'échecs (coût total / coût réussi) : {p.facteur_echecs:.3f}")
        ecrire("")
        ecrire(
            "| Palier | Prix/mois | Parties/mois | Questions/partie "
            "| Partie type | Mois maximal | Marge |"
        )
        ecrire("|---|---|---|---|---|---|---|")
        for ligne in p.paliers:
            ecrire(
                f"| {ligne.nom} | {ligne.prix_mensuel_eur} € | {ligne.parties_par_mois} "
                f"| {ligne.questions_par_partie} | {euros(ligne.cout_partie_eur)} "
                f"| {euros(ligne.cout_mois_max_eur)} | {euros(ligne.marge_eur)} |"
            )
