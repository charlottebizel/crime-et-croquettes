# Crimes et Croquette

## Rapport final — Partie produit

Loïc (frontend) · avec Charlotte (backend, IA, infrastructure) · remise du 3 janvier 2027

> **En bref.** Crimes et Croquette est un jeu d'enquête à la manière du Cluedo. Cinq chats suspects sont joués par une IA. Le joueur, l'Inspecteur Moustache, les interroge, tire des pièces à conviction, juge chaque témoignage dans son carnet, coche sa fiche de déduction, puis désigne le coupable, l'outil du méfait et le lieu. On joue seul ou à plusieurs, entre amis ou en classe, sur ordinateur comme sur téléphone.
>
> Toutes les mécaniques prévues sont livrées et se jouent du début à la fin : créer une enquête, interroger, tirer une carte, juger, déduire, accuser, voir le dénouement, inviter des amis avec un code. Les sept exigences du cours (O1 à O7) sont couvertes. Les tarifs s'appuient sur les **coûts réels** mesurés en production : un mois Pro utilisé au maximum coûte environ 0,35 € d'IA (§5).
>
> Cette partie présente le produit : le concept, le parcours du joueur, ce que fait l'IA, les données, le prix, le légal, l'accessibilité et le bilan. L'architecture, les prompts, le modèle et la CI/CD sont dans la partie technique, écrite par Charlotte.

---

### 1. Le concept

**Le problème.** Les jeux d'enquête de société (Cluedo, Sherlock Holmes Détective Conseil) ont une limite : les suspects ne répondent pas. On lit des cartes, on ne mène pas d'interrogatoire. Et une fois l'enquête résolue, on ne peut plus y rejouer.

**Notre idée.** Chaque suspect est joué par une IA qui ne connaît que **sa** part de l'histoire : son alibi, ce qu'il a vu, son secret. Il peut mentir pour se protéger. Le joueur pose les questions qu'il veut, en français, comme dans un vrai interrogatoire. Chaque enquête est écrite par l'IA à partir d'un thème choisi par le joueur (« le vase de mamie », « le saumon du dimanche »…), donc on n'a jamais deux fois la même.

**Pour qui.** Des groupes d'amis qui jouent ensemble à distance (jusqu'à 6 enquêteurs par partie), ou une classe qui résout la même affaire. Le ton est léger et le jeu convient à tous les âges : des chats, pas de violence, des « crimes » de maison (un vase cassé, un saumon volé).

**La boucle de jeu :**

1. **Ouvrir une enquête** : le joueur choisit un thème et une difficulté. Le code tire la solution au hasard (coupable, outil du méfait, lieu), puis l'IA écrit l'histoire, les cinq suspects et les pièces à conviction.
2. **Interroger** : chaque réponse fait monter ou baisser le stress du suspect, et l'IA en tire un résumé qui s'ajoute au carnet d'indices.
3. **Croiser les indices** : les pièces à conviction sont toujours vraies, les témoignages peuvent mentir. Le joueur juge chaque entrée du carnet : fiable, douteuse ou fausse.
4. **Déduire** : sur la fiche de déduction, il barre ou valide chaque suspect, outil du méfait et lieu.
5. **Accuser** : une seule accusation par joueur. Juste, l'affaire est résolue pour toute l'équipe. Fausse, ce joueur est hors jeu mais les autres continuent.

