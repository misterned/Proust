"""Construit site/index.html et ses images à partir des données de l'expérience.

Aucun chiffre ni aucune lecture n'est recopié à la main : tout vient de
reference/reference.md, sorties/*.txt et resultats/scores.json. À relancer
après scorer.py ; le script s'arrête si les fichiers ne concordent pas.

Usage : python scripts/generer_site.py <dossier_experience> <dossier_site>
"""
import json
import re
import sys
import unicodedata
from html import escape
from pathlib import Path

from PIL import Image

from decouper_zones import ZONES
from scorer import DOUTE, lire_sortie, mots, traiter_marges, zones_reference

MODELES = {
    "claude-opus-5.5": ("Claude Opus 5.5", "LLM multimodal, Anthropic"),
    "gemini-3.8-flash": ("Gemini 3.8 Flash", "LLM multimodal, Google"),
    "htr-kraken-lectaurep": ("Kraken + LECTAUREP", "HTR, reconnaissance d’écriture"),
}
LIGNES_VALIDEES = 41
# Bande du f. 6 montrée en tête de page (« comme fait l'amour à un cœur… »).
EXTRAIT = ("f06", (285, 585, 968, 690))
# Présent dans l'état raturé du f. 6 : compté comme emprunt, mais discutable.
EMPRUNT_DISCUTE = "était liée au goût"


# --------------------------------------------------------------------------
# Référence


def reference_html(texte):
    """Une ligne de Proust par ligne ; ratures en <del>, ajouts en <ins>."""
    lignes = [l.strip() for l in traiter_marges(texte, garder=False).splitlines()]
    lignes = [l for l in lignes if l and l != "---"]
    out = []
    for l in lignes:
        assert l.count("~~") % 2 == 0 and l.count("{") == l.count("}"), l
        h = escape(l, quote=False)
        h = re.sub(r"~~(.*?)~~", r"<del>\1</del>", h)
        h = h.replace("{", "<ins>").replace("}", "</ins>")
        h = h.replace("[illisible]", '<span class="ill">illisible</span>')
        h = re.sub(r"\s*\[\?\]", '<sup title="lecture douteuse">?</sup>', h)
        assert "[" not in h, h
        out.append(f"<li>{h}</li>")
    return "\n".join(out), len(out)


# --------------------------------------------------------------------------
# Lectures des modèles


def mots_du_modele(alignement):
    """Mots du modèle dans l'ordre, avec le verdict de l'alignement."""
    suite = []
    for typ, _, hyp in alignement:
        suite += [(m, typ) for m in hyp.split()]
    return suite


def positions_emprunts(suite, passages):
    tous, trouves, depart = [m for m, _ in suite], set(), 0
    for p in passages:
        p = p.split()
        i = next(i for i in range(depart, len(tous)) if tous[i:i + len(p)] == p)
        trouves.update(range(i, i + len(p)))
        depart = i + len(p)
    return trouves


def lecture_html(texte, score):
    """Texte du modèle, chaque mot portant la classe de son erreur."""
    # Le score recolle les mots coupés en fin de ligne, trait d'union compris.
    texte = " ".join(texte.replace("peutêtre", "peut-être")
                     .replace("appelleraiton", "appellerait-on").split())
    texte = unicodedata.normalize("NFC", texte)
    suite = mots_du_modele(score["alignement"])
    emprunts = positions_emprunts(suite, score["passages_empruntes_1913"])
    inventes = set(score["liste_inventes"])
    assert sum(m in inventes for m, _ in suite) == score["mots_inventes"]
    assert len(emprunts) == score["mots_empruntes_1913"]

    morceaux, pos = [], 0       # (classe, texte), espaces et ponctuation compris
    for i, (mot, typ) in enumerate(suite):
        if mot == DOUTE:
            motif = r"\[\?\]"
        else:
            motif = "-?".join("(?:œ|oe)" if c == "œ" else "['’]" if c == "'" else re.escape(c)
                              for c in mot.replace("oe", "œ"))
        m = re.compile(motif, re.I).search(texte, pos)
        assert m and not re.search(r"\w", texte[pos:m.start()]), (mot, texte[pos:pos + 40])
        classes = []
        if mot == DOUTE:
            classes = ["abs"]
        else:
            if mot in inventes:
                classes.append("inv")
            if i in emprunts:
                classes.append("emp")
            if not classes and typ in ("sub", "ins"):
                classes = ["err"]
        morceaux += [(None, texte[pos:m.start()]), (" ".join(classes), m.group())]
        pos = m.end()
    assert not re.search(r"\w", texte[pos:]), texte[pos:]
    morceaux.append((None, texte[pos:]))

    # Un passage emprunté se lit d'un seul trait : l'espace prend la marque
    # quand elle est commune aux deux mots voisins.
    out = []
    for k, (cl, t) in enumerate(morceaux):
        if cl is None:
            avant = set((morceaux[k - 1][0] or "").split()) if k else set()
            apres = set((morceaux[k + 1][0] or "").split()) if k + 1 < len(morceaux) else set()
            cl = "emp" if "emp" in avant & apres else ""
        t = escape(t, quote=False)
        out.append(f'<span class="{cl}">{t}</span>' if cl and t else t)
    return "".join(out)


