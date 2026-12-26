---
id: LB-009
titre: Endpoint « Tirer une carte » (POST cartes/tirer) pour les vraies parties
statut: en cours
membre: Loïc
branche: revue-04/tirer-carte
créé: 2026-12-26
mis-à-jour: 2026-12-26
---
## Objectif

Sur une vraie partie, le bouton « Tirer une carte » de l'écran Vue doit révéler la prochaine pièce à conviction, l'ajouter au carnet et mettre à jour le compteur de cartes. Aujourd'hui l'adresse n'existe pas (erreur 404) : l'écran (`tirerCarte()` dans `static/js/jeu/composants/EcranPartie.js`) est prêt depuis LB-002.

Spec §4 étape 5 et §5.4. Tâche « Tirage des cartes : vue » de la répartition (S5, Loïc, renfort Charlotte).

## Critères d'acceptation

- [x] `POST /api/parties/<pk>/cartes/tirer/` répond selon la spec §5.4 : `carte`, `entree`, `compteurs`.
- [x] La carte tirée est la prochaine `CartePreuve` par `ordre` pas encore tirée ; le paquet est commun à la partie (un invité tire la suite).
- [x] Une `CarteTiree` (avec `tiree_par`) et une `EntreeCarnet` de type `preuve` sont créées ; l'entrée porte les liens suspect, objet, lieu de la carte.
- [x] Plafond = `cartes_par_partie` du palier de l'hôte, sans dépasser le nombre de cartes de l'enquête → 403 `quota` au-delà. Une seule règle (`services.cartes_max`) pour l'écran et le serveur.
- [x] Partie terminée → 403 `interdit` ; non connecté → 401 ; partie d'un autre → 404 ; GET → 405 ; démo → 405.
- [x] Deux joueurs qui tirent en même temps n'obtiennent pas la même carte (verrou `select_for_update` sur la partie).
- [x] Aucun appel à l'IA (aucun `AppelIA` créé).
- [x] Tests : `jeu/test_api_cartes.py` (12 tests).
- [ ] Vérifié dans le navigateur sur `SAUMON42` : tirer jusqu'à 6/6, la pièce et l'entrée du carnet apparaissent, le bouton se désactive.
- Relecture de Charlotte : plus obligatoire avant la fusion (règle du groupe changée le 26/12).

## Notes

- 2026-12-26 : écrit par l'agent. Fichiers : `jeu/services.py` (`cartes_max`, `tirer_carte`), `jeu/lecture.py` (`compteurs` utilise `cartes_max`), `jeu/api.py` (vue `tirer_carte`), `jeu/api_urls.py` (adresses réelle et démo), `jeu/test_api_cartes.py`, `docs/specification.md` (§5.4 : « à faire » → « réel ✅ »). Aucun changement de modèle, pas de migration, aucun fichier Vue modifié.
- Fichiers du domaine backend (`services.py`, `api.py`, `lecture.py`) : à signaler dans la PR.
- Le `.venv` du projet était cassé sur la machine de Loïc (le Python uv 3.13.1 qui l'avait créé n'existait plus) : recréé le 2026-12-26 avec le Python 3.13 installé (`py -3.13 -m venv .venv`, puis `pip install -r requirements.txt`).
- 2026-12-26 (fin de session) : PR #40 fusionnée dans `main` par Qoquan, sans relecture (elle n'est plus obligatoire depuis le 26/12). Reste : l'essai dans le navigateur sur `SAUMON42` (6/6 cartes, bouton désactivé).
