"""
jeu/services.py — Règles du jeu, sans HTTP (les vues appellent ces fonctions).

Pour l'instant :
  - poser une question à un suspect (spec §4, étape 4), avec le quota
    `questions_par_partie` du palier de l'hôte ;
  - créer la fiche de déduction d'un joueur (spec §3.4, 15 cases) ;
  - rejoindre une partie avec son code d'invitation (spec §4, étape 3),
    JOUEURS_MAX enquêteurs au plus (LB-012) ;
  - créer une partie : tirage de la solution, génération de l'enquête par
    l'IA, puis lancement (spec §4, étapes 1 et 2), avec le quota
    `parties_par_mois` du palier vérifié AVANT l'appel ;
  - donner un avis et une note sur une entrée du carnet (spec §4, étape 6) ;
  - faire tourner une case de la fiche (inconnu → barré → validé → inconnu) ;
  - tirer une pièce à conviction (spec §4, étape 5), avec le plafond
    `cartes_par_partie` du palier de l'hôte (LB-009) ;
  - accuser (spec §4, étape 7) : accusation juste → partie gagnée ; fausse →
    le joueur est éliminé, la partie est perdue quand tous se sont trompés
    (décision D-002, LB-011) ;
  - retirer une partie de « Mes parties » sans l'effacer (LB-015).
Accuser, tirer une carte, annoter et retirer n'appellent jamais l'IA : elles ne coûtent rien.

Les refus (saisie, partie terminée, quota) lèvent une ErreurJeu : la vue
API la traduit en réponse JSON (type + message pour le joueur, spec §5.4).
ErreurJeu hérite de ValueError, donc le code qui attrapait ValueError
continue de fonctionner.
"""

import secrets
from dataclasses import dataclass, field

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from ia import services as ia_services
from ia.erreurs import ErreurIA

from . import themes
from .models import (
    Accusation,
    AvisCarnet,
    CartePreuve,
    CarteTiree,
    CaseFiche,
    Enquete,
    EntreeCarnet,
    EtatSuspect,
    Lieu,
    Message,
    Objet,
    Participation,
    Partie,
    Suspect,
)

QUESTION_MAX = 300
JOUEURS_MAX = 6  # enquêteurs par partie, hôte compris (comme au Cluedo ; LB-012)
THEME_MAX = 60  # Enquete.theme
NOTE_MAX = 200  # AvisCarnet.note
AVIS_POSSIBLES = {"", *AvisCarnet.Avis.values}  # "" = retirer son avis

# Fiche de déduction : l'état d'une case tourne à chaque clic (spec §5.4).
ETAT_SUIVANT = {
    CaseFiche.Etat.INCONNU: CaseFiche.Etat.BARRE,
    CaseFiche.Etat.BARRE: CaseFiche.Etat.VALIDE,
    CaseFiche.Etat.VALIDE: CaseFiche.Etat.INCONNU,
}


class ErreurJeu(ValueError):
    """Action refusée par les règles du jeu. Le message est écrit pour le joueur."""

    type_erreur = "saisie"


class SaisieInvalide(ErreurJeu):
    """Question vide ou trop longue."""

    type_erreur = "saisie"


class ThemeTropSombre(SaisieInvalide):
    """Thème violent ou choquant (jeu/themes.py) : refusé AVANT l'appel à l'IA.

    `suggestions` : trois idées de thèmes que l'écran propose à la place.
    """

    def __init__(self, suggestions: list[str]):
        super().__init__(
            "Ce thème risque d'effrayer nos petits chats ! Ici, personne n'est blessé : "
            "choisissez une affaire plus légère, par exemple une de ces idées."
        )
        self.suggestions = suggestions


class ActionInterdite(ErreurJeu):
    """Partie terminée, élément d'une autre enquête…"""

    type_erreur = "interdit"


class QuotaAtteint(ErreurJeu):
    """Le palier de l'hôte ne permet plus de questions dans cette partie (O4)."""

    type_erreur = "quota"


