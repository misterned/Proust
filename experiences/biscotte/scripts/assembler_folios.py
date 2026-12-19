"""Assemble les captures d'écran qui se chevauchent en une image par folio.

Les captures Gallica (zoom navigateur) d'un même folio se recouvrent
verticalement et peuvent différer légèrement en cadrage et en échelle.
On recale chaque capture sur la précédente par une similitude (ORB + RANSAC),
puis on colle la partie nouvelle sous l'image déjà assemblée.

Usage : python assembler_folios.py <dossier_captures> <dossier_sortie>
Les captures sont nommées fNN_a.png, fNN_b.png, ... dans l'ordre de lecture.
"""
import sys
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np


def recaler(base, nouvelle):
    """Matrice 2x3 qui envoie `nouvelle` dans le repère de `base`."""
    orb = cv2.ORB_create(8000)
    g1 = cv2.cvtColor(base, cv2.COLOR_BGR2GRAY)
    g2 = cv2.cvtColor(nouvelle, cv2.COLOR_BGR2GRAY)
    k1, d1 = orb.detectAndCompute(g1, None)
    k2, d2 = orb.detectAndCompute(g2, None)
    paires = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(d2, d1, k=2)
    bonnes = [m for m, n in (p for p in paires if len(p) == 2) if m.distance < 0.75 * n.distance]
    src = np.float32([k2[m.queryIdx].pt for m in bonnes])
    dst = np.float32([k1[m.trainIdx].pt for m in bonnes])
    M, inliers = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=3)
    return M, int(inliers.sum())


def assembler(chemins):
    toile = cv2.imread(str(chemins[0]))
    for chemin in chemins[1:]:
        img = cv2.imread(str(chemin))
        M, n = recaler(toile, img)
        echelle = float(np.hypot(M[0, 0], M[1, 0]))
        h, w = img.shape[:2]
        coins = cv2.transform(np.float32([[[0, 0], [w, 0], [0, h], [w, h]]]), M)[0]
        bas = int(np.ceil(coins[:, 1].max()))
        largeur = toile.shape[1]
        hauteur = max(toile.shape[0], bas)
        posee = cv2.warpAffine(img, M, (largeur, hauteur), flags=cv2.INTER_CUBIC,
                               borderValue=(255, 255, 255))
        masque = cv2.warpAffine(np.full((h, w), 255, np.uint8), M, (largeur, hauteur))
        nouvelle = np.full((hauteur, largeur, 3), 255, np.uint8)
        nouvelle[: toile.shape[0]] = toile
        # On ne remplace que sous la toile existante : le haut déjà lu reste intact.
        zone = np.zeros((hauteur, largeur), bool)
        zone[toile.shape[0]:] = True
        zone &= masque > 0
        nouvelle[zone] = posee[zone]
        print(f"  {chemin.name}: {n} points appariés, échelle {echelle:.3f}, "
              f"décalage vertical {M[1, 2]:.0f} px")
        toile = nouvelle
    return toile


def main(entree, sortie):
    groupes = defaultdict(list)
    for p in sorted(Path(entree).glob("f*_*.png")):
        groupes[p.stem.split("_")[0]].append(p)
    Path(sortie).mkdir(parents=True, exist_ok=True)
    for folio, chemins in sorted(groupes.items()):
        print(folio)
        cv2.imwrite(str(Path(sortie) / f"{folio}.png"), assembler(chemins))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
