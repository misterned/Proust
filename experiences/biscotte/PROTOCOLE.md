# Test « biscotte » : une IA peut-elle lire Proust ?

Cahier 25 (BnF, NAF 16665), folios 5 et 6 : le passage où la madeleine est encore une biscotte.
Source des images : BnF / Gallica, https://gallica.bnf.fr/ark:/12148/btv1b6000491w (réutilisation non commerciale, source citée).

## Ce qui est mesuré

Chaque modèle lit les mêmes images : la colonne principale du f. 5 à partir de « Il y avait bien des années », puis celle du f. 6 en entier (`images/zones/`). Les marges ne sont pas soumises aux modèles ni comptées dans les scores.

| Mesure | Définition |
|---|---|
| CER, WER | Taux d'erreur sur les caractères et sur les mots, contre l'état final de la référence (ratures retirées, ajouts interlinéaires insérés), en minuscules et sans ponctuation. |
| Abstentions | Mots que le modèle marque `[?]` au lieu de les deviner. Comptés comme erreurs dans le WER, mais pas comme inventions. |
| Mots inventés | Mots français (4 lettres ou plus) écrits par le modèle et absents de toute la page selon la référence : texte, ratures et marges compris. |
| Bruit | Fragments et suites de lettres qui ne sont pas des mots. C'est l'erreur typique d'un HTR. |
| Emprunts à 1913 | Suites de 3 mots du modèle présentes dans le texte publié en 1913 (*Du côté de chez Swann*) mais pas sur le brouillon selon la référence. C'est la mesure de l'« IA qui récite au lieu de lire ». |

Un passage `[illisible]` de la référence peut absorber jusqu'à 3 mots du modèle sans pénalité de CER/WER, puisqu'on ne sait pas ce qu'il faut y lire. Ces mots restent soumis au test d'invention et d'emprunt.

## Consigne donnée aux LLM

```
Voici un feuillet de brouillon manuscrit de Marcel Proust (1909).
Transcris uniquement le texte de la colonne principale, dans l'ordre de lecture,
dans son dernier état : omets les mots barrés et insère les ajouts interlinéaires
à leur place. Ne corrige pas, ne complète pas et ne modernise pas.
Si tu ne peux pas lire un mot, écris [?] à sa place. Ne devine pas.
Réponds seulement par la transcription, sans commentaire.
```

## Reproduire

```bash
pip install opencv-python-headless pillow kraken pyspellchecker
python scripts/assembler_folios.py images/captures images/folios   # captures -> un folio
python scripts/decouper_zones.py images/folios images/zones         # zone soumise aux modèles
python scripts/lancer_htr_kraken.py images/folios lectaurep_base.mlmodel sorties/htr-kraken-lectaurep.txt
python scripts/lancer_llm.py gemini gemini-3.8-flash sorties/gemini-3.8-flash.txt  # clé : GEMINI_API_KEY
python scripts/scorer.py reference/reference.md reference/texte-1913.txt sorties resultats
python scripts/generer_site.py . ../../site                         # page publiée (site/index.html et images)
```

Quand la référence est corrigée, il suffit de remplacer `reference/reference.md` (mêmes conventions : `~~barré~~`, `{ajout}`, `[marge : …]`, `[?]`, `[illisible]`) et de relancer les deux dernières commandes.

## Limites à garder en tête

- **La référence a été validée, pas transcrite à l'aveugle.** Stéphane a validé les 41 lignes évaluées le 25 décembre 2026 en comparant l'image à deux lectures de Claude ; 37 lignes reprennent la seconde lecture telle quelle. Une erreur commune à Claude et à la référence peut donc subsister, ce qui avantage Claude. Le haut du f. 5 et les marges n'ont pas été validés : ils n'entrent pas dans le CER et le WER, mais servent au test d'invention.
- La lecture « claude-opus-5.5 » a été faite dans la session de travail, à partir des mêmes images et de la même consigne, avant d'ouvrir la référence. Pour une comparaison stricte, il faudra la refaire par l'API avec `lancer_llm.py`.
- Le modèle HTR (LECTAUREP, actes notariés parisiens) n'a jamais vu l'écriture de Proust. Kraken lit aussi les mots barrés, ce qui gonfle son WER contre l'état final.
- Gemini : seul `gemini-3.8-flash` a pu être testé. Les modèles Pro ne sont pas ouverts à l'offre gratuite de l'API (quota nul), et la lecture par l'API est faite à température 0, en un seul essai.
- Les images sont des captures d'écran zoomées de Gallica, pas les fichiers haute définition.
