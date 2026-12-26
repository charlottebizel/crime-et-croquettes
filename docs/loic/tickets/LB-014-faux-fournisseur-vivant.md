---
id: LB-014
titre: Faux fournisseur plus vivant — réponses par suspect, cartes personnalisées
statut: en cours
membre: Loïc
branche: revue-04/faux-fournisseur-vivant
créé: 2026-12-26
mis-à-jour: 2026-12-26
---
## Objectif

En local (`IA_FOURNISSEUR=faux`), tous les suspects répondaient les 3 mêmes phrases à tour de rôle, et les 6 cartes disaient toutes « Une preuve irréfutable, trouvée par la brigade ». Constaté par Loïc en jouant le 26/12. Le faux fournisseur doit donner des parties locales crédibles pour tester, sans appel réseau et pour un coût de 0.

## Critères d'acceptation

- [x] Le faux ne lit que les messages reçus, comme le vrai modèle (règle IA n° 4) : fiche du suspect, « SECRET ABSOLU », stress, question.
- [x] Interrogatoire selon le sujet de la question : alibi, témoignage avec indice lié aux éléments cités, accusation, secret, compliment, autre. Le stress bouge en conséquence, le coupable stresse plus et n'avoue jamais ; sous forte pression, le suspect lâche son secret.
- [x] Deux suspects ne répondent pas la même chose ; même entrée, même sortie (plus de compteur commun).
- [x] Génération : 5 fiches différentes ; le savoir des innocents mène au lieu, à l'objet et au coupable ; 6 cartes au texte propre ; le méfait suit le thème (vase, saumon, canapé).
- [x] Toujours valide : les 125 solutions × 3 thèmes passent `valider_generation`, chaque réponse passe `valider_interrogatoire`.
- [x] Tests : `ia/test_faux.py` (46 tests).
- [x] Essayé dans le navigateur sur une nouvelle partie (les parties existantes gardent leurs anciens textes, enregistrés en base).
- Relecture de Charlotte : plus obligatoire avant la fusion (règle du groupe changée le 26/12).

## Notes

- 2026-12-26 : écrit par l'agent. Fichiers : `ia/fournisseurs/faux.py` (domaine de Charlotte, réécrit ; noms, apparences et signature `completer` inchangés), `ia/test_faux.py` (nouveau), `docs/specification.md` (§7.6).
- Ça reste du faux : ce n'est pas un essai du vrai modèle, et ça ne remplace pas les vrais coûts pour le rapport final.
- Le secret de Mistigri (« J'ai griffé le canapé la semaine dernière ») fait une fausse piste amusante dans l'affaire du canapé ; ce n'est jamais le méfait.
- 2026-12-26 (fin de session) : PR #45 fusionnée dans `main` par Qoquan, sans relecture (elle n'est plus obligatoire depuis le 26/12). Essai navigateur fait par l'agent le 26/12 (case cochée) : une nouvelle partie au thème « le canapé du salon » donne « L'affaire du canapé lacéré », et le témoignage de Duchesse arrive dans le carnet avec ses liens.
