# Separating the article levels: development on licence-clean data, 2026-12-12

Written by `python -I -m newslingo_ml.level_separation --dev`. Do not edit by hand; rerun it.

No exam text and none of the user's labels was read. The sources are pinned in `ml/data/level-sources.json` (card: `ml/datasets/level-sources.md`).

## The share, from CEFR-SP's training split

A reader at a level knows the words at or below it. For each share, the words level of the training sentences an annotator put at each level, pooled, each sentence once under each annotator's level (6,820 single-word CEFR-J headwords). The share chosen is the one at which A2 to C1 land closest to their own level.

| Share | A2 | B1 | B2 | C1 | Mean distance |
|---|---|---|---|---|---|
| 0.80 | 1.77 | 2.29 | 2.92 | 3.48 | 0.884 |
| 0.81 | 1.85 | 2.36 | 3.01 | 3.66 | 0.779 |
| 0.82 | 1.92 | 2.44 | 3.10 | 3.87 | 0.667 |
| 0.83 | 2.00 | 2.51 | 3.19 | 4.08 | 0.553 |
| 0.84 | 2.07 | 2.62 | 3.28 | 4.29 | 0.470 |
| 0.85 | 2.15 | 2.72 | 3.37 | 4.50 | 0.389 |
| 0.86 | 2.22 | 2.82 | 3.46 | 4.57 | 0.343 |
| 0.87 | 2.30 | 2.92 | 3.63 | 4.63 | 0.278 |
| 0.88 (chosen) | 2.37 | 3.02 | 3.85 | 4.70 | 0.211 |
| 0.89 | 2.45 | 3.13 | 4.07 | 4.77 | 0.220 |
| 0.90 | 2.55 | 3.23 | 4.29 | 4.83 | 0.308 |
| 0.91 | 2.70 | 3.33 | 4.50 | 4.90 | 0.409 |
| 0.92 | 2.85 | 3.43 | 4.61 | 4.97 | 0.483 |
| 0.93 | 3.00 | 3.60 | 4.73 | 5.03 | 0.591 |
| 0.94 | 3.16 | 3.91 | 4.84 | 5.10 | 0.750 |
| 0.95 | 3.31 | 4.22 | 4.95 | 5.17 | 0.909 |
| 0.96 | 3.46 | 4.52 | 5.06 | 5.23 | 1.067 |
| 0.97 | 3.86 | 4.77 | 5.17 | 5.30 | 1.274 |
| 0.98 | 4.36 | 5.01 | 5.28 | 5.37 | 1.505 |
| 0.99 | 4.92 | 5.26 | 5.39 | 5.43 | 1.750 |

## OneStopEnglish

567 texts, 189 stories at three levels, 19,892 sentences and 359,015 running words (20,028 names left out). Each reading at share 0.88. Separation is the mean of the chance that an intermediate text reads higher than an elementary one and that an advanced text reads higher than an intermediate one, across all texts; 0.5 is no separation.

| Reading | Separation | Elem. < int. | Int. < adv. | Stories in order | Mean: elem. / int. / adv. | Spread | Rounded levels rising |
|---|---|---|---|---|---|---|---|
| mean | 0.702 | 0.748 | 0.655 | 94% | 3.05 / 3.30 / 3.46 | 0.41 | 40% |
| words | 0.710 | 0.780 | 0.640 | 86% | 2.38 / 2.81 / 3.00 | 0.62 | 65% |
| sentences | 0.705 | 0.757 | 0.653 | 93% | 4.10 / 4.36 / 4.51 | 0.40 | 35% |
| mean and words, averaged | 0.719 | 0.782 | 0.655 | 90% | 2.72 / 3.05 / 3.23 | 0.51 | 41% |
| sentences and words, averaged | 0.719 | 0.785 | 0.653 | 90% | 3.24 / 3.58 / 3.75 | 0.51 | 64% |

Spread is how far the advanced versions sit above the elementary ones on average, in levels. Rounded levels rising is the share of stories whose levels, rounded half up, never fall from elementary to advanced and end higher than they start.

Difference from the mean, with 95% paired bootstrap intervals over stories (1,000 resamples, seed 20261104):

| Reading | Separation | Rounded levels rising | Spread |
|---|---|---|---|
| words | +0.008 (-0.015 to +0.031) | +25 points (+15 to +34) | +0.21 (+0.18 to +0.25) |
| sentences | +0.003 (-0.007 to +0.015) | -5 points (-12 to +1) | -0.00 (-0.02 to +0.01) |
| mean and words, averaged | +0.017 (+0.001 to +0.033) | +1 point (-9 to +11) | +0.11 (+0.09 to +0.12) |
| sentences and words, averaged | +0.017 (+0.000 to +0.035) | +24 points (+15 to +32) | +0.10 (+0.08 to +0.13) |

Chosen by the rule fixed in the plan: **words**, at share 0.88. Only "words" and "mean and words, averaged" have a share the training split sets; the sentences readings borrow it and are evidence only.

Levels after rounding half up, by OneStopEnglish level:

- mean: elementary: B1 178, B2 11; intermediate: B1 149, B2 40; advanced: B1 103, B2 86
- words: elementary: A1 5, A2 124, B1 56, B2 4; intermediate: A1 1, A2 47, B1 131, B2 10; advanced: A1 1, A2 24, B1 146, B2 18
- sentences: elementary: B1 9, B2 169, C1 11; intermediate: B2 159, C1 30; advanced: B2 121, C1 68
- mean and words, averaged: elementary: A2 46, B1 140, B2 3; intermediate: A2 7, B1 165, B2 17; advanced: A2 2, B1 151, B2 36
- sentences and words, averaged: elementary: A2 3, B1 147, B2 39; intermediate: B1 79, B2 109, C1 1; advanced: B1 38, B2 146, C1 5

Separation at other shares:

| Reading | 0.80 | 0.85 | 0.90 | 0.95 | 0.88 |
|---|---|---|---|---|---|
| words | 0.692 | 0.704 | 0.715 | 0.707 | 0.710 |
| sentences | 0.709 | 0.707 | 0.704 | 0.702 | 0.705 |
| mean and words, averaged | 0.708 | 0.715 | 0.719 | 0.725 | 0.719 |
| sentences and words, averaged | 0.711 | 0.717 | 0.719 | 0.722 | 0.719 |

This report's code is at `02688588e82ad94973e4bf1a522e71f07d26b39b`.
