# Audit accessibilité et téléphone — 26/12/2026 (LB-016)

Tâche « Audit accessibilité et responsive » de la répartition (exigences O3 et O7). Fait par l'agent de Loïc, sur la branche `revue-04/audit-accessibilite`.

## Méthode

- **Référence** : les principaux critères des WCAG 2.1, niveau AA. Ce n'est pas un audit de conformité complet : il faudrait pour cela un auditeur et de vrais utilisateurs.
- **Outil** : un script qui pilote Chrome sans fenêtre, avec **axe-core 4.14.1**. axe-core est le moteur libre de référence pour l'accessibilité, celui qu'utilisent Lighthouse et les outils de développement. Le script a tourné en local, sur une base SQLite d'essai avec les comptes de démo et le faux fournisseur d'IA. axe-core n'est pas ajouté au projet.
- **12 écrans** : accueil, tarifs, légal, connexion, inscription, partie de démo, Mes parties (et la fenêtre « Retirer »), nouvelle enquête, écran de partie (et la fenêtre d'accusation), écran de résultat, supprimer mon compte, tableau des coûts (admin).
- **Pour chaque écran** :
  - axe-core sur ordinateur (1280 px) et sur téléphone (390 px), avec les règles WCAG 2.0, WCAG 2.1 A et AA et les bonnes pratiques ;
  - parcours au clavier avec la touche Tab : ordre des arrêts, focus visible à chaque arrêt, fenêtres qui se ferment avec Échap ;
  - largeurs de 390 et 320 px : rien ne doit dépasser sur le côté (320 px correspond au critère « reflow », un zoom de 400 %) ;
  - cibles tactiles d'au moins 44 px, et champs d'au moins 16 px de texte (sinon l'iPhone zoome tout seul sur le champ) ;
  - animations quand le visiteur a demandé de les réduire (`prefers-reduced-motion`).
- **Avant / après** : le même script, lancé avant et après les corrections.

## Résultat avant / après

| Écran | axe-core avant | axe-core après | Petites cibles (390 px) avant → après | Champs < 16 px avant → après |
|---|---|---|---|---|
| Accueil | 0 | 0 | 5 → 0 | 0 → 0 |
| Tarifs | 1 (contraste) | 0 | 5 → 0 | 0 → 0 |
| Légal | 1 (contraste, 2 liens) | 0 | 5 → 0 | 0 → 0 |
| Connexion | 1 (contraste) | 0 | 5 → 0 | 2 → 0 |
| Inscription | 1 (contraste, 2 liens) | 0 | 5 → 0 | 4 → 0 |
| Partie de démo | 2 (nom des cartes suspect, zones en double) | 0 | 15 → 0 | 1 → 0 |
| Mes parties (+ fenêtre) | 0 | 0 | 5 → 0 | 1 → 0 |
| Nouvelle enquête | 1 (contraste) | 0 | 5 → 0 | 2 → 0 |
| Écran de partie (+ accusation) | 3 (nom des cartes, zones en double, conversation hors clavier) | 0 | 9 → 0 | 1 → 0 |
| Résultat | 0 | 0 | 5 → 0 | 0 → 0 |
| Supprimer mon compte | 1 (contraste) | 0 | 5 → 0 | 1 → 0 |
| Coûts (admin) | 1 (tableaux hors clavier, sur téléphone) | 0 | 10 → 0 | 0 → 0 |

Sur les 12 écrans, avant comme après :
- aucun débordement horizontal, même à 320 px ;
- un focus visible à chaque arrêt du clavier ;
- les fenêtres « Retirer » et « J'accuse… » se ferment avec Échap ;
- aucune animation quand le visiteur a demandé de les réduire (accueil, démo, partie).

Pour l'admin, le script signale 30 arrêts « sans focus visible » : ce sont les colonnes du graphique. Le focus y est bien visible, mais sur l'élément intérieur (`.graphique__colonne:focus-visible .graphique__cible`, un contour ambre). C'est un faux positif du script.

## Problèmes trouvés et corrections

| # | Gravité | Problème (critère WCAG) | Où | Correction |
|---|---|---|---|---|
| 1 | Important | Liens rouges sur fond kraft : contraste de 4,2:1 pour 4,5:1 exigé (1.4.3) | légal, connexion, inscription, nouvelle, supprimer, tarifs | Nouvelle couleur `--rouge-encre` (#8E2620, contraste de 6:1) pour les liens dans `.dossier` |
| 2 | Important | Le bouton ambre « Créer un compte » de `/tarifs/` était écrit en rouge (3,2:1), parce que la règle des liens du dossier écrasait celle du bouton | tarifs | `.dossier a:not(.btn)` : les boutons gardent leurs couleurs |
| 3 | Important | Le nom lu des cartes suspect (« Interroger Duchesse, … ») ne contenait pas le texte visible (2.5.3, « nom visible dans le nom accessible ») | démo, partie | `aria-label` retiré : le nom lu est le texte de la carte, avec la valeur du stress en texte caché |
| 4 | Important | La conversation et les tableaux de l'admin défilent, mais on ne pouvait pas les faire défiler au clavier (2.1.1) | partie, admin | `tabindex="0"` avec un rôle et un nom : `role="log"` pour la conversation, `role="region"` pour les tableaux |
| 5 | Moyen | Deux zones `<aside>` sans nom : un lecteur d'écran ne peut pas les distinguer | démo, partie | `aria-label` « Suspects et pièces à conviction » et « Carnet et fiche de déduction » |
| 6 | Moyen | Cibles tactiles de 33 à 43 px : menu, « Déconnexion », boutons d'avis, « Lire le résumé », périodes et résumé de l'admin, lien d'évitement (2.5.8, et l'objectif de 44 px du projet) | toutes les pages | `min-height: 44px` ou une marge plus grande |
| 7 | Moyen | Champs en 15 px : l'iPhone zoome sur le champ dès qu'on le touche | formulaires, question | `.champ` en 16 px |
| 8 | Mineur | Le bouton « S'inscrire » de l'en-tête n'avait plus de marge intérieure, et le texte débordait du fond ambre : `.entete__nav a` est plus précis que `.btn--petit` | toutes les pages, visiteur | `.entete__nav a.btn { padding: 0 14px }` |
| 9 | Mineur | Les numéros de section (« 01 », « 02 ») étaient lus avant les titres | accueil, Mes parties, partie | `aria-hidden="true"` sur `.titre-section__num` |
| 10 | Mineur | Pas d'icône d'onglet : `/favicon.ico` répondait 404 | toutes les pages | `static/img/favicon.svg` et `<link rel="icon">` dans `base.html` |

**Déjà en place avant l'audit** (vérifié dans le code et par le script) :
- la langue de la page (`lang="fr"`) ;
- le lien « Aller au contenu » ;
- les zones `header` / `nav` / `main` / `footer` ;
- un seul `h1` par page ;
- `aria-live` sur les réponses des suspects ;
- la jauge de stress en `role="meter"` ;
- les cases de la fiche et les boutons d'avis avec `aria-pressed` ;
- les onglets Carnet / Fiche avec `role="tablist"`, parcourus avec les flèches ;
- les compteurs avec un texte pour lecteur d'écran ;
- les fenêtres en `<dialog>` natif ;
- l'œil des mots de passe ;
- les animations figées quand le visiteur demande de les réduire.

## Garde-fous automatiques

`pages/test_accessibilite.py` vérifie à chaque CI, sur 9 pages publiques et joueur :
- la langue `lang="fr"` ;
- un seul `h1` (sauf la coquille Vue de la démo, où le titre est ajouté par JavaScript) ;
- un `alt` sur chaque image ;
- une étiquette sur chaque champ ;
- l'icône d'onglet ;
- les numéros de section cachés aux lecteurs d'écran.

## Ce qui n'a pas été vérifié

- **Un vrai lecteur d'écran.** À faire par Loïc avec NVDA (gratuit sous Windows), en 10 minutes, sur la démo et sur une vraie partie. NVDA doit :
  - lire le nom, le rôle et le stress d'une carte suspect ;
  - annoncer la nouvelle réponse après une question ;
  - lire « Généré par IA » ;
  - annoncer l'état d'une case de la fiche quand elle change ;
  - lire le titre et les 3 listes de la fenêtre « J'accuse… ».
- **Un vrai téléphone.** À faire par Loïc en production :
  - ouvrir l'accueil, la démo et une partie ;
  - vérifier que taper dans un champ ne zoome pas ;
  - vérifier que les boutons d'avis et le menu se touchent sans erreur ;
  - vérifier que la fenêtre d'accusation tient dans l'écran.
- **Firefox et Safari** : seul Chrome a été utilisé.
- **Le zoom du texte seul à 200 %**, sans zoom de la page (critère 1.4.4).
- **La production** : l'audit a tourné en local.

## Captures pour le rapport

Les captures avant / après de chaque écran (ordinateur, 390 px, fenêtres) sont dans le dossier du script, hors du dépôt. Celles à garder pour le rapport : l'en-tête avec « S'inscrire » avant / après, une page légale avec les liens avant / après, et ce tableau avant / après.
