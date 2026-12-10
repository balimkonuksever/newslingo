# CEFR classifier on whole texts levelled outside the project, 2026-12-10

Written by `python -I -m newslingo_ml.article_eval_outside`. Do not edit by hand; rerun it.

## Setup

- Main set: the Cambridge English Readability Dataset (Xia, Kochmar and Briscoe, 2016), reading passages from past papers of five Cambridge English exams, each at its exam's level (KET A2, PET B1, FCE B2, CAE C1, CPE C2), from `UniversalCEFR/cambridge_exams_en` at revision `27cb64a28f823e56638a5b029f3716e438311168` (CC BY-NC-SA 4.0). 325 texts after 6 repeated copies were dropped.
- Second set: the texts of EDIA's English CEFR set for the European Language Grid that are not Cambridge passages, from `UniversalCEFR/elg_cefr_en` at revision `5bcca039738fa3e611847964741234b73405718d` (CC BY-NC 4.0). 325 of its texts are Cambridge passages and were left out; 379 remain, 114 of them at a "+" level counted as its base level. EDIA does not say who levelled them, so this set is a second check, not the main result.
- Both sets are licensed for non-commercial use: they are used for comparison only, the texts stay out of git, and nothing the app uses is fit to them (`ml/datasets/outside-texts.md`).
- Preparation, fixed in the plan beforehand: titles left out (279 and 11), headings and labels of at most eight words without closing punctuation left out (496 and 34 lines), sentences split as the app splits them: 9,439 and 9,606 sentences.
- Classifier: the four-run average of 2026-11-19 (`reports/2026-11-19-ensemble-dev-all-four.json`). The app's rule since 2026-12-07 cuts the mean of a text's sentences' expected levels at 2.46, 2.67, 3.50, 4.50, 5.50 (`reports/2026-12-07-article-level-v2.json`); the plain rule rounds the same mean half up.
- Baselines: the readability formula's sentence levels by the plain rule, and the most common level of the set.
- Intervals are 95% bootstrap intervals over texts (1,000 resamples, seed 20261104).
- This report's code is at `fc02b4ab1dabddf46c94098c23e17f16ee018055`.

## Cambridge exam passages, the main set

| Rule | Same level as the exam's level | Within one level | MAE |
|---|---|---|---|
| Classifier, the app's level lines | 19.4% (15.1%–23.7%) | 64.0% (58.5%–69.2%) | 1.27 |
| Classifier, mean rounded half up | 32.0% (26.8%–37.2%) | 65.2% (59.7%–70.5%) | 1.13 |
| Readability formula, mean rounded half up | 20.6% (16.0%–25.2%) | 75.7% (71.4%–80.3%) | 1.07 |
| Most common level (C2) | 21.2% (16.9%–25.5%) | 41.8% (36.6%–47.4%) | 1.94 |

- Rank correlation between a text's mean sentence level and the exam's level: 0.82 for the classifier (95% interval 0.76–0.86), 0.65 for the readability formula (0.57–0.72).

Each level's texts by the classifier's mean sentence level (A1 = 1 … C2 = 6):

| Level | Texts | Mean | 10th–90th percentile |
|---|---|---|---|
| A2 | 64 | 2.35 | 1.98–2.65 |
| B1 | 59 | 2.82 | 2.56–3.09 |
| B2 | 66 | 3.02 | 2.71–3.30 |
| C1 | 67 | 3.39 | 2.98–3.76 |
| C2 | 69 | 3.48 | 3.00–3.96 |

Rows are the exam's level, columns the app's level lines.

| Level | A1 | A2 | B1 | B2 | C1 | C2 |
|---|---|---|---|---|---|---|
| A2 | 41 | 17 | 6 | 0 | 0 | 0 |
| B1 | 2 | 12 | 45 | 0 | 0 | 0 |
| B2 | 0 | 3 | 62 | 1 | 0 | 0 |
| C1 | 0 | 0 | 43 | 24 | 0 | 0 |
| C2 | 0 | 0 | 33 | 36 | 0 | 0 |

## Level lines fit on half of the Cambridge passages, as evidence only

Lines fit with `newslingo_ml.ordinal.fit_cutpoints` on 161 passages, half of each level drawn with seed 20261104: 1.50, 2.51, 2.92, 3.16, 3.46. Putting them in the app would fit something it ships to non-commercial data, which the decision of 2026-09-25 rules out, so that needs the user's decision.

On the other 164 passages:

