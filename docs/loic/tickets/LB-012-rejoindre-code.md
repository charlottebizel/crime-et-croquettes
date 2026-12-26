---
id: LB-012
titre: Rejoindre une partie avec son code d'invitation
statut: en cours
membre: Loïc
branche: revue-04/rejoindre-code
créé: 2026-12-26
mis-à-jour: 2026-12-26
---
## Objectif

Jouer à plusieurs : un ami tape le code d'invitation d'une partie et rejoint l'enquête (carnet, cartes et questions communs, fiche personnelle). Tâche « Écrans Nouvelle partie, Mes parties, Rejoindre par code » de la répartition (S4, Loïc) : la dernière partie qui restait.

Décisions de Loïc (26/12) : **6 enquêteurs au maximum** par partie, hôte compris ; une **phrase d'invitation** sous le code, pour l'hôte d'une partie en cours.

## Critères d'acceptation

- [x] `POST /parties/rejoindre/` (nom `jeu:rejoindre`, spec §5.2) : `Participation` (rôle `joueur`) + 15 cases de fiche, puis redirection vers la partie.
- [x] Saisie tolérante : minuscules, espaces et tirets ; vérification « 8 lettres ou chiffres » (pas l'alphabet des codes générés : SAUMON42 contient un O).
- [x] Déjà inscrit (hôte ou invité) : simple redirection, aucun doublon (`get_or_create` + contrainte unique).
- [x] Refus avec message et saisie conservée : code inconnu, partie terminée, partie complète (`JOUEURS_MAX` = 6).
- [x] Verrou sur la partie : deux joueurs simultanés ne dépassent pas la limite.
- [x] Non connecté → page de connexion ; GET → 405.
- [x] Formulaire « Rejoindre une enquête » sur « Mes parties » ; phrase d'invitation pour l'hôte d'une partie en cours seulement.
- [x] Tests : `jeu/test_rejoindre.py`.
- [ ] Essai par Loïc dans son navigateur.
- Relecture de Charlotte : plus obligatoire avant la fusion (règle du groupe changée le 26/12).

## Notes

- 2026-12-26 : écrit par l'agent. Fichiers : `jeu/services.py` (`JOUEURS_MAX`, `rejoindre_partie`), `jeu/forms.py` (`RejoindreForm`), `jeu/views.py` (vue `rejoindre`, `liste` passe `form_rejoindre` et `joueurs_max`), `jeu/urls.py`, `templates/jeu/liste.html`, `jeu/test_rejoindre.py`, spec §4.3 et §5.2. Pas de migration.
- Fichiers du domaine backend (`services.py`, `forms.py`, `views.py`, `urls.py`) : à signaler dans la PR.
- 2026-12-26 (fin de session) : PR #43 fusionnée dans `main` par Qoquan, sans relecture (elle n'est plus obligatoire depuis le 26/12). Reste : l'essai de Loïc dans son navigateur. Après #46, retaper le code d'une partie retirée la remet dans la liste (état `REVENU`).