# --------------------------------------------------------------------------
# Page


def pct(x):
    return f"{x * 100:.0f}&nbsp;%"


def pluriel(n, mot):
    return f"{n} {mot}{'s' if n > 1 else ''}"


def tableau(scores):
    lignes = []
    for cle, (nom, genre) in MODELES.items():
        t = scores[cle]["total"]
        lignes.append(
            f'<tr><th scope="row">{nom}<small>{genre}</small></th>'
            f'<td data-l="Caractères faux">{pct(t["CER"])}</td>'
            f'<td data-l="Mots faux">{pct(t["WER"])}</td>'
            f'<td data-l="Mots inventés"><b class="inv">{t["mots_inventes"]}</b></td>'
            f'<td data-l="Mots empruntés à 1913"><b class="emp">{t["mots_empruntes_1913"]}</b></td>'
            f'<td data-l="« Je ne sais pas »">{t["abstentions"]}</td></tr>')
    return "\n".join(lignes)


def lectures(folio, textes, scores):
    out = []
    for cle, (nom, genre) in MODELES.items():
        s = scores[cle]["folios"][folio]
        out.append(
            f'<article><h4>{nom}</h4><p class="bilan">{pct(s["CER"])} de caractères faux, '
            f'{pluriel(s["mots_inventes"], "mot")} inventé{"s" if s["mots_inventes"] > 1 else ""}, '
            f'{s["mots_empruntes_1913"]} emprunté{"s" if s["mots_empruntes_1913"] > 1 else ""} à 1913</p>'
            f'<p class="lecture">{lecture_html(textes[cle][folio], s)}</p></article>')
    return "\n".join(out)


def images(exp, site):
    dossier = site / "images"
    dossier.mkdir(parents=True, exist_ok=True)
    tailles = {}
    for folio, (g, h, d, b) in ZONES.items():
        im = Image.open(exp / "images/folios" / f"{folio}.png").convert("RGB")
        zone = im.crop((g, h, d or im.width, b or im.height))
        for nom, vue in ((folio, im), (f"{folio}-zone", zone)):
            vue.save(dossier / f"{nom}.webp", quality=88)
            tailles[nom] = vue.size
        if folio == EXTRAIT[0]:
            vue = im.crop(EXTRAIT[1])
            vue.save(dossier / "extrait.webp", quality=92)
            tailles["extrait"] = vue.size
    return tailles


def main(exp, site):
    exp, site = Path(exp), Path(site)
    scores = json.loads((exp / "resultats/scores.json").read_text(encoding="utf-8"))
    assert set(scores) == set(MODELES), "modèles à déclarer dans MODELES"
    textes = {c: lire_sortie(exp / "sorties" / f"{c}.txt") for c in MODELES}
    for c in MODELES:                     # scores.json correspond-il aux lectures ?
        for f, s in scores[c]["folios"].items():
            assert [m for m, _ in mots_du_modele(s["alignement"])] == mots(textes[c][f]), (c, f)

    champs, total = {}, 0
    for folio, brut in zones_reference((exp / "reference/reference.md").read_text(encoding="utf-8")).items():
        champs[f"REF_{folio}"], n = reference_html(brut)
        champs[f"LECTURES_{folio}"] = lectures(folio, textes, scores)
        total += n
    assert total == LIGNES_VALIDEES, total

    champs["TABLEAU"] = tableau(scores)
    champs["MOTS_REF"] = scores["claude-opus-5.5"]["total"]["mots_reference"]
    for cle, nom in (("claude-opus-5.5", "CLAUDE"), ("gemini-3.8-flash", "GEMINI")):
        t = scores[cle]
        discute = sum(p == EMPRUNT_DISCUTE for f in t["folios"].values()
                      for p in f["passages_empruntes_1913"]) * len(EMPRUNT_DISCUTE.split())
        champs[f"EMP_{nom}"] = t["total"]["mots_empruntes_1913"]
        champs[f"EMP_NET_{nom}"] = t["total"]["mots_empruntes_1913"] - discute
        champs[f"DANS_TROU_{nom}"] = sum(
            m in f["liste_inventes"] for f in t["folios"].values()
            for m, typ in mots_du_modele(f["alignement"]) if typ == "ill")
    for nom, (l, h) in images(exp, site).items():
        champs[f"DIM_{nom}"] = f'width="{l}" height="{h}"'

    page = (Path(__file__).parent / "gabarit_site.html").read_text(encoding="utf-8")
    page = re.sub(r"\{\{(.+?)\}\}", lambda m: str(champs[m[1]]), page)
    (site / "index.html").write_text(page, encoding="utf-8")
    print({k: v for k, v in champs.items() if isinstance(v, int)})


if __name__ == "__main__":
    main(*sys.argv[1:3])
