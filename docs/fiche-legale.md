# Fiche légale de Crimes et Croquette

Première version pour la revue n°2 (15/12/2026), par Loïc et Charlotte.
Rédigée d'après le chapitre « Le droit de votre produit » du cours (droit belge, pas un avis juridique).

- Page légale en production : https://crime-et-croquettes.onrender.com/legal/ (vue `pages:legal`)
- Cette fiche sur GitHub : https://github.com/charlottebizel/crime-et-croquettes/blob/main/docs/fiche-legale.md
- Les preuves « fichier:ligne » renvoient au dépôt ci-dessus.

| La question | Notre réponse | Notre case dans l'arbre | La preuve |
| --- | --- | --- | --- |
| 1. Qui édite le site ? | Loïc et Charlotte, projet scolaire gratuit, sans entreprise. Contact : charlotte.bizel@ifosup.wavre.be. Enquêtes et personnages fictifs. | Pas une entreprise : projet d'école, nom et adresse e-mail suffisent. | `templates/pages/legal.html:26-30` |
| 2. Que dépose ou lit le site sur l'appareil du visiteur ? | Les cookies Django `sessionid` (connexion), `csrftoken` (sécurité des formulaires) et `messages` (message flash), plus la clé `cc-onglet-partie` dans le stockage local (onglet ouvert de l'écran de partie). Aucun outil de mesure ni de publicité. | Oui, mais tout est strictement nécessaire : pas de bannière, les cookies sont listés dans la page légale. | Production, relevé du 12/12/2026 (en-têtes `Set-Cookie`, comme F12 > Network) : aucun cookie sur l'accueil ; seulement `csrftoken` (`Secure`, `SameSite=Lax`) sur l'inscription, la connexion et la démo ; `sessionid` après connexion. Stockage local : `static/js/jeu/composants/EcranPartie.js:226`. Liste dans la page : `templates/pages/legal.html:50-58` |
| 3. Quelles données sur des personnes ? | Le compte (nom d'agent, e-mail, mot de passe haché), les parties du joueur (questions, notes, fiche), et le journal des appels IA relié au compte. | Des données personnelles : une politique, trois traitements, la suppression du compte (`/comptes/supprimer/`). | `comptes/forms.py:39` ; `ia/models.py:30-36` ; `templates/pages/legal.html:32-44` |
| 4. Un modèle parle ou génère ? | Oui : le joueur converse avec des suspects joués par un modèle (OpenRouter), et le modèle génère leurs réponses. | Questions 1 et 2 : non. Question 3 : oui, la phrase avant le premier message. Question 4 : oui, du texte généré. Nous affichons « Généré par IA » sur chaque réponse, même si l'étiquette visible n'est pas due (le texte n'informe pas le public). | `static/js/jeu/composants/Interrogatoire.js:150` (« Vous parlez à une IA », au-dessus du champ) ; `Interrogatoire.js:122` (« Généré par IA ») |
| 5. Le site vend-il en ligne ? | Non. Le jeu est gratuit, les paliers sont changés par un administrateur. La page `/tarifs/` affiche un prix Pro **indicatif** (calculé pour le projet) et précise que rien n'est vendu et que le passage en Pro est gratuit. | L'utilisateur ne paie pas : rien de plus. | Aucun module de paiement ; `comptes/models.py:68` (palier attribué au profil) ; `templates/pages/legal.html:60-61` (rubrique « Vente ») ; `templates/pages/tarifs.html:21` et `:44` (prix indicatif) ; test `gestion/test_pricing.py` |

## Nos traitements

| Pourquoi | Quelles données | Sur quelle base | Combien de temps | Qui les reçoit |
| --- | --- | --- | --- | --- |
| Gérer le compte et les parties du joueur | Nom d'agent, e-mail, mot de passe haché, parties, questions et réponses, notes, fiche de déduction | Contrat (le service demandé en créant un compte) | Tant que le compte existe | Nous ; l'hébergeur Render (application, Oregon) et Neon (base de données, Ohio) : États-Unis, clauses contractuelles types |
| Faire répondre un suspect et écrire une enquête (appels au modèle) | Le texte de la question, la fiche du suspect et les 10 derniers échanges avec lui ; pour une nouvelle enquête, le thème et la difficulté choisis. Ni nom ni e-mail. | Contrat | Pas de conservation chez le fournisseur du modèle (ZDR, `data_collection: deny`). Chez nous, dans la partie tant qu'elle existe. | OpenRouter (États-Unis, clauses contractuelles types), puis le fournisseur du modèle (sans rétention) |
| Tenir le journal des appels IA (budget, pannes) | Date, modèle, jetons, coût, durée, succès ou type d'erreur, compte et partie à l'origine | Intérêt légitime (maîtriser le budget de 1 € et repérer les pannes) | Jusqu'à la fin du projet (janvier 2027), purge suivie dans l'issue #37. Le lien vers le compte est effacé si le compte est supprimé. | Nous (admin et tableau de bord des coûts) ; Render et Neon (États-Unis, clauses contractuelles types) |

## Ce qu'on change dans l'application

- [x] Page légale `/legal/` liée depuis le pied de page de toutes les pages : branche `revue-03/page-legale`
- [x] Phrase « Vous parlez à une IA » au-dessus du champ de question, avant le premier message : branche `revue-03/page-legale`
- [x] Bouton « Supprimer mon compte », suppression vérifiée en base : https://github.com/charlottebizel/crime-et-croquettes/issues/25 (branche `revue-03/suppression-compte`)
- [x] Héberger les polices localement et retirer Google Fonts (l'adresse IP part chez Google sans nécessité) : https://github.com/charlottebizel/crime-et-croquettes/issues/26
- [x] Page `/tarifs/` : prix présenté comme indicatif, « rien n'est vendu », passage en Pro gratuit (cohérent avec la rubrique « Vente ») : branche `revue-03/corrections-legales`
- [ ] Purger le journal des appels IA après la remise (janvier 2027) : https://github.com/charlottebizel/crime-et-croquettes/issues/37

## Les promesses de notre page

| La promesse | Le fichier et la ligne, ou l'issue |
| --- | --- |
| Ni votre nom ni votre e-mail ne sont envoyés au modèle | `ia/prompts.py:111-132`, fonction `messages_interrogatoire` (fiche, historique et question uniquement) ; pour une enquête, `messages_generation` (thème et difficulté uniquement, PR #30) |
| Le modèle ne connaît que la fiche du suspect qu'il joue, jamais la solution complète | `ia/prompts.py:60-72` |
| Les 10 derniers échanges seulement | `ia/prompts.py:23` |
| Fournisseur sans rétention, sans entraînement sur les données | `ia/fournisseurs/openrouter.py:83-84`, options `"zdr": True` et `"data_collection": "deny"` de `extra_body.provider` |
| Mot de passe chiffré (haché), illisible pour nous | Mécanisme par défaut de Django (`django.contrib.auth`) ; `config/settings.py:120` (règles de mot de passe) |
| Le journal ne garde plus de lien vers vous si vous supprimez votre compte | `ia/models.py:30-36` (`on_delete=SET_NULL`) ; vérifié en base par `comptes/test_suppression.py` |
| « Supprimer mon compte », avec confirmation par mot de passe | `comptes/views.py:78-99` ; lien dans `templates/base.html:138` ; test `comptes/test_suppression.py` |
| Vos parties, notes, fiches et accusations sont effacées ; vos questions dans la partie d'un autre restent sans votre nom | `jeu/models.py:12-18` (choix `on_delete`) ; `comptes/test_suppression.py` |
| « Vous parlez à une IA » avant le premier message | `static/js/jeu/composants/Interrogatoire.js:150` |
| « Généré par IA » sur chaque réponse | `static/js/jeu/composants/Interrogatoire.js:122` |
| Seulement des cookies nécessaires | Relevé en production du 12/12/2026 (voir question 2) ; `config/settings.py:51-52` (cookies `Secure` en production) |
| Polices hébergées par nous | `static/fonts/` ; `static/css/theme.css:21-103` (`@font-face`) ; plus aucun lien vers Google dans `templates/base.html` (issue #26) |
| Rien n'est vendu ; le prix Pro est indicatif | `templates/pages/legal.html:60-61` ; `templates/pages/tarifs.html:21` et `:44` |
| Journal des appels gardé jusqu'à janvier 2027 | Pas encore de purge dans le code : https://github.com/charlottebizel/crime-et-croquettes/issues/37 |
| Hébergement aux États-Unis, transfert encadré | `templates/pages/legal.html:30` ; https://render.com/dpa ; https://www.databricks.com/legal/dpa (Neon) ; test `pages/tests.py` |
| Réponse aux demandes dans le mois | Engagement des éditeurs (boîte charlotte.bizel@ifosup.wavre.be lue par Charlotte) |

## Nos questions

- **Régions de Render et de Neon** (réponse du 15/12/2026) : vérifiées dans les tableaux de bord, Render est en Oregon et Neon en AWS US East 2 (Ohio), donc aux États-Unis. Le transfert est encadré par les clauses contractuelles types 2021/914 : DPA de Render (https://render.com/dpa, qui se dit aussi certifié Data Privacy Framework sur https://render.com/security) ; DPA de Databricks, maison mère de Neon (https://www.databricks.com/legal/dpa, « forms an integral part » de leur contrat cadre). La page le dit (`templates/pages/legal.html:30`). Piste pour plus tard : déplacer l'application et la base à Frankfurt (UE), une opération lourde sur la base, pas avant la remise.
- **Marquage lisible par machine** (AI Act art. 50) : nos réponses sont de courts textes affichés dans le jeu. Nous n'ajoutons pas de filigrane. Choix provisoire : l'étiquette visible « Généré par IA », et en base chaque réponse est reliée à l'appel IA qui l'a produite (`Message.appel_ia`).
- **Purge du journal des appels IA** : il n'y a pas de suppression automatique. Choix provisoire : suppression manuelle après la remise finale (janvier 2027), suivie dans l'issue #37.
- **Données personnelles tapées par un joueur dans une question**, malgré l'avertissement (à l'inscription et sous le champ) : elles partent chez OpenRouter, qui ne les conserve pas. Choix provisoire : l'avertissement, et aucun filtre automatique.
- **Personnes sans compte** : le mode démo ne permet pas de poser de question, donc rien n'est enregistré sur elles.
