# Crimes et Croquette

Un jeu d'enquête où des chats cherchent le coupable.

Le joueur incarne l'**Inspecteur Moustache**. Une IA génère une enquête (suspects, objets, lieux, pièces à conviction) et **interprète chaque chat suspect** pendant l'interrogatoire. Le joueur pose ses questions, tire des cartes, annote son carnet d'indices, barre ou valide sur sa fiche de déduction, puis accuse le coupable.

Projet 2 du cours 5IDEV — un produit avec l'IA au cœur.

- **Production** : https://crime-et-croquettes.onrender.com/ (offre gratuite de Render : le premier chargement après une pause prend environ une minute)
- **Dépôt** : https://github.com/charlottebizel/crime-et-croquettes
- **Rapport final** : [`rapport/rapport-final.pdf`](rapport/rapport-final.pdf)

## Équipe

| Membre | Rôle principal |
|---|---|
| BIZEL Charlotte | Backend Django, IA, quotas et coûts ; dépôt GitHub, Render, Neon, CI/CD. Rôles du cours : lead technique backend, référente déploiement |
| BOULANGER Loïc | Frontend : écrans Vue 3, templates Django, CSS, illustrations, landing page. Rôles du cours : lead technique frontend, référent QA |

Les rôles du cours n'ont pas tourné : chacun est resté sur son domaine (voir le rapport final, partie produit §9).

## Stack

- **Backend** : Python 3.10 ou plus (3.12 dans la CI), Django 5.2
- **Frontend** : templates Django pour les pages de contenu, **Vue 3** pour les écrans de jeu (API JSON, sans étape de build, voir `docs/decisions/D-001-vue-ecrans-de-jeu.md`)
- **Base de données** : PostgreSQL sur Neon
- **Hébergement** : Render (gunicorn + WhiteNoise)
- **IA** : OpenRouter, modèle `openai/gpt-6-luna` (appels uniquement côté serveur, par `ia/services.py`)
- **Qualité** : Ruff, pytest, GitHub Actions

Détails techniques et contrat backend ↔ frontend : [`docs/specification.md`](docs/specification.md).
Règles de travail sur le dépôt : [`AGENTS.md`](AGENTS.md). Décisions d'équipe : [`docs/decisions/`](docs/decisions/).

## Installation locale

```bash
python -m venv .venv
# Windows : .venv\Scripts\activate    —    macOS/Linux : source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # puis compléter les valeurs (tableau ci-dessous)
python manage.py migrate
python manage.py charger_demo     # enquête de démo, partie SAUMON42, paliers, comptes admin / moustache / joueur
python manage.py runserver
```

Le site est alors sur http://127.0.0.1:8000/. `charger_demo` affiche le mot de passe des comptes de démo (ou utilise la variable `DEMO_MOT_DE_PASSE`). Sans `DATABASE_URL`, la base est un fichier SQLite local.

**Variables d'environnement** (`.env` en local, onglet Environment de Render en production ; ne jamais commiter de vraie valeur) :

| Variable | Rôle |
|---|---|
| `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | Réglages Django (en production : `DEBUG=False` et le domaine Render) |
| `DATABASE_URL` | Base PostgreSQL (Neon) ; absente = SQLite local |
| `IA_FOURNISSEUR` | `faux` (gratuit : tests, CI, développement) ou `openrouter` (vrais appels) |
| `OPENROUTER_API_KEY` | Clé OpenRouter, seulement côté serveur |
| `IA_MODELE_GENERATION`, `IA_MODELE_INTERROGATOIRE` | Identifiants OpenRouter des modèles (`openai/gpt-6-luna`) |
| `IA_DELAI_SECONDES`, `IA_MAX_JETONS_SORTIE`, `IA_DELAI_GENERATION_SECONDES`, `IA_MAX_JETONS_GENERATION` | Délai et plafond de jetons, pour une question et pour une génération |
| `TAUX_CHANGE_URL`, `TAUX_DATE`, `BUDGET_IA_EUR` | Conversion dollar → euro (BCE) et budget affiché au tableau des coûts |

**Vérifications** (les mêmes que la CI) :

```bash
ruff check . && ruff format --check .
python manage.py check
IA_FOURNISSEUR=faux pytest          # Windows PowerShell : $env:IA_FOURNISSEUR="faux"; pytest
```

## Workflow Git

- `main` = production : chaque merge déploie (GitHub Actions appelle le Deploy Hook de Render quand la CI est verte).
- Une tâche = une branche = une pull request, nommée `revue-NN/nom-de-la-feature` (les premières branches s'appelaient `feature/<nom>`).
- `main` est protégée : pas de push direct, une pull request et la CI « Qualité et tests » verte sont obligatoires avant la fusion.
- La relecture par l'autre membre est **facultative** depuis le 26/12 (décision D-003) ; une PR qui touche au domaine de l'autre le signale dans sa description.
- CI à chaque pull request : Ruff (lint et format), migrations à jour, `check --deploy`, `collectstatic` (build), `pytest` avec le faux fournisseur IA.

## Frontend

### Organisation des fichiers

```
templates/
├── base.html                 Gabarit commun à toutes les pages
├── composants/
│   ├── chat.html             Portrait de chat en SVG (suspects, inspecteur)
│   └── decor_nuit.html       Décor de fond (pluie, lune, ville)
└── <app>/                    Pages de chaque app (pages/, jeu/, comptes/…)