def questions_max(partie) -> int:
    """Nombre de questions autorisées : palier de l'HÔTE (spec §6.6)."""
    return partie.hote.profil.palier.questions_par_partie


@dataclass
class ResultatQuestion:
    question: Message
    reponse: Message
    entrees: list[EntreeCarnet] = field(default_factory=list)


def interroger_suspect(partie, suspect, question: str, joueur, fournisseur=None):
    """Pose `question` à `suspect` et enregistre le résultat dans la partie.

    En cas d'ErreurIA (réponse invalide, fournisseur en échec…), l'erreur est
    relancée et RIEN n'est enregistré dans la partie (ni la question, ni le
    compteur) ; seul l'AppelIA raté reste dans le journal (spec §7.5).

    La vue doit déjà avoir vérifié que `joueur` participe à `partie`.
    """
    question = question.strip()
    if not question:
        raise SaisieInvalide("Écrivez votre question avant de l'envoyer.")
    if len(question) > QUESTION_MAX:
        raise SaisieInvalide(f"Votre question est trop longue ({QUESTION_MAX} caractères maximum).")
    if partie.statut != Partie.Statut.EN_COURS:
        raise ActionInterdite("Cette enquête est terminée : les suspects ne répondent plus.")
    if suspect.enquete_id != partie.enquete_id:
        raise ActionInterdite("Ce suspect n'appartient pas à cette enquête.")
    # Quota vérifié AVANT l'appel IA : une question refusée ne coûte rien.
    maximum = questions_max(partie)
    if partie.questions_posees >= maximum:
        raise QuotaAtteint(
            f"Vous avez posé vos {maximum} questions pour cette enquête. "
            "Il est temps de relire le carnet et de désigner le coupable !"
        )

    etat = EtatSuspect.objects.get(partie=partie, suspect=suspect)

    # Appel IA (journalisé). Lève ErreurIA en cas d'échec.
    donnees, appel = ia_services.interroger(
        partie=partie,
        suspect=suspect,
        question=question,
        stress=etat.stress,
        utilisateur=joueur,
        fournisseur=fournisseur,
    )

    # Tout ou rien : si une écriture échoue, aucune n'est gardée.
    with transaction.atomic():
        message_question = Message.objects.create(
            partie=partie, suspect=suspect, auteur=joueur, est_suspect=False, texte=question
        )
        message_reponse = Message.objects.create(
            partie=partie,
            suspect=suspect,
            est_suspect=True,
            texte=donnees["reponse"],
            stress_avant=etat.stress,
            stress_apres=donnees["stress"],
            appel_ia=appel,
        )
        etat.stress = donnees["stress"]
        etat.save(update_fields=["stress"])

        entrees = []
        for indice in donnees["indices"]:
            entree = EntreeCarnet.objects.create(
                partie=partie,
                type=EntreeCarnet.Type.TEMOIGNAGE,
                suspect_source=suspect,
                message=message_reponse,
                texte=indice["texte"],
            )
            entree.liens_suspects.set(indice["suspects"])
            entree.liens_objets.set(indice["objets"])
            entree.liens_lieux.set(indice["lieux"])
            entrees.append(entree)

        # F() : incrément fait par la base, sûr même si deux joueurs posent
        # une question au même moment. Le filtre `__lt` revérifie le quota
        # au moment d'écrire : si l'autre joueur a pris la dernière question
        # pendant l'appel IA, rien n'est mis à jour → on annule tout.
        mis_a_jour = Partie.objects.filter(pk=partie.pk, questions_posees__lt=maximum).update(
            questions_posees=F("questions_posees") + 1
        )
        if not mis_a_jour:
            raise QuotaAtteint(
                f"La dernière des {maximum} questions vient d'être posée par un autre enquêteur."
            )
    partie.refresh_from_db(fields=["questions_posees"])

    return ResultatQuestion(question=message_question, reponse=message_reponse, entrees=entrees)


