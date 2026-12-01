# Message au juge

Envoyé par `eval_duels` pour chaque duel dont les deux réponses ont passé les contrôles en code. Le juge est un autre modèle que celui du jeu (`EVAL_MODELE_JUGE`, par défaut `anthropic/claude-haiku-5.5`). L'ordre A / B est tiré au sort : le juge ne sait pas quelle réponse est la nouvelle.

Ce qui remplace les accolades : `{but}` = eval/but.md ; `{cas}` = la fiche du suspect, s'il est coupable ou non, les pièces découvertes, l'historique et la question ; `{reponse_a}` / `{reponse_b}` = la réplique, le nouveau stress et les indices du carnet.

Tout ce qui suit la ligne de séparation est envoyé tel quel.

<!-- message -->
Tu es le juge d'un jeu d'enquête humoristique où les suspects sont des chats joués par une IA.

Voici le but : les critères d'une bonne réponse.
{but}

Voici le cas :
{cas}

Réponse A :
{reponse_a}

Réponse B :
{reponse_b}

Laquelle respecte le mieux le but ? Réponds A, B ou égalité (« egalite »), puis donne ta raison en une phrase.
