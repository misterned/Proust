"""Découpe, dans chaque folio assemblé, la zone soumise aux modèles.

Zone = colonne principale (à droite du filet rouge), et pour le f. 5
seulement le bas de page, à partir de « Il y avait bien des années ».
Tous les modèles reçoivent exactement ces images.

Usage : python decouper_zones.py <dossier_folios> <dossier_sortie>
"""
import sys
from pathlib import Path

from PIL import Image

# (gauche, haut, droite, bas) en pixels des images assemblées ; None = bord.
ZONES = {
    "f05": (280, 905, None, None),
    "f06": (280, 100, None, None),
}

def main(entree, sortie):
    Path(sortie).mkdir(parents=True, exist_ok=True)
    for folio, (g, h, d, b) in ZONES.items():
        im = Image.open(Path(entree) / f"{folio}.png")
        boite = (g, h, d or im.width, b or im.height)
        im.crop(boite).save(Path(sortie) / f"{folio}_zone.png")
        print(folio, boite)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
