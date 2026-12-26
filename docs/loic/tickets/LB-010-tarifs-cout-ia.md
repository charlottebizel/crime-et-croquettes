---
id: LB-010
titre: Page tarifs — afficher le coût IA mesuré de chaque palier
statut: en cours
membre: Loïc
branche: revue-04/tarifs-cout-ia
créé: 2026-12-26
mis-à-jour: 2026-12-26
---
## Objectif

La page `/tarifs/` affiche des prix, mais rien ne montre d'où ils viennent. Elle doit montrer le coût IA **réel** de chaque palier, lu dans le journal `AppelIA` avec le calcul de `gestion.pricing` (le même que `python manage.py calcul_pricing`), et expliquer en quelques lignes comment ce coût est calculé.

Exigence O6. Décision de Loïc (26/12) : le prix Pro reste à 4,99 €. Il couvre le coût IA, les joueurs Free, l'hébergement et finance les améliorations. La marge n'est pas affichée sur la page : elle va dans le rapport.

## Critères d'acceptation

- [x] Sous chaque palier : « Coût IA mesuré : une enquête ≈ x € · un mois au maximum ≈ y € » (4 décimales).
- [x] Encadré « Comment ce prix est calculé » : G, Q, nombre d'appels mesurés, facteur d'échecs, formule, date et source du taux.
- [x] Sans au moins une génération et une question réelles : « pas encore mesuré », jamais 0 €. Les appels du faux fournisseur ne comptent pas.
- [x] Aucun appel réseau supplémentaire à chaque visite : taux en cache 6 h, taux de secours si l'API ne répond pas.
- [x] Marge non affichée ; « Prix indicatif, rien n'est vendu » toujours présent (fiche légale).
- [x] Tests : 3 nouveaux dans `gestion/test_pricing.py`.
- [ ] Vérifié dans le navigateur (local : « pas encore mesuré »).
- [ ] Vérifié en production avec de vrais coûts, après les premières vraies parties (Charlotte).
- Relecture de Charlotte : plus obligatoire avant la fusion (règle du groupe changée le 26/12).

## À mettre dans le rapport final

- La sortie de `python manage.py calcul_pricing` lancée en production : G, Q, facteur d'échecs, tableau par palier (partie type, mois maximal, marge).
- La capture de `/tarifs/` avec les coûts mesurés.
- La justification du prix de 4,99 € : coût IA d'un mois Pro maximal (estimé à 0,41–0,45 € le 26/12, à remplacer par le chiffre réel), joueurs Free financés, hébergement, frais de paiement, améliorations.

## Notes

- 2026-12-26 : écrit par l'agent. Fichiers : `pages/views.py` (domaine de Charlotte : la vue appelle `calculer()` et `taux_du_jour()`), `templates/pages/tarifs.html`, `gestion/test_pricing.py` (domaine de Charlotte : fixture `sans_reseau` pour les tests de la page, 3 tests), `docs/specification.md` (§5.1 contexte, §10), `docs/fiche-legale.md` (numéros de ligne de `tarifs.html` recalés : 23 et 57). Le PDF de la fiche légale n'est pas régénéré.
- 2026-12-26 (fin de session) : PR #41 fusionnée dans `main` par Qoquan, sans relecture (elle n'est plus obligatoire depuis le 26/12). Reste : l'essai dans le navigateur, les vrais coûts en production (après de vraies parties, avec Charlotte).
