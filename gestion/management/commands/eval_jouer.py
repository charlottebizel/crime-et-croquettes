"""
python manage.py eval_jouer <nom de la série> [options]

Joue les cas de eval/cas.json avec une version de la consigne et un modèle,
et enregistre les réponses dans eval/series/<nom>.json (réponse, contrôles,
durée, prix). Voir eval/README.md et gestion/evaluation.py.

Exemples :
  python manage.py eval_jouer essai --cas cas-01 --essais 1   # 1 appel, pour lire le prix
  python manage.py eval_jouer depart --essais 2                # série de départ (20 appels)
  python manage.py eval_jouer tour1 --consigne tour1 --essais 2
  python manage.py eval_jouer gros --modele openai/gpt-6-sol --consigne tour1 --essais 1
"""

import json
from datetime import datetime

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from gestion import evaluation as ev


class Command(BaseCommand):
    help = "Boucle d'amélioration : joue les cas d'évaluation et enregistre une série."

    def add_arguments(self, parser):
        parser.add_argument("nom", help="Nom de la série (fichier eval/series/<nom>.json)")
        parser.add_argument("--consigne", default="depart", help="depart ou eval/versions/<nom>.py")
        parser.add_argument(
            "--modele", default="", help="Modèle OpenRouter (défaut : celui du jeu)"
        )
        parser.add_argument("--essais", type=int, default=2, help="Essais par cas (défaut 2)")
        parser.add_argument("--cas", action="append", default=[], help="Ne jouer que ce cas")
        parser.add_argument(
            "--mis-de-cote",
            action="store_true",
            help="Jouer les cas mis de côté (une seule fois, à la fin de la boucle)",
        )
        parser.add_argument("--max-appels", type=int, default=30, help="Plafond d'appels (30)")
        parser.add_argument("--dossier", default=str(ev.DOSSIER_EVAL), help="Dossier eval (tests)")
        parser.add_argument("--remplacer", action="store_true", help="Écraser une série existante")

    def handle(self, *args, **options):
        from pathlib import Path

        dossier = Path(options["dossier"])
        sortie = dossier / "series" / f"{options['nom']}.json"
        if sortie.exists() and not options["remplacer"]:
            raise CommandError(f"La série {sortie.name} existe déjà (--remplacer pour l'écraser).")
        try:
            tous = ev.lire_cas(dossier, options["mis_de_cote"])
            enquete = ev.enquete_demo()
            fabrique = ev.charger_version(options["consigne"], dossier)
        except ev.ErreurEvaluation as erreur:
            raise CommandError(str(erreur)) from erreur

        cas = [c for c in tous if not options["cas"] or c["id"] in options["cas"]]
        inconnus = set(options["cas"]) - {c["id"] for c in tous}
        if inconnus:
            raise CommandError(f"Cas inconnus : {', '.join(sorted(inconnus))}")
        nb_appels = len(cas) * options["essais"]
        if nb_appels > options["max_appels"]:
            raise CommandError(
                f"{nb_appels} appels prévus, plafond {options['max_appels']} : "
                "moins de cas ou d'essais, ou --max-appels plus haut (pensez au budget de 1 €)."
            )
        modele = options["modele"] or settings.IA_MODELE_INTERROGATOIRE
        self.stdout.write(
            f"Série « {options['nom']} » : {len(cas)} cas × {options['essais']} essai(s) = "
            f"{nb_appels} appel(s), modèle {modele}, consigne « {options['consigne']} », "
            f"fournisseur {settings.IA_FOURNISSEUR}."
        )

        resultats = []
        for c in cas:
            for essai in range(1, options["essais"] + 1):
                r = ev.jouer_cas(c, essai, enquete, fabrique, modele)
                resultats.append(r)
                etat = "OK" if ev.controles_passes(r) else f"contrôles ratés {r['controles']}"
                if r["erreur"]:
                    etat = f"ERREUR {r['erreur']}"
                self.stdout.write(
                    f"  {c['id']} essai {essai} : {etat}, {r['duree_ms']} ms, {r['cout_usd']:.6f} $"
                )

        total = sum(r["cout_usd"] for r in resultats)
        duree = sum(r["duree_ms"] for r in resultats) / max(len(resultats), 1)
        sortie.parent.mkdir(parents=True, exist_ok=True)
        sortie.write_text(
            json.dumps(
                {
                    "nom": options["nom"],
                    "consigne": options["consigne"],
                    "modele": modele,
                    "fournisseur": settings.IA_FOURNISSEUR,
                    "mis_de_cote": options["mis_de_cote"],
                    "date": datetime.now().isoformat(timespec="seconds"),
                    "cout_total_usd": round(total, 6),
                    "duree_moyenne_ms": round(duree),
                    "reponses": resultats,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        passes = sum(ev.controles_passes(r) for r in resultats)
        self.stdout.write(
            self.style.SUCCESS(
                f"Écrit : {sortie}. Contrôles passés : {passes}/{len(resultats)}. "
                f"Coût : {total:.6f} $ ({total / max(len(resultats), 1):.6f} $ par appel). "
                f"Durée moyenne : {duree / 1000:.1f} s."
            )
        )
