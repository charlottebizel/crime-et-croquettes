"""Assemble le rapport final en un seul Markdown, puis un seul PDF (canevas : un rapport PDF).

Ordre : page de garde (membres, URL, modèle, correspondance avec le canevas),
partie produit (Loïc), partie technique (Charlotte). Chaque partie commence
sur une nouvelle page. Les trois fichiers sources restent séparés : chacun
modifie le sien, puis on relance ce script.

Usage (depuis la racine du projet) :
    pip install markdown          # une fois, comme pour fabriquer_pdf.py
    python rapport/assembler_rapport.py

Écrit rapport/rapport-final.md puis rapport/rapport-final.pdf.
"""

import subprocess
import sys
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent
PARTIES = ["rapport-final-couverture.md", "rapport-final-produit.md", "rapport-final-technique.md"]
SAUT_DE_PAGE = '\n\n<div style="break-before: page"></div>\n\n'


def sans_titre_du_jeu(texte: str) -> str:
    """Retire la ligne « # Crimes et Croquette » des parties : la page de garde la porte."""
    lignes = texte.splitlines()
    if lignes and lignes[0].strip() == "# Crimes et Croquette":
        lignes = lignes[1:]
    return "\n".join(lignes).strip()


def main() -> None:
    textes = []
    for i, nom in enumerate(PARTIES):
        texte = (DOSSIER / nom).read_text(encoding="utf-8")
        textes.append(texte.strip() if i == 0 else sans_titre_du_jeu(texte))
    sortie = DOSSIER / "rapport-final.md"
    sortie.write_text(SAUT_DE_PAGE.join(textes) + "\n", encoding="utf-8")
    print(f"Markdown écrit : {sortie}")
    subprocess.run([sys.executable, str(DOSSIER / "fabriquer_pdf.py"), str(sortie)], check=True)


if __name__ == "__main__":
    main()