![La page d'accueil : la promesse en une phrase, une mini-scène d'interrogatoire animée, et deux appels à l'action (démo sans inscription, compte gratuit).](printscreen/final/01-accueil.png)

---

### 2. Le parcours d'un joueur, en captures

Les captures de cette partie ont été prises en local le 26 et le 29/12/2026, sur la version finale du code. Les réponses des suspects y viennent de notre **faux fournisseur d'IA** : il imite le vrai modèle sans rien coûter, ce qui permet de tester et de faire des captures sans toucher au budget de 1 €. En production, c'est le vrai modèle qui répond.

#### 2.1 Découvrir et s'inscrire

Le visiteur peut essayer une **enquête de démonstration** sans créer de compte : il voit l'écran de jeu complet, en lecture seule. S'il veut jouer, il crée un compte en une étape : nom d'agent, e-mail, mot de passe, avec un œil pour afficher le mot de passe. Le formulaire rappelle de ne pas écrire de données personnelles dans les questions, puisqu'elles partent vers un service d'IA.

![Inscription : un seul écran, l'avertissement sur les données envoyées à l'IA et le lien vers la politique de confidentialité.](printscreen/final/03-inscription.png)

#### 2.2 Ouvrir une enquête

« Mes enquêtes » regroupe toutes les parties du joueur, avec leur statut et leur code d'invitation. On y ouvre une nouvelle enquête, on y rejoint celle d'un ami, et on peut **retirer de sa liste** une enquête finie ou abandonnée (avec une alerte si elle est encore en cours).

![Nouvelle enquête : un thème libre et une difficulté. Le quota du mois est affiché avant de lancer l'IA.](printscreen/final/04-nouvelle-enquete.png)

![Mes enquêtes : chaque affaire avec son code à donner aux amis, son statut et le nombre de questions posées.](printscreen/final/09-mes-parties.png)

#### 2.3 Interroger les suspects

L'écran de partie réunit tout : les cinq suspects à gauche, la salle d'interrogatoire au centre, le carnet et la fiche à droite. En haut, les compteurs (questions et pièces restantes) et le bouton « Accuser ».

Chaque réponse porte la mention **« Généré par IA »** et la variation de stress du suspect. Au-dessus du champ de question, une phrase rappelle que l'on parle à une IA et que les suspects peuvent mentir.

![Interrogatoire de Duchesse : la réponse du suspect, la mention « Généré par IA », la jauge de stress, et le témoignage résumé dans le carnet avec les boutons Fiable / Douteux / Faux.](printscreen/final/05-interrogatoire.png)

#### 2.4 Tirer une carte, juger le carnet, remplir la fiche

Le joueur tire les **pièces à conviction** une par une (6 par partie). Elles sont toujours vraies et s'ajoutent au carnet. Les témoignages, eux, viennent des suspects : c'est au joueur de dire s'il y croit. La **fiche de déduction** est un outil personnel : elle n'appelle jamais l'IA.

![Une pièce à conviction tirée (« toujours vraie ») au-dessus d'un témoignage jugé « Fiable ». Gros Minou, interrogé durement, passe à 60 % de stress.](printscreen/final/07-carte-et-carnet.png)

![La fiche de déduction : Duchesse et Gros Minou barrés. « Je barre, je valide… rien ici n'appelle l'IA. »](printscreen/final/08-fiche.png)

#### 2.5 Jouer à plusieurs

L'hôte donne le **code de l'enquête** à ses amis (6 enquêteurs au maximum). Ils partagent les suspects, le carnet, les cartes et le compteur de questions ; chacun garde sa propre fiche et sa propre accusation.

![Un ami rejoint l'enquête avec le code BAQSG5E8 : il arrive directement dans la partie, avec les questions déjà posées par l'hôte.](printscreen/final/10-rejoindre.png)

#### 2.6 Accuser et découvrir la vérité

Une seule accusation par joueur, avec un avertissement clair. Si elle est fausse, ce joueur est hors jeu, mais ses coéquipiers peuvent encore trouver. Si tous se trompent, l'affaire est perdue. Ce choix (règle **D-002**) garde le suspense en groupe sans punir toute l'équipe pour l'erreur d'un seul.

![« J'accuse… » : le coupable, l'outil du méfait et le lieu, choisis parmi les éléments de l'enquête.](printscreen/final/12-j-accuse.png)

![Le dénouement : l'affaire est résolue, la vérité est révélée avec les pièces qui la prouvaient, et le bilan liste toutes les accusations (une fausse, une juste).](printscreen/final/13-resultat.png)

#### 2.7 Sur téléphone

Tous les écrans s'adaptent à un téléphone : le menu passe sur plusieurs lignes, les colonnes s'empilent (suspects, puis interrogatoire, puis carnet). Les boutons font au moins 44 px pour le doigt (§7).

| Accueil | Partie | Résultat |
| --- | --- | --- |
| ![Accueil sur téléphone](printscreen/final/14-accueil-telephone.png) | ![Partie sur téléphone](printscreen/final/15-partie-telephone.png) | ![Résultat sur téléphone](printscreen/final/16-resultat-telephone.png) |

---

### 3. Ce que fait l'IA, et ce que le joueur en voit

**Deux usages de l'IA.**

| Usage | Ce que l'IA reçoit | Ce qu'elle rend | Ce qu'on en fait |
| --- | --- | --- | --- |
| Écrire une enquête | le thème, la difficulté et la solution tirée par le code | l'histoire, les 5 suspects (fiche, alibi, secret), les outils du méfait, les lieux, les pièces à conviction (JSON) | vérifié (chaque élément de la solution est prouvé par au moins une carte), puis enregistré |
| Jouer un suspect | la fiche de **ce** suspect seulement, et ses 10 derniers échanges avec le joueur | sa réplique, son nouveau stress, et un résumé pour le carnet (JSON) | vérifié, enregistré, affiché ; le carnet, la jauge et la fiche réutilisent ces données sans rappeler l'IA |

**Règle d'or.** Le code choisit la solution, pas l'IA. Aucun suspect ne reçoit la solution complète : le coupable sait ce qu'il a fait, les innocents ne savent que ce qu'ils ont vu. C'est ce qui rend le mensonge possible sans que le jeu triche. L'accusation est comparée à la solution en base, sans appel à l'IA.

**Transparence pour le joueur.**

- « Vous parlez à une IA » au-dessus du champ, **avant** la première question.
- « Généré par IA » sous chaque réponse, sur chaque résumé du carnet et sur l'écran de résultat.
- Le pied de chaque page rappelle que les réponses sont générées automatiquement et peuvent être fausses.

**Quand l'IA échoue.** Quatre pannes sont prévues et peuvent être provoquées par l'administrateur pour la démonstration : délai dépassé, service en panne, crédit épuisé, réponse invalide. Dans tous les cas, le joueur voit un message clair, sa question reste dans le champ et rien n'est compté dans son quota. Il ne voit jamais de message technique.

![Erreur « délai dépassé » provoquée depuis l'administration : message clair sous la conversation, question conservée dans le champ.](printscreen/erreur-ia-delai.jpg)

---

### 4. Rôles et données du joueur

**Deux rôles.**

- **Joueur** : il voit ses enquêtes et celles qu'il a rejointes, rien d'autre. Le serveur le vérifie à chaque requête : une partie dont il ne fait pas partie lui répond « introuvable ».
- **Administrateur** : il voit le tableau des coûts de l'IA (par jour, par joueur, derniers appels, part du budget consommée), change le palier d'un joueur et provoque les erreurs IA pour la démonstration.

![Tableau des coûts, réservé à l'administrateur : coût par jour en graphique, par joueur, derniers appels, en euros au taux du jour de la BCE.](printscreen/couts-euros.png)

**Le joueur garde la main sur ses données.**

- **Retirer une enquête de sa liste** : elle disparaît de « Mes enquêtes » sans gêner les autres joueurs de la partie. S'il revient avec le code, elle réapparaît.
- **Supprimer son compte** : un lien dans le pied de chaque page, une confirmation par mot de passe, et le compte part avec toutes ses données.

---

### 5. Pricing et coûts réels

#### 5.1 Les paliers

| | Free | Pro |
| --- | --- | --- |
| Prix | gratuit | 4,99 € par mois (indicatif) |
| Enquêtes par mois | 3 | 30 |
| Questions par enquête | 20 | 40 |
| Pièces à conviction par enquête | 6 | 6 |

Personne ne paie : c'est un projet de cours. Le passage en Pro est gratuit, un administrateur change le palier. La page `/tarifs/` le dit clairement (« Prix indicatif, rien n'est vendu »). Les quotas sont vérifiés **avant** chaque appel à l'IA : une question refusée ne coûte rien.

![La page tarifs en production le 29/12 : les deux formules, le coût IA mesuré sous chacune (une enquête ≈ 0,0071 € en Free, ≈ 0,0118 € en Pro), et l'encadré « Comment ce prix est calculé » avec les moyennes du journal des appels.](printscreen/final/02-tarifs.png)

#### 5.2 Comment on calcule le coût

Chaque appel à l'IA est enregistré dans un journal : jetons envoyés et reçus, coût en dollars, durée, succès ou erreur. La commande `python manage.py calcul_pricing` lit ce journal (sans les appels du faux fournisseur) et calcule :

- **G** = coût moyen d'une enquête écrite par l'IA ;
- **Q** = coût moyen d'une question ;
- **facteur d'échecs** = coût total / coût des appels réussis (un appel raté se paie aussi) ;
- **une partie** = (G + nombre de questions × Q) × facteur d'échecs ;
- **un mois au maximum** = enquêtes par mois × une partie (le pire cas pour nous).

La page `/tarifs/` affiche le même calcul, en direct, depuis le journal.

#### 5.3 Les chiffres

**Estimation (avant mesure).** Elle part des prix du modèle `openai/gpt-6-luna` (0,10 $ par million de jetons envoyés, 0,50 $ par million reçus) et de la taille estimée des appels. Taux : 1 € ≈ 1,15 $. Elle est comparée à la mesure dans le tableau ci-dessous.

**Mesure (production, 29/12/2026).** Sortie de `python manage.py calcul_pricing`, lancée sur la base de production :

    Taux : 1 € = 1.0677 $
    G (génération, 2 appels) : 0.0016 €
    Q (question, 6 appels) : 0.0002 €
    Facteur d'échecs (coût total / coût réussi) : 1.483

    | Palier | Prix/mois | Parties/mois | Questions/partie | Partie type | Mois maximal | Marge |
    |---|---|---|---|---|---|---|
    | Free | 0.00 € | 3 | 20 | 0.0071 € | 0.0212 € | -0.0212 € |
    | Pro | 4.99 € | 30 | 40 | 0.0118 € | 0.3532 € | 4.6368 € |

La page `/tarifs/` affiche le même calcul (capture du §5.1).

| | Une question | Une enquête écrite | 1 partie Free (20 questions) | 1 partie Pro (40 questions) | 1 mois Pro au maximum (30 parties) |
| --- | --- | --- | --- | --- | --- |
| Estimation | ≈ 0,00035 $ (≈ 0,0003 €) | 0,0017 à 0,0032 $ (≈ 0,0015 à 0,0028 €) | ≈ 0,008 à 0,009 € | ≈ 0,014 à 0,015 € | ≈ 0,41 à 0,45 € |
| Mesure | ≈ 0,0002 € | ≈ 0,0016 € | ≈ 0,0071 € | ≈ 0,0118 € | **≈ 0,35 €** |

**Budget consommé.** Les 8 appels réussis ont coûté environ 2 × 0,0016 + 6 × 0,0002 ≈ 0,0044 €, soit ≈ 0,0065 € avec les appels ratés (× 1,483) : **moins de 1 % du budget de 1 €**. Ce total est calculé à partir des moyennes arrondies de la commande ; le chiffre exact est dans le tableau des coûts de l'administrateur.

**L'écart avec l'estimation.** Le coût mesuré est **plus bas** que l'estimation, alors qu'il inclut les appels ratés : les réponses réelles des suspects sont plus courtes que prévu, et l'enquête écrite se situe en bas de la fourchette. Trois réserves :

- **l'échantillon est petit** (2 enquêtes, 6 questions) : c'est un ordre de grandeur, pas une moyenne solide ;
- **les questions mesurées sont des débuts de partie** : chaque question renvoie les 10 derniers échanges avec le suspect, donc les questions suivantes envoient plus de texte et coûtent un peu plus. Le coût réel d'une partie complète sera sans doute un peu au-dessus de la mesure ;
- **le facteur d'échecs (1,483)** est élevé : environ un tiers du coût vient d'appels ratés mais payés. Avec plus de parties, il devrait baisser.

#### 5.4 Pourquoi 4,99 €

Un mois Pro utilisé au maximum coûte **≈ 0,35 € d'IA d'après la mesure** (moins de 0,50 € selon l'estimation), soit environ 7 % du prix. Le reste du prix couvre :

- **les joueurs Free** : 3 enquêtes par mois chacun, à financer par les abonnés Pro ;
- **l'hébergement** : Render et Neon sont gratuits pour le projet, mais payants dès qu'on a de vrais joueurs ;
- **les frais de paiement** d'un vrai service de paiement, si le jeu était vendu ;
- **les améliorations** : nouveaux décors, nouveaux personnages, un modèle plus fort pour écrire les enquêtes.

Même si le coût réel était le double de la mesure, un mois Pro resterait sous 1 € d'IA. Le prix tient donc avec une bonne marge de sécurité.

**Marge réelle** (d'après `calcul_pricing`) : 4,99 € − 0,3532 € = **≈ 4,64 € par mois Pro utilisé au maximum**. Un joueur Free coûte au plus ≈ 0,02 € par mois : un seul abonné Pro couvre l'IA d'environ 200 joueurs Free.

---

### 6. Conformité légale

Le détail est dans notre fiche légale (`docs/fiche-legale.md`, devoir du 15 décembre). La page `/legal/` est liée depuis le pied de toutes les pages.

| Question | Notre réponse |
| --- | --- |
| Qui édite le site ? | Deux étudiants, projet gratuit, sans but commercial : nos noms et une adresse de contact. Enquêtes et personnages fictifs. |
| Ce qui est déposé sur l'appareil | Uniquement le nécessaire (session, protection des formulaires, messages, onglet ouvert) : pas de bannière de cookies. Les polices sont servies par notre site, aucune requête vers Google. |
| Données personnelles | Le compte et les parties, les appels au modèle (ni nom ni e-mail envoyés à l'IA), le journal des appels. Suppression du compte en un clic, avec mot de passe. |
| Le modèle parle et génère | « Vous parlez à une IA » avant la première question, « Généré par IA » sur chaque sortie. |
| Vente | Rien n'est vendu : les prix sont indicatifs, le passage en Pro est gratuit. |
| Hébergement | Render (Oregon) et Neon (Ohio), aux États-Unis. Le transfert est encadré par les clauses contractuelles types de la Commission européenne. |

**Corrigé depuis la revue n°3** : la page tarifs ne contredit plus la page légale (prix indicatif, PR #38), et les régions des hébergeurs sont vérifiées et écrites sur la page (PR #39).

**Reste ouvert** : la purge du journal des appels après la remise, promise par la page légale, se fera à la main (issue #37). Si le projet continuait, nous passerions l'application et la base en Europe (Francfort).

---

### 7. Accessibilité et téléphone

Le 26/12, nous avons audité les **12 écrans** du site, de l'accueil au tableau des coûts, sur ordinateur (1280 px) et sur téléphone (390 px). Référence : les principaux critères des WCAG 2.1, niveau AA. Ce n'est pas un audit de conformité complet : il faudrait pour cela un auditeur et de vrais utilisateurs.

**Méthode.** Un script pilote Chrome et lance **axe-core** (le moteur libre utilisé par Lighthouse) sur chaque écran. Il parcourt aussi la page au clavier, vérifie le focus visible, mesure les zones tactiles et la taille des champs, et teste la largeur de 320 px (zoom à 400 %).

| Contrôle (12 écrans) | Avant | Après |
| --- | --- | --- |
| Problèmes relevés par axe-core | 12, sur 9 écrans | **0** |
| Zones tactiles de moins de 44 px (téléphone) | 79 | **0** |
| Champs en moins de 16 px (l'iPhone zoome dessus) | 12 | **0** |
| Débordement horizontal à 320 px | 0 | 0 |
| Focus visible au clavier, fenêtres fermées par Échap | oui | oui |
| Animations coupées si le visiteur le demande | oui | oui |

**Les principales corrections** : une couleur de lien plus foncée sur le fond kraft (contraste de 4,2:1 porté à 6:1), la conversation et les tableaux de l'administrateur utilisables au clavier, le nom lu des cartes suspect qui reprend le texte visible, des boutons d'au moins 44 px, les champs en 16 px, une icône d'onglet. Une série de tests automatiques vérifie ces points à chaque modification (langue, un seul titre principal, texte alternatif, étiquette de chaque champ).

> **[À COMPLÉTER : essais manuels.]** Parcours d'une partie avec le lecteur d'écran NVDA, et sur un vrai téléphone (Android ou iPhone) : ce qui marche, ce qui gêne.

---

### 8. Bilan produit

#### 8.1 Les exigences du cours

| | Exigence | Statut | Où le voir |
| --- | --- | --- | --- |
| O1 | Une fonctionnalité IA centrale, sortie validée, stockée et réutilisée sans rappeler le modèle | **Fait** | Interrogatoire → réponse, stress et carnet (§2.3, §3) ; carnet, fiche et accusation sans IA |
| O2 | Au moins 4 entités métier reliées, données de démo | **Fait** | Enquête, suspects, objets, lieux, cartes, partie, carnet, fiche, accusation ; commande `charger_demo` |
| O3 | Comptes, 2 rôles, chacun ne voit que ses données, responsive | **Fait** | Joueur et administrateur, vérifié par le serveur (§4) ; audit téléphone (§7) |
| O4 | Journal des appels IA, tableau des coûts, quotas par palier | **Fait** | Tableau des coûts (§4), quotas vérifiés avant l'appel (§5.1) |
| O5 | 4 erreurs IA gérées et provocables par l'administrateur | **Fait** | §3 |
| O6 | Landing page, 2 paliers, quotas fondés sur les coûts observés | **Fait** (coûts mesurés le 29/12) | Accueil (§1), tarifs (§5) |
| O7 | Page légale, mention « Généré par IA », suppression du compte | **Fait** | §3, §4, §6 |

| Supplément | Statut |
| --- | --- |
| Sorties de l'IA par schéma JSON strict | Fait |
| Mémoire de conversation par suspect (10 derniers échanges) | Fait |
| Jouer à plusieurs avec un code d'invitation (6 enquêteurs) | Fait, ajouté en cours de route |
| Chaînage de modèles (un modèle pour écrire, un autre pour jouer) | Non fait : un seul modèle suffit pour le budget |
| Boucle d'amélioration de l'interrogatoire (cours, semaine 5) | Outils et règle prêts ; séries réelles non lancées |

#### 8.2 Ce que nous avons changé en route

- **HTMX → Vue 3** pour les écrans de jeu, après la revue n°1 (décision D-001). L'écran de partie a beaucoup d'états (onglets, jauges, fenêtres, messages d'erreur) : un framework les gère mieux. Vue est chargé sans étape de compilation, donc rien n'a changé pour l'hébergement.
- **Une fausse accusation n'élimine qu'un joueur** (D-002), au lieu de faire perdre toute l'équipe : c'est plus juste à plusieurs.
- **Les objets sont devenus les « outils du méfait »** (D-004) : en jouant, nous avons vu que le synopsis donnait souvent l'objet de la solution (« Qui a volé le saumon ? », avec le saumon parmi les objets). L'objet est maintenant ce qui a servi au méfait, comme l'arme au Cluedo, et le code refuse une enquête dont le titre ou le synopsis nomme un des outils.
- **Un faux fournisseur d'IA crédible** : chaque suspect a sa personnalité et ses tics, et les cartes parlent du thème choisi. Il nous a permis de tester et de faire des captures sans dépenser le budget.
- **La relecture des PR est devenue facultative** (D-003) : nos disponibilités sont très différentes, et l'attente bloquait l'avancement. La CI (tests, lint) reste obligatoire.

#### 8.3 Si le projet continuait

1. Un **mode classe** : un enseignant ouvre une enquête pour toute sa classe et suit les équipes.
2. **Héberger en Europe** et purger automatiquement le journal des appels.
3. Lancer la **boucle d'amélioration** sur les réponses des suspects, et comparer avec un modèle plus fort pour l'écriture des enquêtes.
4. Un vrai paiement pour le palier Pro, si les coûts réels le confirment.
5. Plus de décors et de personnages : chaque chat est un dessin vectoriel (SVG) écrit dans le code, qu'on peut décliner facilement.

#### 8.4 Ce que nous en retenons

Écrire d'abord le **contrat** entre le frontend et le backend (`docs/specification.md` : noms d'URL, données de chaque écran, schémas de l'IA) nous a permis de travailler en parallèle sans nous bloquer. Traiter la sortie de l'IA comme une donnée **non fiable**, à valider avant de l'enregistrer, a rendu le jeu robuste : une réponse mal formée devient un message clair, pas un plantage. Enfin, travailler avec un agent de programmation demande un cadre écrit (`AGENTS.md`) et une vérification systématique : tests, essais dans le navigateur, sorties réelles des commandes. Le détail de cette expérience est dans nos carnets métacognitifs.

---

### 9. Organisation du binôme

- **Répartition** : backend, IA et infrastructure pour Charlotte, frontend pour Loïc, avec des échanges (Loïc a aussi écrit des vues : données de démo, interrogatoire, cartes, accusation, rejoindre par code ; Charlotte a écrit l'écran « Nouvelle enquête » et la page légale). Le détail par tâche est dans `rapport/repartition-des-taches.pdf`.
- **Rôles du cours** : Charlotte est **lead technique backend** et **référente déploiement** (dépôt GitHub, Render, Neon, CI/CD, secrets) ; Loïc est **lead technique frontend** et **référent QA** (audit d'accessibilité, essais dans le navigateur, captures). Les tests automatiques sont écrits par les deux. Les rôles n'ont pas tourné comme le planning le proposait : chacun est resté sur son domaine, ce qui nous a fait gagner du temps mais a moins mélangé les compétences.
- **Planning prévu et réel** : le planning prévoyait **80 h pour Loïc et 77 h pour Charlotte** (46 tâches). Nous n'avons **pas relevé les heures réellement passées** : c'est la première chose que nous ferons au TFE. Ce que montre l'historique du dépôt : **55 pull requests fusionnées** (29 ouvertes par Charlotte, 26 par Loïc), environ 80 commits répartis à parts presque égales (41 pour Charlotte, 37 pour Loïc). Tirer une carte, accuser, rejoindre par code et la landing page complète, prévus pour les semaines 4 à 6, ont glissé jusqu'au 26 décembre ; la boucle d'amélioration de l'interrogatoire n'a servi qu'au comparatif de modèles.
- **Suivi** : chacun tient son dossier `docs/<prénom>/` (état, journal du jour, tickets). Une tâche = une branche = une pull request, nommée `revue-NN/nom-de-la-feature`. Quatre décisions d'équipe sont écrites dans `docs/decisions/` (D-001 Vue 3, D-002 accusation, D-003 relecture facultative, D-004 outils du méfait).
- **Relecture** : obligatoire au début, elle est devenue facultative le 26/12 (D-003), parce qu'elle bloquait l'avancement ; la CI (lint, migrations, 426 tests) est restée obligatoire et chaque PR signale ce qui touche au domaine de l'autre.
- **Agents** : le code est écrit par nos agents, encadrés par `AGENTS.md` (jamais de push sur `main`, tests et lint avant de dire « fini », chaque fichier expliqué). Nous relisons, testons dans le navigateur et en production, et décidons de chaque fusion.
