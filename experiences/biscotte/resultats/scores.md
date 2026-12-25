# Scores (référence validée par Stéphane le 25 décembre 2026)

| Lecture | CER | WER | Mots écrits | Abstentions [?] | Mots inventés | Bruit | Mots empruntés à 1913 |
|---|---|---|---|---|---|---|---|
| claude-opus-5.5 | 40% | 38% | 279 | 18 | 14 | 3 | 25 |
| gemini-3.8-flash | 46% | 47% | 305 | 5 | 22 | 6 | 12 |
| htr-kraken-lectaurep | 100% | 98% | 343 | 0 | 7 | 283 | 0 |

Référence, état final de la zone : 326 mots (hors passages illisibles).

## claude-opus-5.5

- f05 : CER 47%, WER 42%, 4 mots inventés, 0 empruntés à 1913
  - mots inventés : vieille, cuisinière, aime, tremper
- f06 : CER 36%, WER 36%, 10 mots inventés, 25 empruntés à 1913
  - mots inventés : portion, vicissitudes, remplissant, demandais, triomphait, incertitude, seul, doit, servira, face
  - emprunt à 1913 : « les vicissitudes de la »
  - emprunt à 1913 : « l' amour en me remplissant d' une »
  - emprunt à 1913 : « était liée au goût »
  - emprunt à 1913 : « où il doit chercher et »
  - emprunt à 1913 : « il est en face de »

## gemini-3.8-flash

- f05 : CER 35%, WER 32%, 4 mots inventés, 0 empruntés à 1913
  - mots inventés : voulant, diète, trouvant, bête
- f06 : CER 51%, WER 54%, 18 mots inventés, 12 empruntés à 1913
  - mots inventés : envahit, accompagnée, rendu, vicissitudes, indifférents, remplit, fort, éternité, parut, venait-elle, obscurité, parmi, ténèbres, obscures, hésite, bagages, servent, peut
  - emprunt à 1913 : « rendu les vicissitudes de la »
  - emprunt à 1913 : « était liée au goût »
  - emprunt à 1913 : « d' où venait-elle »

## htr-kraken-lectaurep

- f05 : CER 99%, WER 97%, 1 mots inventés, 0 empruntés à 1913
  - mots inventés : vente
- f06 : CER 100%, WER 98%, 6 mots inventés, 0 empruntés à 1913
  - mots inventés : gond, rate, case, dots, part, ronce
