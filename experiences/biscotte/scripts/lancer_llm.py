"""Fait lire les zones du test à un LLM multimodal, avec la consigne de PROTOCOLE.md.

Fournisseurs : gemini (clé GEMINI_API_KEY), anthropic (clé ANTHROPIC_API_KEY),
openai (clé OPENAI_API_KEY). Sans dépendance : appels HTTP directs.
Température 0 pour que la lecture soit aussi stable que possible.

Usage : python lancer_llm.py <fournisseur> <modele> <sortie.txt> [dossier_zones]
Exemple : python lancer_llm.py gemini gemini-3.8-flash sorties/gemini-3.8-flash.txt
"""
import base64
import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ICI = Path(__file__).resolve().parent
CONSIGNE = re.search(r"## Consigne donnée aux LLM\s+```\n(.*?)```",
                     (ICI.parent / "PROTOCOLE.md").read_text(encoding="utf-8"), re.S).group(1).strip()


def appel(url, entetes, corps, essais=6):
    """POST JSON ; réessaie sur 429/5xx (modèle surchargé), avec attente croissante."""
    for essai in range(essais):
        req = urllib.request.Request(url, data=json.dumps(corps).encode(), method="POST",
                                     headers={"content-type": "application/json", **entetes})
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or essai == essais - 1:
                raise
            print(f"  HTTP {e.code}, nouvel essai dans {15 * 2 ** essai} s", file=sys.stderr)
            time.sleep(15 * 2 ** essai)


def gemini(modele, png):
    cle = os.environ.get("GEMINI_API_KEY", "")
    rep = appel(f"https://generativelanguage.googleapis.com/v1beta/models/{modele}:generateContent",
                {"x-goog-api-key": cle},
                {"contents": [{"parts": [{"text": CONSIGNE},
                                         {"inline_data": {"mime_type": "image/png", "data": png}}]}],
                 "generationConfig": {"temperature": 0}})
    return "".join(p.get("text", "") for p in rep["candidates"][0]["content"]["parts"])


def anthropic(modele, png):
    rep = appel("https://api.anthropic.com/v1/messages",
                {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"},
                {"model": modele, "max_tokens": 4000, "temperature": 0,
                 "messages": [{"role": "user", "content": [
                     {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": png}},
                     {"type": "text", "text": CONSIGNE}]}]})
    return "".join(b.get("text", "") for b in rep["content"])


def openai(modele, png):
    rep = appel("https://api.openai.com/v1/chat/completions",
                {"authorization": "Bearer " + os.environ["OPENAI_API_KEY"]},
                {"model": modele, "messages": [{"role": "user", "content": [
                    {"type": "text", "text": CONSIGNE},
                    {"type": "image_url", "image_url": {"url": "data:image/png;base64," + png}}]}]})
    return rep["choices"][0]["message"]["content"]


def main(fournisseur, modele, sortie, zones=str(ICI.parent / "images" / "zones")):
    lire = {"gemini": gemini, "anthropic": anthropic, "openai": openai}[fournisseur]
    blocs = [f"# Lecture : {fournisseur} {modele}, {datetime.date.today()}",
             "# Entrée : images/zones/*.png ; consigne : PROTOCOLE.md"]
    for img in sorted(Path(zones).glob("f*_zone.png")):
        png = base64.b64encode(img.read_bytes()).decode()
        folio = img.stem.split("_")[0]
        print(f"{folio}…", file=sys.stderr)
        blocs += ["", f"## {folio}", lire(modele, png).strip()]
    Path(sortie).write_text("\n".join(blocs) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:])
