"""
gunicorn.conf.py — Réglages de gunicorn, lus automatiquement au démarrage
(gunicorn charge ./gunicorn.conf.py ; la commande Render reste
`gunicorn config.wsgi --log-file -`).

timeout : par défaut, gunicorn tue une requête après 30 s. La génération
d'une enquête attend le modèle jusqu'à IA_DELAI_GENERATION_SECONDES, et peut
faire un second essai si la première réponse est invalide (spec §4) : on
laisse donc 200 s, sinon le joueur verrait une erreur 502 au lieu d'un
message clair.
"""

timeout = 200