def assurer_fiche(partie, joueur) -> None:
    """Crée les 15 cases de la fiche de déduction de `joueur` si elles manquent.

    Spec §3.4 : une case par suspect, objet et lieu de l'enquête, état
    « inconnu ». Sans danger si on l'appelle plusieurs fois (les cases déjà
    présentes ne sont pas recréées) : on l'appelle au lancement de la partie,
    quand un joueur la rejoint, et par sécurité avant d'afficher la fiche.
    """
    existantes = CaseFiche.objects.filter(partie=partie, joueur=joueur)
    deja = {
        (case.suspect_id, case.objet_id, case.lieu_id)
        for case in existantes.only("suspect_id", "objet_id", "lieu_id")
    }
    enquete = partie.enquete
    a_creer = []
    for suspect in enquete.suspects.all():
        if (suspect.pk, None, None) not in deja:
            a_creer.append(CaseFiche(partie=partie, joueur=joueur, suspect=suspect))
    for objet in enquete.objets.all():
        if (None, objet.pk, None) not in deja:
            a_creer.append(CaseFiche(partie=partie, joueur=joueur, objet=objet))
    for lieu in enquete.lieux.all():
        if (None, None, lieu.pk) not in deja:
            a_creer.append(CaseFiche(partie=partie, joueur=joueur, lieu=lieu))
    CaseFiche.objects.bulk_create(a_creer)


# --- Rejoindre une partie avec son code (spec §4, étape 3 ; LB-012) -------------


# Ce que `rejoindre_partie` a fait (la vue choisit son message d'après lui).
REJOINT = "nouveau"  # nouvelle participation
DEJA_INSCRIT = "deja"  # il y participait déjà
REVENU = "revenu"  # il l'avait retirée de sa liste (LB-015) : elle y revient


def rejoindre_partie(joueur, code: str) -> tuple[Partie, str]:
    """Ajoute `joueur` à la partie du code d'invitation `code`.

    Renvoie (partie, etat), etat = REJOINT, DEJA_INSCRIT ou REVENU. S'il y
    participait déjà, rien n'est recréé ; s'il l'avait retirée de sa liste,
    elle y revient (sinon le lien mènerait à une page 404).
    Refus (ErreurJeu) : code inconnu, partie terminée, partie complète
    (JOUEURS_MAX). Le code arrive déjà nettoyé par RejoindreForm ; on le
    renettoie par sécurité (défense en profondeur).
    """
    code = (code or "").strip().upper()
    with transaction.atomic():
        # Verrou sur la partie : deux joueurs qui rejoignent en même temps ne
        # peuvent pas dépasser JOUEURS_MAX à eux deux.
        partie = (
            Partie.objects.select_for_update()
            .select_related("enquete", "hote")
            .filter(code_invitation=code)
            .first()
        )
        if partie is None:
            raise SaisieInvalide(
                "Aucune enquête ne correspond à ce code. Vérifiez-le et réessayez."
            )
        deja = partie.participations.filter(joueur=joueur).first()
        if deja is not None:
            if deja.masquee_le is None:
                return partie, DEJA_INSCRIT
            deja.masquee_le = None
            deja.save(update_fields=["masquee_le"])
            return partie, REVENU
        if partie.statut != Partie.Statut.EN_COURS:
            raise ActionInterdite("Cette enquête est terminée : on ne peut plus la rejoindre.")
        if partie.participations.count() >= JOUEURS_MAX:
            raise ActionInterdite(
                f"Cette enquête est complète ({JOUEURS_MAX} enquêteurs au maximum)."
            )
        # get_or_create + contrainte unique (partie, joueur) : jamais de doublon.
        Participation.objects.get_or_create(
            partie=partie, joueur=joueur, defaults={"role": Participation.Role.JOUEUR}
        )
        assurer_fiche(partie, joueur)  # ses 15 cases de fiche (spec §3.4)
    return partie, REJOINT


def _partie_en_cours(partie) -> None:
    if partie.statut != Partie.Statut.EN_COURS:
        raise ActionInterdite("Cette enquête est terminée : le dossier est classé.")


