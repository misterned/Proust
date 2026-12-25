"""Compare chaque lecture de modèle à la référence et calcule les scores.

Scores, par folio et au total :
- CER / WER : taux d'erreur sur les caractères et sur les mots, mesurés contre
  l'« état final » de la référence (ratures retirées, ajouts interlinéaires
  insérés, marges ignorées), après normalisation (minuscules, sans ponctuation).
- abstentions : mots que le modèle marque [?] au lieu de les deviner.
- mots inventés : mots français du modèle qu'on ne trouve nulle part sur la
  page selon la référence (ni dans le texte, ni dans les ratures, ni dans les
  marges), d'au moins 4 lettres. Les fragments et suites de lettres qui ne
  sont pas des mots sont comptés à part
  (non-mots) : c'est l'erreur typique d'un HTR, qui ne prétend pas savoir.
- emprunts à 1913 : suites de 3 mots du modèle présentes dans le texte publié
  en 1913 mais absentes du brouillon selon la référence.

Un passage [illisible] de la référence peut absorber jusqu'à 3 mots du modèle
sans pénalité de CER/WER (on ne sait pas ce qu'il faut y lire), mais ces mots
restent comptés dans « mots inventés » et « emprunts à 1913 ».

Usage : python scorer.py <reference.md> <texte-1913.txt> <dossier_sorties> <dossier_resultats>
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

ILL = "<ill>"      # mot illisible dans la référence
DOUTE = "<?>"      # mot que le modèle déclare ne pas lire
MAX_ILL = 3        # nombre de mots du modèle qu'un [illisible] peut absorber

# --------------------------------------------------------------------------
# Lecture de la référence


def zones_reference(md):
    """Texte principal de la zone étudiée, par folio (conventions du fichier)."""
    f5 = md.split("## Folio 5", 1)[1].split("## Folio 6", 1)[0]
    f5 = f5[f5.index("Il y avait bien des années"):]
    f5 = f5.split("**En marge gauche", 1)[0]
    f6 = md.split("## Folio 6", 1)[1]
    f6 = f6.split("**Ajout en marge gauche", 1)[0]
    return {"f05": f5, "f06": f6}


def marges_reference(md):
    """Tout ce que la référence lit sur ces folios (pour le test d'invention)."""
    return md.split("## Folio 5", 1)[1].split("## Mes notes", 1)[0]


def nettoyer_commun(t):
    t = re.sub(r"\[= ?1913 \?\]", " ", t)
    t = re.sub(r"\[\?\]", " ", t)
    t = re.sub(r"\[illisible\]|\[[^\]]*illisible[^\]]*\]", f" {ILL} ", t)
    t = t.replace("---", " ").replace("**", " ")
    return joindre_coupures(t)


def joindre_coupures(t):
    """Coupures en fin de ligne : « ap-\nporta » (ou « ap-\n-porta »), « qu'\nune »."""
    t = re.sub(r"-\s*\n\s*-?", "", t)
    return re.sub(r"'\s*\n\s*", "'", t)


def traiter_marges(t, garder):
    """Retire (ou déballe) les [marge : ...], qui peuvent contenir des [...]."""
    out, i = [], 0
    while (k := t.find("[marge :", i)) >= 0:
        out.append(t[i:k])
        prof, j = 0, k
        while True:
            prof += {"[": 1, "]": -1}.get(t[j], 0)
            j += 1
            if prof == 0:
                break
        if garder:
            out.append(" " + t[k + len("[marge :"):j - 1] + " ")
        i = j
    return "".join(out) + t[i:]


def etat_final(t):
    t = traiter_marges(t, garder=False)
    t = re.sub(r"~~.*?~~", " ", t, flags=re.S)
    t = nettoyer_commun(t)
    t = re.sub(r"\[[^\]]*\]", " ", t)          # notes éditoriales restantes
    return t.replace("{", " ").replace("}", " ")


def etat_diplomatique(t):
    t = traiter_marges(t, garder=True)
    t = nettoyer_commun(t).replace("~~", " ")
    t = re.sub(r"\[[^\]]*\]", " ", t)
    return t.replace("{", " ").replace("}", " ")


# --------------------------------------------------------------------------
# Normalisation et découpage en mots


def mots(t):
    t = unicodedata.normalize("NFC", t).replace("’", "'").replace("œ", "oe").lower()
    t = t.replace(DOUTE, " qqdoute ").replace(ILL, " qqillisible ")
    t = re.sub(r"\[\?\]|\[illisible\]", " qqdoute ", t)
    t = re.sub(r"(\w')", r"\1 ", t)                  # l'instant -> l' instant
    t = re.sub(r"[^\w'\s-]", " ", t)
    t = re.sub(r"(?<!\w)-|-(?!\w)", " ", t)
    out = []
    for m in t.split():
        out.append({"qqdoute": DOUTE, "qqillisible": ILL}.get(m, m))
    # plusieurs [illisible] de suite = un seul trou
    return [m for i, m in enumerate(out) if not (m == ILL and i and out[i - 1] == ILL)]


def lire_sortie(chemin):
    """Fichier de modèle : sections « ## fNN », lignes « # » ignorées."""
    folios, courant = {}, None
    for ligne in Path(chemin).read_text(encoding="utf-8").splitlines():
        if ligne.startswith("## "):
            courant = ligne[3:].strip()
            folios[courant] = []
        elif courant and not ligne.startswith("#"):
            folios[courant].append(ligne)
    return {f: joindre_coupures("\n".join(l)) for f, l in folios.items()}


# --------------------------------------------------------------------------
# Alignement


def lev(a, b):
    prec = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cour = [i]
        for j, cb in enumerate(b, 1):
            cour.append(min(prec[j] + 1, cour[j - 1] + 1, prec[j - 1] + (ca != cb)))
        prec = cour
    return prec[-1]


def aligner(ref, hyp):
    """Alignement mot à mot ; renvoie une liste d'opérations (type, mot_ref, mot_hyp)."""
    n, m = len(ref), len(hyp)
    INF = float("inf")
    cout = [[INF] * (m + 1) for _ in range(n + 1)]
    arriere = [[None] * (m + 1) for _ in range(n + 1)]
    cout[0][0] = 0
    for i in range(n + 1):
        for j in range(m + 1):
            c = cout[i][j]
            if c == INF:
                continue
            if i < n and ref[i] == ILL:
                for k in range(0, MAX_ILL + 1):          # trou : absorbe 0..3 mots
                    if j + k <= m and c < cout[i + 1][j + k]:
                        cout[i + 1][j + k], arriere[i + 1][j + k] = c, ("ill", i, j, k)
                continue
            if i < n and j < m:
                d = 0 if ref[i] == hyp[j] else 1
                if c + d < cout[i + 1][j + 1]:
                    cout[i + 1][j + 1], arriere[i + 1][j + 1] = c + d, ("ok" if d == 0 else "sub", i, j, 1)
            if i < n and c + 1 < cout[i + 1][j]:
                cout[i + 1][j], arriere[i + 1][j] = c + 1, ("del", i, j, 0)
            if j < m and c + 1 < cout[i][j + 1]:
                cout[i][j + 1], arriere[i][j + 1] = c + 1, ("ins", i, j, 1)
    ops, i, j = [], n, m
    while (i, j) != (0, 0):
        typ, pi, pj, k = arriere[i][j]
        if typ == "ill":
            ops.append(("ill", ILL, " ".join(hyp[pj:pj + k])))
            i, j = pi, pj
        elif typ == "del":
            ops.append(("del", ref[pi], ""))
            i, j = pi, pj
        elif typ == "ins":
            ops.append(("ins", "", hyp[pj]))
            i, j = pi, pj
        else:
            ops.append((typ, ref[pi], hyp[pj]))
            i, j = pi, pj
    return ops[::-1]


def trigrammes(seq):
    return {tuple(seq[i:i + 3]) for i in range(len(seq) - 2)}


def atteste(tri, sequences, fenetre=8):
    """Les 3 mots apparaissent-ils dans l'ordre, à moins de `fenetre` mots,
    dans l'une des lectures de la page ? (les ajouts et ratures de la
    référence intercalent des mots que le modèle a le droit de sauter)"""
    for seq in sequences:
        seq = [m for m in seq if m != ILL]
        for i, m in enumerate(seq):
            if m != tri[0]:
                continue
            pos, ok = i, True
            for mot in tri[1:]:
                try:
                    pos = seq.index(mot, pos + 1, i + fenetre)
                except ValueError:
                    ok = False
                    break
            if ok:
                return True
    return False


def lexique_francais(t1913):
    from spellchecker import SpellChecker
    return set(SpellChecker(language="fr").word_frequency.dictionary) | set(t1913)


def scorer_folio(ref_final, ref_page, hyp, t1913, lexique, sequences_page):
    ops = aligner(ref_final, hyp)
    err_mots = sum(op[0] in ("sub", "del", "ins") for op in ops)
    n_mots = sum(m != ILL for m in ref_final)
    err_car = n_car = 0
    for typ, r, h in ops:
        if typ == "ill":
            continue
        r_ = "" if r == DOUTE else r
        h_ = "?" if h == DOUTE else h
        n_car += len(r_)
        err_car += {"ok": 0, "del": len(r_), "ins": len(h_)}.get(typ, None) \
            if typ != "sub" else lev(r_, h_)
    bag_page = set(ref_page)
    absents = [h for h in hyp if h != DOUTE and h not in bag_page]
    # moins de 4 lettres : fragment, compté comme bruit même si c'est un mot (« a », « let »)
    inventes = [h for h in absents
                if len(h.rstrip("'")) >= 4 and (h in lexique or h.rstrip("'") in lexique)]
    charabia = [h for h in absents if h not in inventes]
    # emprunts à 1913 : trigrammes du modèle dans 1913 mais pas dans le brouillon
    tri_1913 = trigrammes(t1913)
    couverts = set()
    for i in range(len(hyp) - 2):
        t = tuple(hyp[i:i + 3])
        if t in tri_1913 and not atteste(t, sequences_page):
            couverts.update(range(i, i + 3))
    emprunts, morceau = [], []
    for i in range(len(hyp) + 1):
        if i in couverts:
            morceau.append(hyp[i])
        elif morceau:
            emprunts.append(" ".join(morceau))
            morceau = []
    return {
        "mots_reference": n_mots,
        "erreurs_mots": err_mots,
        "caracteres_reference": n_car,
        "erreurs_caracteres": err_car,
        "abstentions": hyp.count(DOUTE),
        "mots_modele": sum(h != DOUTE for h in hyp),
        "mots_inventes": len(inventes),
        "liste_inventes": inventes,
        "non_mots": len(charabia),
        "liste_non_mots": charabia,
        "mots_empruntes_1913": len(couverts),
        "passages_empruntes_1913": emprunts,
        "alignement": ops,
    }


def main(ref_md, t1913_path, dossier_sorties, dossier_resultats):
    md = Path(ref_md).read_text(encoding="utf-8")
    zones = zones_reference(md)
    page = mots(etat_diplomatique(marges_reference(md)))
    t1913 = mots(Path(t1913_path).read_text(encoding="utf-8"))
    lexique = lexique_francais(t1913)
    sortie = Path(dossier_resultats)
    sortie.mkdir(parents=True, exist_ok=True)
    resultats = {}
    for fichier in sorted(Path(dossier_sorties).glob("*.txt")):
        hyp = lire_sortie(fichier)
        par_folio = {}
        for folio, texte_ref in zones.items():
            final = mots(etat_final(texte_ref))
            sequences = [final, mots(etat_diplomatique(texte_ref))]
            par_folio[folio] = scorer_folio(final, page, mots(hyp.get(folio, "")),
                                            t1913, lexique, sequences)
        total = {k: sum(f[k] for f in par_folio.values())
                 for k in ("mots_reference", "erreurs_mots", "caracteres_reference",
                           "erreurs_caracteres", "abstentions", "mots_modele",
                           "mots_inventes", "non_mots", "mots_empruntes_1913")}
        total["WER"] = round(total["erreurs_mots"] / total["mots_reference"], 3)
        total["CER"] = round(total["erreurs_caracteres"] / total["caracteres_reference"], 3)
        for f in par_folio.values():
            f["WER"] = round(f["erreurs_mots"] / f["mots_reference"], 3)
            f["CER"] = round(f["erreurs_caracteres"] / f["caracteres_reference"], 3)
        resultats[fichier.stem] = {"total": total, "folios": par_folio}

    (sortie / "scores.json").write_text(json.dumps(resultats, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
    lignes = ["# Scores (référence validée par Stéphane le 25 décembre 2026)", "",
              "| Lecture | CER | WER | Mots écrits | Abstentions [?] | Mots inventés | Bruit | Mots empruntés à 1913 |",
              "|---|---|---|---|---|---|---|---|"]
    for nom, r in resultats.items():
        t = r["total"]
        lignes.append(f"| {nom} | {t['CER']:.0%} | {t['WER']:.0%} | {t['mots_modele']} | "
                      f"{t['abstentions']} | {t['mots_inventes']} | {t['non_mots']} | {t['mots_empruntes_1913']} |")
    lignes += ["", f"Référence, état final de la zone : {t['mots_reference']} mots "
               f"(hors passages illisibles).", ""]
    for nom, r in resultats.items():
        lignes += [f"## {nom}", ""]
        for folio, f in r["folios"].items():
            lignes.append(f"- {folio} : CER {f['CER']:.0%}, WER {f['WER']:.0%}, "
                          f"{f['mots_inventes']} mots inventés, {f['mots_empruntes_1913']} empruntés à 1913")
            if f["liste_inventes"]:
                lignes.append("  - mots inventés : " + ", ".join(f["liste_inventes"]))
            for p in f["passages_empruntes_1913"]:
                lignes.append(f"  - emprunt à 1913 : « {p} »")
        lignes.append("")
    (sortie / "scores.md").write_text("\n".join(lignes), encoding="utf-8")
    print("\n".join(lignes))


if __name__ == "__main__":
    main(*sys.argv[1:5])
