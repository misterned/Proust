# Scores (référence provisoire)

| Lecture | CER | WER | Mots écrits | Abstentions [?] | Mots inventés | Bruit | Mots empruntés à 1913 |
|---|---|---|---|---|---|---|---|
| claude-opus-5.5 | 32% | 30% | 279 | 18 | 21 | 3 | 18 |
| htr-kraken-lectaurep | 108% | 103% | 343 | 0 | 7 | 282 | 0 |

Référence, état final de la zone : 286 mots (hors passages illisibles).

## claude-opus-5.5

- f05 : CER 44%, WER 36%, 6 mots inventés, 0 empruntés à 1913
  - mots inventés : vieille, cuisinière, aussi, aime, lire, tremper
- f06 : CER 27%, WER 28%, 15 mots inventés, 18 empruntés à 1913
  - mots inventés : portion, tressaillis, demandais, triomphait, triste, grave, incertitude, chercheur, pays, obscur, doit, bagage, servira, face, lui-même
  - emprunt à 1913 : « le pays obscur où il doit chercher et où son bagage ne lui »
  - emprunt à 1913 : « il est en face de »

## htr-kraken-lectaurep

- f05 : CER 101%, WER 97%, 1 mots inventés, 0 empruntés à 1913
  - mots inventés : vente
- f06 : CER 110%, WER 106%, 6 mots inventés, 0 empruntés à 1913
  - mots inventés : gond, rate, case, dots, part, ronce
