"""
ia/erreurs.py — Exceptions levées par la couche IA (spec §7.5, exigence O5).

Les vues attrapent ErreurIA pour afficher un message clair au joueur
(jeu/api.py, ERREURS_IA) ; le détail technique (`detail`) va seulement
dans le journal AppelIA, jamais à l'écran.

Les quatre cas de l'exigence O5, chacun avec son `type_erreur`
(= valeur de AppelIA.Erreur) :
  - ErreurDelai      « delai »    : le modèle met trop de temps à répondre ;
  - ErreurPanne      « panne »    : réseau coupé, fournisseur en erreur 5xx… ;
  - ErreurCredit     « credit »   : crédit OpenRouter épuisé (statut 402) ;
  - ReponseInvalide  « invalide » : JSON illisible ou refusé par la validation.
"""


class ErreurIA(Exception):
    """Un appel IA n'a pas abouti. `type_erreur` : valeur de AppelIA.Erreur ou ""."""

    type_erreur = ""

    def __init__(self, detail: str = ""):
        super().__init__(detail)
        self.detail = detail


class ErreurFournisseur(ErreurIA):
    """Le fournisseur a échoué. Par défaut, c'est une panne pour le joueur."""

    type_erreur = "panne"


class ErreurDelai(ErreurFournisseur):
    """Le modèle n'a pas répondu dans le délai IA_DELAI_SECONDES."""

    type_erreur = "delai"


class ErreurPanne(ErreurFournisseur):
    """Réseau coupé, fournisseur indisponible (5xx) ou refus inattendu."""

    type_erreur = "panne"


class ErreurCredit(ErreurFournisseur):
    """Crédit OpenRouter épuisé (statut HTTP 402)."""

    type_erreur = "credit"


class ReponseInvalide(ErreurIA):
    """JSON illisible ou refusé par la validation (spec §7.3)."""

    type_erreur = "invalide"


# Pour la simulation (ModeErreurIA) : une classe d'erreur par type.
ERREUR_PAR_TYPE = {
    "delai": ErreurDelai,
    "panne": ErreurPanne,
    "credit": ErreurCredit,
    "invalide": ReponseInvalide,
}