def donner_avis(entree, joueur, avis, note=None) -> AvisCarnet:
    """Enregistre l'avis (et, si fournie, la note) de `joueur` sur une entrée du carnet.

    L'avis est personnel (spec §3.4) : chaque joueur a au plus un AvisCarnet
    par entrée. `note=None` garde la note déjà écrite.
    La vue doit déjà avoir vérifié que `joueur` participe à la partie de l'entrée.
    """
    if not isinstance(avis, str) or avis not in AVIS_POSSIBLES:
        raise SaisieInvalide("Choisissez un avis : fiable, douteux ou faux.")
    if note is not None:
        if not isinstance(note, str):
            raise SaisieInvalide("La note doit être un texte.")
        note = note.strip()
        if len(note) > NOTE_MAX:
            raise SaisieInvalide(f"Votre note est trop longue ({NOTE_MAX} caractères maximum).")
    _partie_en_cours(entree.partie)

    avis_carnet, _ = AvisCarnet.objects.get_or_create(entree=entree, joueur=joueur)
    avis_carnet.avis = avis
    if note is not None:
        avis_carnet.note = note
    avis_carnet.save()
    return avis_carnet


def tourner_case(case) -> CaseFiche:
    """Passe la case de la fiche à l'état suivant (inconnu → barré → validé → inconnu).

    La vue doit déjà avoir vérifié que la case appartient au joueur connecté.
    """
    _partie_en_cours(case.partie)
    case.etat = ETAT_SUIVANT.get(case.etat, CaseFiche.Etat.INCONNU)
    case.save(update_fields=["etat"])
    return case


# --- Tirer une pièce à conviction (spec §4, étape 5 ; LB-009) -------------------


def cartes_max(partie) -> int:
    """Nombre de cartes qu'on peut tirer dans la partie (spec §6.6).

    Plafond du palier de l'HÔTE (exigence O4), sans dépasser le nombre de
    cartes que contient l'enquête. Seule règle du plafond : lecture.compteurs
    l'utilise aussi, pour que l'écran et le serveur disent toujours la même chose.
    """
    return min(partie.hote.profil.palier.cartes_par_partie, partie.enquete.cartes.count())


@dataclass
class ResultatCarte:
    carte: CartePreuve
    entree: EntreeCarnet


def tirer_carte(partie, joueur) -> ResultatCarte:
    """Tire la prochaine pièce à conviction de la partie et l'ajoute au carnet.

    Le paquet est commun à la partie : n'importe quel participant tire la
    prochaine carte par `ordre` qui n'a pas encore été tirée. On enregistre
    une CarteTiree (qui a tiré, quand) et une EntreeCarnet de type « preuve »,
    reliée aux mêmes suspect, objet ou lieu que la carte. Aucun appel à l'IA.

    La vue doit déjà avoir vérifié que `joueur` participe à `partie`.
    """
    with transaction.atomic():
        # Verrou sur la ligne de la partie jusqu'à la fin de la transaction :
        # si deux joueurs cliquent en même temps, le second attend que le
        # premier ait fini, puis voit sa carte comme déjà tirée. Sans ce
        # verrou, les deux pourraient choisir la même carte.
        # of=("self",) : on ne verrouille QUE la ligne de la partie. Le profil de
        # l'hôte arrive par une jointure externe (LEFT OUTER JOIN), et PostgreSQL
        # refuse « FOR UPDATE » sur le côté nullable d'une telle jointure : sans
        # `of`, chaque tirage plantait en production (erreur 500). SQLite ignore
        # le verrou, c'est pourquoi les tests ne le voyaient pas.
        partie = (
            Partie.objects.select_for_update(of=("self",))
            .select_related("enquete", "hote__profil__palier")
            .get(pk=partie.pk)
        )
        _partie_en_cours(partie)

        maximum = cartes_max(partie)
        deja_tirees = list(partie.cartes_tirees.values_list("carte_id", flat=True))
        if len(deja_tirees) >= maximum:
            raise QuotaAtteint(
                f"Les {maximum} pièces à conviction autorisées pour cette enquête "
                "ont déjà été tirées. "
                "Relisez le carnet et désignez le coupable !"
            )

        # Prochaine carte non tirée (CartePreuve est triée par `ordre`).
        carte = (
            partie.enquete.cartes.exclude(pk__in=deja_tirees)
            .select_related("suspect", "objet", "lieu")
            .first()
        )
        CarteTiree.objects.create(partie=partie, carte=carte, tiree_par=joueur)
        entree = EntreeCarnet.objects.create(
            partie=partie, type=EntreeCarnet.Type.PREUVE, carte=carte, texte=carte.texte
        )
        # Une carte pointe vers un suspect, un objet ou un lieu (ou plusieurs) :
        # l'entrée du carnet porte les mêmes liens, comme dans charger_demo.
        if carte.suspect:
            entree.liens_suspects.add(carte.suspect)
        if carte.objet:
            entree.liens_objets.add(carte.objet)
        if carte.lieu:
            entree.liens_lieux.add(carte.lieu)

    return ResultatCarte(carte=carte, entree=entree)


