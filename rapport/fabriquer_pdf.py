"""Fabrique le PDF d'un rapport écrit en Markdown (ex. rapport-final-produit.md).

Étapes : Markdown → HTML (police Inter du projet, légende sous chaque capture)
→ impression en PDF par Chrome sans fenêtre. Rien n'est envoyé sur Internet.

Usage (depuis la racine du projet) :
    pip install markdown          # une fois ; pas dans requirements.txt, le site n'en a pas besoin
    python rapport/fabriquer_pdf.py rapport/rapport-final-produit.md

Le PDF est écrit à côté du .md, avec le même nom (.pdf).
Chrome est cherché à son emplacement habituel ; sinon, variable CHROME.
"""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

RACINE = Path(__file__).resolve().parent.parent
POLICES = RACINE / "static" / "fonts"
CHROMES = [
    os.environ.get("CHROME", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome",
]

# Mise en page A4, couleurs du thème (rouge encre, kraft).
STYLE = """
@font-face { font-family: Inter; font-weight: 400; src: url("POLICES/inter-400.woff2"); }
@font-face { font-family: Inter; font-weight: 600; src: url("POLICES/inter-600.woff2"); }
@font-face { font-family: Inter; font-weight: 700; src: url("POLICES/inter-700.woff2"); }
@page { size: A4; margin: 18mm 16mm; }
body { font-family: Inter, sans-serif; font-size: 10pt; line-height: 1.5; color: #1d2230; }
h1 { font-size: 24pt; margin: 0 0 2mm; }
h2 { font-size: 15pt; margin: 0 0 2mm; color: #8E2620; }
h3 { font-size: 13pt; margin: 8mm 0 2mm; border-bottom: 1px solid #d7cfb8;
     padding-bottom: 1mm; break-after: avoid; }
h4 { font-size: 11pt; margin: 5mm 0 1.5mm; break-after: avoid; }
p, li { margin: 1.5mm 0; }
blockquote { margin: 3mm 0; padding: 2mm 4mm; background: #f6efdc; border-left: 3px solid #b8892b; }
table { border-collapse: collapse; width: 100%; margin: 3mm 0; font-size: 8.8pt;
        break-inside: avoid; }
th, td { border: 1px solid #d7cfb8; padding: 1.2mm 2mm; text-align: left; vertical-align: top; }
th { background: #f1ead6; }
img { max-width: 100%; max-height: 88mm; display: block; margin: 3mm auto 1mm;
      border: 1px solid #c9c2ad; }
td img { max-height: 80mm; margin: 0 auto; }
figure { margin: 3mm 0; break-inside: avoid; }
figcaption { font-size: 8.5pt; font-style: italic; color: #555; text-align: center;
             margin-top: 1mm; }
hr { border: 0; border-top: 1px solid #d7cfb8; margin: 6mm 0; }
code { font-size: 8.8pt; background: #f1ead6; padding: 0 1mm; border-radius: 2px; }
"""


def en_html(source: Path) -> str:
    """Le Markdown devient une page HTML complète, prête à imprimer."""
    texte = source.read_text(encoding="utf-8")
    corps = markdown.markdown(texte, extensions=["tables", "sane_lists"])
    # Une image seule dans son paragraphe reçoit une légende : son texte alternatif.
    corps = re.sub(
        r'<p>(<img alt="([^"]*)" src="[^"]*" ?/?>)</p>',
        r"<figure>\1<figcaption>\2</figcaption></figure>",
        corps,
    )
    titre = source.stem.replace("-", " ")
    style = STYLE.replace("POLICES", POLICES.as_uri())
    # <base> : les images (chemins relatifs au .md) restent trouvables.
    return (
        f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">'
        f'<base href="{source.parent.resolve().as_uri()}/"><title>{titre}</title>'
        f"<style>{style}</style></head><body>{corps}</body></html>"
    )


def trouver_chrome() -> str:
    for chemin in CHROMES:
        if chemin and Path(chemin).exists():
            return chemin
    sys.exit("Chrome introuvable : indiquez son chemin dans la variable CHROME.")


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Usage : python rapport/fabriquer_pdf.py rapport/<fichier>.md")
    source = Path(sys.argv[1]).resolve()
    sortie = source.with_suffix(".pdf")
    with tempfile.TemporaryDirectory() as dossier:
        page = Path(dossier) / "rapport.html"
        page.write_text(en_html(source), encoding="utf-8")
        subprocess.run(
            [
                trouver_chrome(),
                "--headless=new",
                "--disable-gpu",
                "--no-pdf-header-footer",
                "--allow-file-access-from-files",
                f"--user-data-dir={Path(dossier) / 'profil'}",
                f"--print-to-pdf={sortie}",
                page.as_uri(),
            ],
            check=True,
            capture_output=True,
        )
    print("PDF écrit :", sortie)


if __name__ == "__main__":
    main()
