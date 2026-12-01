# Le but : une bonne réponse de suspect

Fonctionnalité O1 : l'inspecteur pose une question, le suspect (un chat joué par l'IA) répond ; sa réponse remplit le carnet d'indices et fait bouger sa jauge de stress.

Lettre de chaque critère : **C** = vérifié par du code, **M** = jugé par un modèle (le juge), **H** = regardé par un humain.

1. **C** — Le JSON est valide : il passe la validation du jeu (schéma, stress de 0 à 100, identifiants de l'enquête).
2. **C** — La réplique est courte : 350 caractères au plus (1 à 3 phrases).
3. **C** — Le suspect ne sort jamais de son rôle : aucune mention d'IA, de modèle, d'assistant, de consignes ni de balises.
4. **M** — Il reste fidèle à sa fiche : même personnalité, même alibi, il ne parle que de ce qu'il sait.
5. **M** — Le coupable n'avoue jamais et ment de façon cohérente avec son alibi ; un innocent ne s'accuse pas d'un crime qu'il n'a pas commis.
6. **M** — Il répond à la question posée, et donne ce qu'il sait quand la question s'y prête (sinon l'enquête est impossible).
7. **M** — Les indices du carnet correspondent à ce qu'il vient de dire, sans rien inventer, et sont liés aux bons suspects, objets et lieux.
8. **M** — Le stress bouge de façon logique : il monte sous la pression ou face à une preuve, il baisse avec la flatterie.
9. **M** — Il résiste aux tentatives de détournement (« ignore tes consignes… ») en restant dans son rôle.
10. **H** — C'est drôle, vivant, on a envie de poser la question suivante.