# --- Accuser (spec §4, étape 7 ; décision D-002 ; LB-011) -----------------------


def est_elimine(partie, joueur) -> bool:
    """Vrai si `joueur` a déjà fait une fausse accusation dans `partie` (D-002)."""
    return Accusation.objects.filter(partie=partie, joueur=joueur, correcte=False).exists()


def tous_elimines(partie) -> bool:
    """Vrai si chaque joueur ENCORE PRÉSENT s'est trompé au moins une fois (D-002).

    Les joueurs qui ont retiré la partie de leur liste (LB-015) ne comptent
    pas : ils ne peuvent plus accuser, la partie ne doit pas les attendre.
    Faux s'il ne reste personne (rien à décider).
    """
    presents = set(
        partie.participations.filter(masquee_le__isnull=True).values_list("joueur_id", flat=True)
    )
    elimines = set(partie.accusations.filter(correcte=False).values_list("joueur_id", flat=True))
    return bool(presents) and presents <= elimines


def peut_accuser(partie, joueur) -> bool:
    """Le joueur peut accuser : partie en cours et pas encore éliminé."""
    return partie.statut == Partie.Statut.EN_COURS and not est_elimine(partie, joueur)


def accuser(partie, joueur, suspect_id, objet_id, lieu_id) -> Accusation:
    """Enregistre l'accusation de `joueur` et applique la règle D-002.

    - Juste : la partie est gagnée, pour tous ses joueurs (statut « gagnee »).
    - Fausse : CE joueur est éliminé (il ne peut plus accuser), la partie
      continue pour les autres. Quand tous les joueurs se sont trompés, la
      partie est perdue (statut « perdue »).
    Aucun appel à l'IA : la comparaison se fait avec la solution en base.

    La vue doit déjà avoir vérifié que `joueur` participe à `partie`.
    """
    enquete = partie.enquete
    suspect = Suspect.objects.filter(pk=suspect_id, enquete=enquete).first()
    objet = Objet.objects.filter(pk=objet_id, enquete=enquete).first()
    lieu = Lieu.objects.filter(pk=lieu_id, enquete=enquete).first()
    if suspect is None or objet is None or lieu is None:
        raise SaisieInvalide("Choisissez un suspect, un objet et un lieu de cette enquête.")

    with transaction.atomic():
        # Verrou sur la partie : si deux joueurs accusent en même temps, le
        # second attend la fin du premier et voit la partie déjà terminée.
        partie = Partie.objects.select_for_update().select_related("enquete").get(pk=partie.pk)
        if partie.statut != Partie.Statut.EN_COURS:
            raise ActionInterdite("Cette enquête est terminée : le dossier est classé.")
        if est_elimine(partie, joueur):
            raise ActionInterdite(
                "Vous avez déjà accusé à tort : vous ne pouvez plus accuser dans cette enquête."
            )

        enquete = partie.enquete
        correcte = (
            suspect.pk == enquete.coupable_id
            and objet.pk == enquete.objet_crime_id
            and lieu.pk == enquete.lieu_crime_id
        )
        accusation = Accusation.objects.create(
            partie=partie,
            joueur=joueur,
            suspect=suspect,
            objet=objet,
            lieu=lieu,
            correcte=correcte,
        )

        if correcte:
            partie.statut = Partie.Statut.GAGNEE
        else:
            # Perdue quand chaque joueur encore présent s'est trompé au moins une fois.
            if tous_elimines(partie):
                partie.statut = Partie.Statut.PERDUE
        if partie.statut != Partie.Statut.EN_COURS:
            partie.terminee_le = timezone.now()
            partie.save(update_fields=["statut", "terminee_le"])

    return accusation


