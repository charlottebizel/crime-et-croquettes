"""
eval/versions/exemple.py — Modèle de fichier pour essayer UNE idée dans un tour.

Copier ce fichier sous un nom parlant (ex. tour1_exemple_reponse.py), changer
une seule chose, puis :
    python manage.py eval_jouer tour1 --consigne tour1_exemple_reponse --essais 2
    python manage.py eval_duels --reference depart --nouvelle tour1 --tour 1 --idee "…"

Ici, l'exemple ne change rien : il reprend la consigne du jeu telle quelle.
Si l'idée est gardée, on la reporte ensuite dans ia/prompts.py (avec Charlotte).
"""

from ia.prompts import messages_interrogatoire


def messages(partie, suspect, question, stress):
    """Même rôle que ia.prompts.messages_interrogatoire, avec UNE idée changée."""
    messages_ = messages_interrogatoire(partie, suspect, question, stress)
    # Exemple d'idée (désactivé) : ajouter une réponse modèle à la fin de la consigne.
    # messages_[0]["content"] += "\n\nExemple de bonne réponse : …"
    return messages_
