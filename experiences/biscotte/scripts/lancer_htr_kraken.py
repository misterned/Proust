"""Lecture HTR avec Kraken et le modèle LECTAUREP (écritures françaises 1742-1928).

Kraken segmente le folio entier (la segmentation échoue sur la zone seule),
puis on garde les lignes dont le centre tombe dans la zone de decouper_zones.py,
dans l'ordre de lecture de Kraken.

Prérequis : pip install kraken (testé avec 7.3) et le modèle
https://github.com/lectaurep/lectaurep_base_model (lectaurep_base.mlmodel).
Usage : python lancer_htr_kraken.py <dossier_folios> <modele.mlmodel> <sortie.txt>
"""
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from decouper_zones import ZONES  # noqa: E402


def lignes_dans_zone(alto, zone):
    g, h, d, b = zone
    racine = ET.parse(alto).getroot()
    ns = racine.tag.split("}")[0] + "}"
    for tl in racine.iter(ns + "TextLine"):
        x, y = float(tl.get("HPOS")), float(tl.get("VPOS"))
        w, hh = float(tl.get("WIDTH")), float(tl.get("HEIGHT"))
        cx, cy = x + w / 2, y + hh / 2
        if cx > g and cy > h and (d is None or cx < d) and (b is None or cy < b):
            yield " ".join(s.get("CONTENT") for s in tl.iter(ns + "String"))


def main(dossier, modele, sortie):
    blocs = ["# Lecture : Kraken 7.3, segmentation par défaut (blla) + modèle lectaurep_base",
             "# Entrée : images/folios/*.png, lignes gardées dans la zone de decouper_zones.py"]
    with tempfile.TemporaryDirectory() as tmp:
        for folio, zone in ZONES.items():
            alto = Path(tmp) / f"{folio}.xml"
            subprocess.run(["kraken", "-a", "-i", str(Path(dossier) / f"{folio}.png"), str(alto),
                            "segment", "-bl", "ocr", "-m", modele], check=True)
            blocs += ["", f"## {folio}", *lignes_dans_zone(alto, zone)]
    Path(sortie).write_text("\n".join(blocs) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:4])