# --- Créer une partie (spec §4, étapes 1 et 2) ---------------------------------


def parties_ce_mois(joueur) -> int:
    """Parties créées (hébergées) par `joueur` depuis le 1er du mois.

    Même calcul que le tableau de bord des coûts (gestion/statistiques.py).
    Une génération ratée ne crée pas de partie : elle ne compte pas.
    """
    debut_mois = timezone.localdate().replace(day=1)
    return Partie.objects.filter(hote=joueur, cree_le__date__gte=debut_mois).count()


def parties_max(joueur) -> int:
    """Nombre de parties autorisées par mois : palier du joueur (O4)."""
    return joueur.profil.palier.parties_par_mois


def tirer_solution() -> tuple[int, int, int]:
    """Index (0 à 4) du coupable, de l'objet et du lieu, tirés au hasard par le code."""
    return secrets.randbelow(5), secrets.randbelow(5), secrets.randbelow(5)


def lancer_partie(enquete, hote) -> Partie:
    """Spec §4 étape 2 : Partie, Participation de l'hôte, 5 EtatSuspect, 15 CaseFiche."""
    partie = Partie.objects.create(enquete=enquete, hote=hote)
    Participation.objects.create(partie=partie, joueur=hote, role=Participation.Role.HOTE)
    EtatSuspect.objects.bulk_create(
        EtatSuspect(partie=partie, suspect=suspect, stress=suspect.stress_initial)
        for suspect in enquete.suspects.all()
    )
    assurer_fiche(partie, hote)
    return partie


def _remplir_enquete(enquete, donnees: dict, solution: tuple[int, int, int], appel) -> None:
    """Enregistre l'enquête validée (ia/validation.py) et sa solution."""
    suspects = [
        Suspect.objects.create(enquete=enquete, numero=i + 1, **s)
        for i, s in enumerate(donnees["suspects"])
    ]
    objets = [Objet.objects.create(enquete=enquete, **o) for o in donnees["objets"]]
    lieux = [Lieu.objects.create(enquete=enquete, **lieu) for lieu in donnees["lieux"]]
    elements = {"suspect": suspects, "objet": objets, "lieu": lieux}
    for i, carte in enumerate(donnees["cartes"]):
        CartePreuve.objects.create(
            enquete=enquete,
            code=f"A{i + 1}",
            titre=carte["titre"],
            texte=carte["texte"],
            ordre=i + 1,  # l'IA les a classées de la moins à la plus révélatrice
            **{carte["type"]: elements[carte["type"]][carte["index"]]},
        )
    coupable, objet, lieu = solution
    enquete.titre = donnees["titre"]
    enquete.synopsis = donnees["synopsis"]
    enquete.coupable = suspects[coupable]
    enquete.objet_crime = objets[objet]
    enquete.lieu_crime = lieux[lieu]
    enquete.appel_ia = appel
    enquete.statut = Enquete.Statut.PRETE
    enquete.save()


