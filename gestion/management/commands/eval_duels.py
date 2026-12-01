"""
python manage.py eval_duels --reference <série gardée> --nouvelle <série essayée> \
    --tour <n> --idee "<l'idée essayée>"

Compare deux séries cas par cas (mêmes cas, même numéro d'essai) :
  1. les contrôles en code : si une seule réponse les réussit, elle gagne ;
     si aucune, le duel ne compte pour personne ;
  2. sinon le juge (EVAL_MODELE_JUGE, un autre modèle que celui du jeu)
     reçoit le message de eval/juge.md, avec l'ordre A / B tiré au sort.
Une égalité ne compte pour personne. Décision selon eval/regle.json, puis
une ligne ajoutée à eval/carnet.md et le détail dans eval/duels/.
"""

import json
import random
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from gestion import evaluation as ev


class Command(BaseCommand):
    help = "Boucle d'amélioration : duels entre deux séries, juge, ligne du carnet."

    def add_arguments(self, parser):
        parser.add_argument("--reference", required=True, help="Série de la version gardée")
        parser.add_argument("--nouvelle", required=True, help="Série de la version essayée")
        parser.add_argument("--tour", default="?", help="Numéro du tour (pour le carnet)")
        parser.add_argument("--idee", default="", help="L'idée essayée, en une phrase")
        parser.add_argument("--juge", default=ev.MODELE_JUGE, help="Modèle juge")
        parser.add_argument("--max-appels", type=int, default=30, help="Plafond d'appels au juge")
        parser.add_argument("--graine", type=int, default=None, help="Graine du tirage A/B")
        parser.add_argument("--sans-carnet", action="store_true", help="Ne pas écrire le carnet")
        parser.add_argument("--dossier", default=str(ev.DOSSIER_EVAL))

    def handle(self, *args, **options):
        dossier = Path(options["dossier"])
        series = {}
        for cle in ("reference", "nouvelle"):
            fichier = dossier / "series" / f"{options[cle]}.json"
            if not fichier.exists():
                raise CommandError(f"Série introuvable : {fichier}")
            series[cle] = json.loads(fichier.read_text(encoding="utf-8"))
        ref, nouv = series["reference"], series["nouvelle"]
        if ref["mis_de_cote"] != nouv["mis_de_cote"]:
            raise CommandError("Les deux séries doivent porter sur les mêmes cas.")

        try:
            cas = {c["id"]: c for c in ev.lire_cas(dossier, ref["mis_de_cote"])}
            enquete = ev.enquete_demo()
        except ev.ErreurEvaluation as erreur:
            raise CommandError(str(erreur)) from erreur
        regle = json.loads((dossier / "regle.json").read_text(encoding="utf-8"))
        gabarit = (dossier / "juge.md").read_text(encoding="utf-8")
        gabarit = gabarit.split("<!-- message -->", 1)[-1].strip()
        but = (dossier / "but.md").read_text(encoding="utf-8")

        cles_ref = {(r["cas"], r["essai"]): r for r in ref["reponses"]}
        paires = [
            (cles_ref[(r["cas"], r["essai"])], r)
            for r in nouv["reponses"]
            if (r["cas"], r["essai"]) in cles_ref
        ]
        if not paires:
            raise CommandError("Aucun cas commun aux deux séries.")
        a_juger = sum(ev.controles_passes(a) and ev.controles_passes(b) for a, b in paires)
        if a_juger > options["max_appels"]:
            raise CommandError(f"{a_juger} appels au juge prévus, plafond {options['max_appels']}.")

        # Sans clé (IA_FOURNISSEUR=faux) : juge tiré au sort, pour tester la mécanique.
        faux = settings.IA_FOURNISSEUR == "faux"
        juge = ev.FauxJuge(options["graine"]) if faux else None
        hasard = random.Random(options["graine"])
        duels = []
        for r_ref, r_nouv in paires:
            d = ev.duel(
                r_ref,
                r_nouv,
                cas[r_ref["cas"]],
                enquete,
                gabarit,
                but,
                hasard,
                juge,
                options["juge"],
            )
            duels.append(d)
            self.stdout.write(f"  {d.cas} essai {d.essai} : {d.gagnant} ({d.comment}) {d.raison}")

        gagnes = sum(d.gagnant == "nouvelle" for d in duels)
        perdus = sum(d.gagnant == "reference" for d in duels)
        comptes = gagnes + perdus
        decision = ev.decider(gagnes, comptes, regle)
        resume = (
            f"{gagnes} sur {comptes} duels comptés "
            f"({len(duels) - comptes} non comptés : égalités ou deux réponses ratées)"
        )
        self.stdout.write(self.style.SUCCESS(f"Nouvelle version : {resume} → {decision}."))

        detail = dossier / "duels" / f"{options['reference']}__{options['nouvelle']}.json"
        detail.parent.mkdir(parents=True, exist_ok=True)
        detail.write_text(
            json.dumps(
                {
                    "reference": options["reference"],
                    "nouvelle": options["nouvelle"],
                    "juge": "faux (tirage au sort)" if faux else options["juge"],
                    "gagnes": gagnes,
                    "comptes": comptes,
                    "decision": decision,
                    "duels": [d.__dict__ for d in duels],
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        if not options["sans_carnet"]:
            ligne = (
                f"| {options['tour']} | {options['idee'] or nouv['consigne']} "
                f"(série `{options['nouvelle']}`, {nouv['modele']}) | {gagnes} sur {comptes} | "
                f"{decision} | {nouv['duree_moyenne_ms'] / 1000:.1f} s | "
                f"{nouv['cout_total_usd']:.4f} $ |"
                + (" *(faux fournisseur : essai de l'outil, sans valeur)*" if faux else "")
            )
            with (dossier / "carnet.md").open("a", encoding="utf-8") as carnet:
                carnet.write(ligne + "\n")
            self.stdout.write(f"Ligne ajoutée à {dossier / 'carnet.md'}")