static/
├── css/
│   ├── theme.css             Variables de couleurs, polices et composants
│   └── partie.css            Écran de partie
├── js/gestion/               Application Vue du tableau de bord des coûts (admin)
├── js/jeu/                   Application Vue des écrans de jeu
│   ├── main.js               Point d'entrée (monte l'application sur #app-partie)
│   ├── api.js                lireJSON / envoyerJSON (CSRF, erreurs lisibles)
│   ├── outils.js             Petites fonctions partagées
│   └── composants/           EcranPartie, Interrogatoire, CarteSuspect, JaugeStress,
│                             Compteurs, PieceConviction, EntreeCarnet,
│                             FicheDeduction, ChatPortrait
└── vendor/vue/               Vue 3.5.13 (vue.esm-browser.prod.js + licence MIT)
```

### Créer une page

Toute page hérite de `base.html` :

```django
{% extends "base.html" %}

{% block titre %}Mes parties · Crimes et Croquette{% endblock %}

{% block contenu %}
  <h1>Mes parties</h1>
  ...
{% endblock %}
```

Blocs disponibles : `titre`, `description`, `head_extra`, `entete`, `nav`, `contenu`, `scripts`.

### Thème « nuit et polar »

Toutes les couleurs et polices sont des variables CSS dans `static/css/theme.css` (section 1). On n'écrit jamais une couleur en dur dans une page.

| Variable | Usage |
|---|---|
| `--nuit`, `--nuit-2`, `--nuit-3` | Fonds sombres |
| `--texte`, `--texte-doux` | Textes sur fond sombre |
| `--ambre` | Action principale (lumière de la lampe) |
| `--rouge` | Accusation, tampons, erreurs |
| `--vert` | Calme, validé |
| `--papier`, `--kraft`, `--encre` | Carnet, dossiers, pièces à conviction |

| Police | Usage |
|---|---|
| Bebas Neue | Titres façon tampon |
| Special Elite | Dépositions, dossiers (machine à écrire) |
| Caveat | Notes manuscrites de l'inspecteur |
| Inter | Texte courant |

Composants CSS prêts à l'emploi : `.btn`, `.btn--ambre`, `.btn--tampon`, `.panneau`, `.titre-section`, `.papier`, `.machine`, `.manuscrit`, `.tampon`, `.mention-ia`, `.champ`, `.etiquette`, `.sr-only`.

### Illustrer un chat

```django
{# Un suspect : son apparence vient de la base (Suspect.apparence) #}
<div style="width: 120px; height: 120px">
  {% include "composants/chat.html" with apparence=suspect.apparence label=suspect.nom %}
</div>

{# L'inspecteur (couleurs par défaut) #}
{% include "composants/chat.html" with accessoire="inspecteur" label="Inspecteur Moustache" %}
```

Accessoires disponibles : `couronne`, `serviette`, `pelote`, `monocle`, `bandana`, `inspecteur`, `aucun`.

### Vue 3 (écrans de jeu)

- **Pas de build** : Vue est dans `static/vendor/vue/`. Le template de l'écran déclare une carte d'imports (`<script type="importmap">`) qui fait pointer `import … from "vue"` vers ce fichier, puis charge `static/js/jeu/main.js` en module.
- **Un composant = un fichier JS** dans `static/js/jeu/composants/`, qui exporte un objet Vue (`props`, `data`, `computed`, `methods`, `template` en chaîne). Les composants s'importent entre eux avec des chemins relatifs (`./ChatPortrait.js`) ; un test pytest vérifie que chaque import pointe vers un fichier existant.
- **Données** : le template passe l'adresse de l'API dans `data-url-api` ; Vue lit tout le reste en JSON (spec §5.4). Les écritures passent par `envoyerJSON()`, qui ajoute l'en-tête `X-CSRFToken`.
- **Erreurs** : l'API renvoie `{"erreur": {"type", "message"}}` ; Vue affiche le message et garde la saisie du joueur.
- **Dessin des chats** : `ChatPortrait.js` (Vue) est la copie de `templates/composants/chat.html` (Django) : toute modification se fait dans les deux.

### Formulaires

Chaque champ s'affiche avec le composant commun (libellé, aide, erreurs) :

```django
<form method="post" novalidate>
  {% csrf_token %}
  {% include "composants/erreurs_formulaire.html" %}
  {% for champ in form %}
    {% include "composants/champ.html" with champ=champ %}
  {% endfor %}
  <button class="btn btn--ambre btn--large" type="submit">Valider</button>
</form>
```

Les pages de formulaire utilisent le style « dossier » (`.page-formulaire`, `.dossier`, `.dossier__onglet`, `.dossier__tampon`, `.dossier__titre`).

### Accessibilité et transparence IA

- Lien « Aller au contenu », contour de focus visible, textes alternatifs sur les illustrations.
- Le pied de page rappelle sur toutes les pages que les suspects sont interprétés par une IA, avec un lien vers la page légale.
- Chaque réponse du modèle doit afficher la mention `<span class="mention-ia">Généré par IA</span>`.

## Comptes joueurs

| Page | URL | Nom Django |
|---|---|---|
| Inscription | `/comptes/inscription/` | `comptes:inscription` |
| Connexion | `/comptes/connexion/` | `comptes:connexion` |
| Déconnexion (POST uniquement) | `/comptes/deconnexion/` | `comptes:deconnexion` |

- L'inscription demande un nom d'agent, un e-mail unique et un mot de passe (règles de sécurité de Django), puis connecte le joueur directement.
- Chaque champ de mot de passe a un bouton « œil » pour afficher ou masquer ce qui est tapé (`templates/composants/champ.html` + `static/js/oeil.js`). Sans JavaScript, le champ reste un champ de mot de passe normal.
- Le rôle administrateur n'est jamais donné à l'inscription : il se donne avec `python manage.py createsuperuser` ou dans l'admin Django.
- Après connexion ou déconnexion, on revient à l'accueil (`LOGIN_REDIRECT_URL` et `LOGOUT_REDIRECT_URL` dans `config/settings.py`).

### Tests

```bash
python manage.py test comptes      # ou : pytest
```

Les tests utilisent le stockage de fichiers statiques simple de Django (`override_settings`), car le stockage WhiteNoise de production exige `collectstatic`.

## Données de démonstration

```bash
python manage.py charger_demo                  # crée ce qui manque (sans danger si relancé)
python manage.py charger_demo --reinitialiser  # efface l'enquête de démo puis la recrée
```

Crée trois comptes (`admin`, `moustache` en Pro, `joueur` en Free), l'enquête « Qui a volé le saumon du dimanche ? » en base et une partie en cours (code `SAUMON42`). Le mot de passe des comptes est lu dans la variable d'environnement `DEMO_MOT_DE_PASSE` (à mettre dans `.env`) ; sans elle, il est tiré au hasard et affiché une seule fois. Aucun appel à l'IA.

Connectez-vous en `moustache`, puis **Mes parties** → **Reprendre l'enquête** : c'est l'écran de jeu Vue, branché sur la base de données.

## Mes parties et vraies parties

- `/parties/` (`jeu:liste`) : les enquêtes du joueur connecté.
- `/parties/<pk>/` (`jeu:partie`) : la même application Vue que la démo, avec l'API `/api/parties/<pk>/` (lecture : `jeu/lecture.py`).
- Accès : connexion obligatoire, et seulement les parties où l'on joue (sinon 404, la partie « n'existe pas » pour les autres).
- Poser une question à un suspect : `POST /api/parties/<pk>/suspects/<id>/question/` (LB-007), avec le quota de questions du palier de l'hôte et les erreurs de la spec §5.4.
- Les autres écritures (carte, avis, fiche, accusation) arrivent ensuite.

## Boucle d'amélioration de l'interrogatoire (`eval/`)

Pour savoir si une idée améliore vraiment les réponses des suspects : une seule idée par tour, mesurée en duels sur les mêmes cas (contrôles en code, puis un juge qui n'a rien produit), gardée ou annulée d'après une règle écrite avant. Mode d'emploi complet : `eval/README.md`.

```
python manage.py eval_jouer depart --essais 2                           # série de référence
python manage.py eval_jouer tour1 --consigne tour1 --essais 2           # une idée essayée
python manage.py eval_duels --reference depart --nouvelle tour1 --tour 1 --idee "…"
```

Les cas sont rejoués dans une partie temporaire (aucune partie de joueur touchée) ; chaque commande s'arrête au-delà de 30 appels. Avec `IA_FOURNISSEUR=faux`, on peut essayer l'outil sans clé (résultats sans valeur).

## Tableau de bord des coûts (administrateurs)

- `/gestion/couts/` (`gestion:couts`), lien **Coûts IA** dans le menu des administrateurs.
- Chiffres calculés par `gestion/statistiques.py` à partir du journal `ia.AppelIA` ; API `/api/gestion/couts/?jours=7|30|90`.
- Écran Vue (`static/js/gestion/`) : tuiles (coût, appels et échecs, coût moyen d'une question et d'une génération, budget consommé depuis le début), histogramme du coût par jour (survol ou clavier, tableau jour par jour), consommation par joueur, 20 derniers appels.
- **Montants en euros.** OpenRouter facture en dollars : le journal garde le coût exact en dollars et l'écran convertit avec le taux du jour de la BCE, demandé à l'API gratuite [Frankfurter](https://frankfurter.dev) (`gestion/taux.py`, sans clé, mis en cache 6 h). Si l'API ne répond pas, le taux de secours `TAUX_USD_POUR_1_EUR` du `.env` est utilisé et l'écran l'indique. `TAUX_CHANGE_URL` vide = jamais d'appel à l'API.
- La tuile « Depuis le début du projet » montre la part consommée du budget `BUDGET_IA_EUR` (1 € par défaut), avec une jauge qui passe au rouge à 80 %.
- Avec le faux fournisseur d'IA (développement, tests), chaque appel coûte 0 € : les coûts réels apparaissent avec OpenRouter.

## Écran de partie (démo)

Page : `/parties/demo/` (`jeu:partie_demo`), publique, sans base de données ni IA ; accessible depuis le bouton « Lancer l'enquête de démo » de l'accueil. Paramètre `?suspect=<id>` pour ouvrir un suspect.

- La page (`templates/jeu/partie.html`) n'est qu'une coquille : l'écran est l'application Vue de `static/js/jeu/`.
- API de démo : `GET /api/parties/demo/` (état de la partie) et `GET /api/parties/demo/suspects/<id>/` (un suspect et sa conversation), dans `jeu/api.py`. Données en dur dans `jeu/demo.py`, au format de la spec §6.
- En démo : changer de suspect, onglets Carnet / Fiche (clavier compris), avis sur les témoignages et cases de la fiche fonctionnent dans le navigateur, sans être enregistrés. Questions, cartes et accusation sont inactives.
- Sur une vraie partie, le même écran appelle les endpoints de la spec §5.4 (question, carte, avis, fiche, accusation).

## Historique des features

| Feature | Branche | Contenu |
|---|---|---|
| Gabarit de base | `feature/base-template` | `base.html`, thème CSS, décor de nuit, composant d'illustration des chats |
| Comptes | `feature/comptes` | Inscription, connexion, déconnexion, menu de l'entête, composants de formulaire, 9 tests |
| Écran de partie (démo) | `feature/ecran-partie` | Écran de jeu en données en dur, fragments HTMX (remplacés par Vue, voir plus bas), onglets carnet / fiche, 17 tests |
| Écran de partie en Vue | `feature/vue-ecran-partie` | Décision D-001 : écran de partie en Vue 3 sans build, API JSON de démo, HTMX retiré, 18 tests |
| Revue n°2 | `feature/revue-2` | `charger_demo`, Mes parties et vraies parties en lecture, tableau de bord des coûts (Vue), 28 tests |
| Interroger un suspect | `revue-02/endpoint-interroger` | Endpoint POST question, quota, erreurs, 22 tests |
| Boucle d'amélioration | `revue-03/boucle-amelioration` | Dossier `eval/`, commandes `eval_jouer` et `eval_duels`, 12 tests |

La suite (fiche légale, génération d'enquête, cartes, accusation, outils du méfait, rapport final…) est dans la liste des pull requests fusionnées sur GitHub.