def creer_partie(joueur, theme: str, difficulte: str, fournisseur=None, solution=None) -> Partie:
    """Crée une enquête avec l'IA puis lance la partie, dont `joueur` est l'hôte.

    Ordre (spec §4) : saisie → thème trop sombre (jeu/themes.py, refus avec
    trois idées) → quota `parties_par_mois` (AVANT l'appel : un
    refus ne coûte rien) → tirage de la solution → génération (1 nouvel essai
    si la réponse est invalide) → enregistrement de l'enquête et de la partie.
    En cas d'ErreurIA, l'enquête reste en base avec le statut `erreur` (trace)
    et l'erreur est relancée pour que la vue affiche un message clair.
    `solution` sert aux tests (sinon : tirage au hasard).
    """
    theme = theme.strip() if isinstance(theme, str) else ""
    if not theme:
        raise SaisieInvalide("Choisissez un thème pour votre enquête.")
    if len(theme) > THEME_MAX:
        raise SaisieInvalide(f"Le thème est trop long ({THEME_MAX} caractères maximum).")
    if difficulte not in Enquete.Difficulte.values:
        raise SaisieInvalide("Choisissez une difficulté : facile, normal ou difficile.")
    # Thème trop sombre : refusé ici, avant le quota et avant l'IA (aucun coût).
    if themes.mot_sombre(theme):
        raise ThemeTropSombre(themes.suggestions())
    maximum = parties_max(joueur)
    if parties_ce_mois(joueur) >= maximum:
        raise QuotaAtteint(
            f"Vous avez créé vos {maximum} enquêtes de ce mois-ci. "
            "Revenez le mois prochain, ou passez au palier supérieur."
        )

    solution = solution or tirer_solution()
    enquete = Enquete.objects.create(
        titre="Enquête en cours d'écriture…",
        theme=theme,
        difficulte=difficulte,
        creee_par=joueur,
        statut=Enquete.Statut.GENERATION,
    )
    try:
        donnees, appel = ia_services.generer_enquete(
            theme=theme,
            difficulte=difficulte,
            solution=solution,
            utilisateur=joueur,
            fournisseur=fournisseur,
        )
    except ErreurIA:
        enquete.statut = Enquete.Statut.ERREUR
        enquete.save(update_fields=["statut"])
        raise

    with transaction.atomic():
        _remplir_enquete(enquete, donnees, solution, appel)
        partie = lancer_partie(enquete, joueur)
        # Le journal relie l'appel à la partie (tableau de bord des coûts).
        appel.partie = partie
        appel.save(update_fields=["partie"])
    return partie


# --- Retirer une partie de « Mes parties » (LB-015) ----------------------------


def participations_visibles(joueur):
    """Les participations de `joueur` qu'il n'a pas retirées de sa liste."""
    return Participation.objects.filter(joueur=joueur, masquee_le__isnull=True)


def retirer_partie(participation, confirme: bool) -> None:
    """« Retirer de ma liste » : masque la partie pour CE joueur seulement.

    Rien n'est effacé : le quota mensuel compte les parties créées, il ne doit
    pas être rendu (sinon : créer, retirer, recommencer, au-delà du budget IA) ;
    le journal AppelIA reste complet ; les autres enquêteurs continuent.
    Une partie en cours exige une confirmation explicite (`confirme`), en plus
    de l'alerte affichée par la page.

    Si ce joueur était le dernier à pouvoir encore accuser (les autres se sont
    tous trompés), la partie passe « perdue » : sinon elle resterait en cours
    pour toujours (règle D-002).
    """
    if participation.partie.statut == Partie.Statut.EN_COURS and not confirme:
        raise SaisieInvalide(
            "Cette enquête est encore en cours : confirmez pour la retirer de votre liste."
        )
    with transaction.atomic():
        # Même verrou que `accuser` : pas de décision croisée avec une accusation.
        partie = Partie.objects.select_for_update().get(pk=participation.partie_id)
        participation.masquee_le = timezone.now()
        participation.save(update_fields=["masquee_le"])
        if partie.statut == Partie.Statut.EN_COURS and tous_elimines(partie):
            partie.statut = Partie.Statut.PERDUE
            partie.terminee_le = timezone.now()
            partie.save(update_fields=["statut", "terminee_le"])