| Rule | Same level as the exam's level | Within one level | MAE |
|---|---|---|---|
| Classifier, the app's level lines | 18.3% (12.8%–23.8%) | 61.6% (54.3%–68.3%) | 1.30 |
| Classifier, lines fit on the other half | 53.0% (46.3%–61.0%) | 93.9% (90.2%–97.6%) | 0.55 |

- Gain in exact agreement from the fitted lines: +34.8 points (95% paired interval +26.2 to +44.5).

Rows are the exam's level, columns the fitted lines.

| Level | A1 | A2 | B1 | B2 | C1 | C2 |
|---|---|---|---|---|---|---|
| A2 | 0 | 21 | 9 | 1 | 1 | 0 |
| B1 | 0 | 2 | 20 | 7 | 1 | 0 |
| B2 | 0 | 1 | 9 | 13 | 10 | 0 |
| C1 | 0 | 0 | 2 | 6 | 14 | 12 |
| C2 | 0 | 0 | 3 | 1 | 12 | 19 |

On the user's 20 blind texts of set v2, which neither set of lines was fit on:

| Rule | Same level as the user | Within one level | MAE |
|---|---|---|---|
| Classifier, the app's level lines | 30.0% (10.0%–50.0%) | 75.0% (55.0%–90.0%) | 0.95 |
| Classifier, lines fit on the Cambridge half | 30.0% (15.0%–50.0%) | 85.0% (70.0%–100.0%) | 0.85 |

| Text | User | Mean | App's lines | Fitted lines |
|---|---|---|---|---|
| rainbows | A2 | 2.59 | A2 | B1 |
| leap-years | A2 | 2.13 | A1 | A2 |
| snails | A1 | 2.73 | B1 | B1 |
| bread-rising | A2 | 2.54 | A2 | B1 |
| lighthouses | A1 | 2.65 | A2 | B1 |
| ocean-plastic | B1 | 3.00 | B1 | B2 |
| left-handed | B2 | 2.90 | B1 | B1 |
| hybrid-cars | B1 | 3.01 | B1 | B2 |
| community-gardens | B2 | 2.75 | B1 | B1 |
| postcodes | B1 | 2.96 | B1 | B2 |
| solar-panels | C1 | 3.72 | B2 | C2 |
| museums | B1 | 3.19 | B1 | C1 |
| phantom-jams | C1 | 3.40 | B1 | C1 |
| tides | B2 | 3.36 | B1 | C1 |
| second-hand-clothes | B2 | 2.99 | B1 | B2 |
| choice-overload | C2 | 3.60 | B2 | C2 |
| housing-costs | C1 | 3.29 | B1 | C1 |
| antibiotic-resistance | C1 | 4.04 | B2 | C2 |
| deep-sea-mining | C2 | 3.96 | B2 | C2 |
| procrastination | C1 | 3.76 | B2 | C2 |

## EDIA's other texts, the second set

| Rule | Same level as the set's level | Within one level | MAE |
|---|---|---|---|
| Classifier, the app's level lines | 29.6% (25.3%–34.6%) | 72.0% (67.5%–76.3%) | 1.03 |
| Classifier, mean rounded half up | 43.3% (38.8%–48.3%) | 92.9% (90.2%–95.3%) | 0.65 |
| Readability formula, mean rounded half up | 50.9% (45.9%–55.7%) | 89.4% (86.5%–92.6%) | 0.60 |
| Most common level (B1) | 38.5% (34.3%–43.5%) | 85.8% (82.3%–89.4%) | 0.76 |

- Rank correlation between a text's mean sentence level and the set's level: 0.73 for the classifier (95% interval 0.68–0.77), 0.65 for the readability formula (0.58–0.70).

Each level's texts by the classifier's mean sentence level (A1 = 1 … C2 = 6):

| Level | Texts | Mean | 10th–90th percentile |
|---|---|---|---|
| A1 | 24 | 2.05 | 1.88–2.22 |
| A2 | 76 | 2.23 | 1.95–2.65 |
| B1 | 146 | 2.54 | 2.10–3.13 |
| B2 | 103 | 3.26 | 2.67–3.70 |
| C1 | 30 | 3.26 | 2.44–3.85 |

Rows are the set's level, columns the app's level lines.

| Level | A1 | A2 | B1 | B2 | C1 | C2 |
|---|---|---|---|---|---|---|
| A1 | 24 | 0 | 0 | 0 | 0 | 0 |
| A2 | 64 | 6 | 6 | 0 | 0 | 0 |
| B1 | 76 | 20 | 47 | 3 | 0 | 0 |
| B2 | 5 | 6 | 57 | 35 | 0 | 0 |
| C1 | 4 | 3 | 12 | 11 | 0 | 0 |

