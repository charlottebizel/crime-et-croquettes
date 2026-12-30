# Crimes et Croquette — Rapport de projet

## Projet 2 : un produit avec l'IA au cœur — 5IDEV

Projet d'intégration de développement · 2026-2027 · Enseignant : Thibault Six · Remise le dimanche 3 janvier 2027 à 23 h 59

### Membres du groupe

| Nom et prénom | Rôle(s) dans l'équipe | Contribution principale |
| --- | --- | --- |
| **BIZEL Charlotte** | Lead technique backend, référente déploiement | Modèles et migrations, appels au modèle (prompts, schémas, validation, quatre erreurs), génération d'enquête, quotas, journal des appels et pricing, page légale, suppression du compte, dépôt GitHub, Render, Neon, CI/CD ; partie technique de ce rapport |
| **NOM_LOIC Loïc** | Lead technique frontend, référent QA | Écrans de jeu en Vue 3 et templates, CSS et illustrations, landing page, tableau de bord des coûts, cartes, accusation, rejoindre par code, données de démo, audit d'accessibilité et captures ; partie produit de ce rapport |

| | |
| --- | --- |
| **URL de production** | https://crime-et-croquettes.onrender.com/ |
| **Repo GitHub** | https://github.com/charlottebizel/crime-et-croquettes |
| **Modèle utilisé en production** (identifiant OpenRouter) | `openai/gpt-6-luna` (génération des enquêtes et interrogatoire des suspects) |

> **La phrase O1.** Le joueur pose une question à un chat suspect ; le modèle produit la réplique du suspect, son nouveau niveau de stress et zéro à deux indices reliés aux suspects, outils et lieux de l'enquête ; l'application en fait la jauge de stress, les entrées du carnet d'indices, puis la fiche de déduction et l'accusation, qui réutilisent ces données sans rappeler le modèle.
>
> L'instance Render gratuite se met en veille : le premier chargement peut prendre environ une minute. Un compte de démonstration et la partie `SAUMON42` sont créés par `python manage.py charger_demo`.

### Où trouver chaque section du canevas

Ce rapport a deux parties : la **partie produit** (Loïc) et la **partie technique** (Charlotte). Le tableau donne, pour chaque section du canevas, l'endroit où elle est traitée.

| Canevas | Section | Où |
| --- | --- | --- |
| 1.1 | Problème et public | Produit §1 |
| 1.2 | La phrase O1 | Ci-dessus, et Produit §3 |
| 1.3 | Choix de la stack et de l'hébergeur | Technique §1.3 |
| 2.1 | Acteurs | Technique §2.1, Produit §4 |
| 2.2 | Exigences fonctionnelles (O1 à O7) | Produit §8.1 |
| 2.3 | Exigences non fonctionnelles | Technique §2.3 |
| 2.4 | Supplémentaires retenues | Technique §2.4, Produit §8.1 |
| 3.1 | Choix du modèle et comparatif | Technique §3.1 |
| 3.2 | Les prompts et ce qui a été abandonné | Technique §3.2 |
| 3.3 | Validation de la sortie du modèle | Technique §3.3 |
| 4.1 | Schéma d'architecture | Technique §4.1 |
| 4.2 | Diagramme de classes UML | Technique §4.2 |
| 4.3 | Tables, relations et intégrité | Technique §4.3 |
| 5.1 | La fonctionnalité centrale en captures | Produit §2 |
| 5.2 | Journal des appels et tableau de bord des coûts | Produit §4 |
| 5.3 | Expérience d'erreur IA | Produit §3 |
| 5.4 | Comptes, rôles, responsive | Produit §2.1, §2.7 et §4 |
| 5.5 | Supplémentaires | Technique §2.4, Produit §7 |
| 6.1 | Coûts observés | Produit §5.3 |
| 6.2 | Le pricing | Produit §5 |
| 7 | Le droit du produit | Produit §6 |
| 8 | CI/CD et déploiement | Technique §8 |
| 9 | Difficultés et solutions | Technique §9 |
| 10 | Utilisation de l'IA pour développer | Technique §10 |
| 11 | Bilan | Produit §8 |
