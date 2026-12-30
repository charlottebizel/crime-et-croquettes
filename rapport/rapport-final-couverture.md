# Crimes et Croquette — Rapport de projet

## Projet 2 : un produit avec l'IA au cœur — 5IDEV

Projet d'intégration de développement · 2026-2027 · Enseignant : Thibault Six · Remise le dimanche 3 janvier 2027 à 23 h 59

### Membres du groupe

| Nom et prénom | Rôle(s) dans l'équipe | Contribution principale |
| --- | --- | --- |
| **BIZEL Charlotte** | Lead technique backend, référente déploiement | Modèles et migrations, appels au modèle (prompts, schémas, validation, quatre erreurs), génération d'enquête, quotas, journal des appels et pricing, page légale, suppression du compte, dépôt GitHub, Render, Neon, CI/CD ; partie technique de ce rapport |
| **BOULANGER Loïc** | Lead technique frontend, référent QA | Écrans de jeu en Vue 3 et templates, CSS et illustrations, landing page, tableau de bord des coûts, cartes, accusation, rejoindre par code, données de démo, audit d'accessibilité et captures ; partie produit de ce rapport |

| | |
| --- | --- |
| **URL de production** | https://crime-et-croquettes.onrender.com/ |
| **Repo GitHub** | https://github.com/charlottebizel/crime-et-croquettes |
| **Modèle utilisé en production** (identifiant OpenRouter) | `openai/gpt-6-luna` (génération des enquêtes et interrogatoire des suspects) |

> **La phrase O1.** Le joueur pose une question à un chat suspect ; le modèle produit la réplique du suspect, son nouveau niveau de stress et zéro à deux indices reliés aux suspects, outils et lieux de l'enquête ; l'application en fait la jauge de stress, les entrées du carnet d'indices, puis la fiche de déduction et l'accusation, qui réutilisent ces données sans rappeler le modèle.
>
> L'instance Render gratuite se met en veille : le premier chargement peut prendre environ une minute. Un compte de démonstration et la partie `SAUMON42` sont créés par `python manage.py charger_demo`.

### Où trouver chaque section du canevas

Le rapport a deux parties : **Produit** (Loïc) et **Technique** (Charlotte).

| Canevas | Où | Canevas | Où |
| --- | --- | --- | --- |
| 1.1 Problème et public | Produit §1 | 4.3 Tables et intégrité | Technique §4.3 |
| 1.2 Phrase O1 | Ci-dessus, Produit §3 | 5.1 Fonctionnalité centrale en captures | Produit §2 |
| 1.3 Stack et hébergeur | Technique §1.3 | 5.2 Journal et tableau des coûts | Produit §4, §5 |
| 2.1 Acteurs | Technique §2.1, Produit §4 | 5.3 Erreurs IA | Produit §3, §4 ; Technique §3.3 |
| 2.2 Exigences O1 à O7 | Produit §8 | 5.4 Comptes, rôles, responsive | Produit §2, §4, §7 |
| 2.3 Non fonctionnelles | Technique §2.3 | 5.5 et 2.4 Supplémentaires | Technique §2.4, Produit §8 |
| 3.1 Modèle et comparatif | Technique §3.1 | 6 Coûts observés et pricing | Produit §5 |
| 3.2 Prompts et abandons | Technique §3.2 | 7 Le droit du produit | Produit §6 |
| 3.3 Validation de la sortie | Technique §3.3 | 8 CI/CD et déploiement | Technique §8 |
| 4.1 Architecture | Technique §4.1 | 9 Difficultés | Technique §9 |
| 4.2 UML | Technique §4.2 | 10 IA pour développer · 11 Bilan | Technique §10 · Produit §8, §9 |

<style>
  td img { max-height: 62mm; }
  img { max-height: 80mm; }
  body { font-size: 9.6pt; }
  h3 { margin-top: 5mm; }
</style>
