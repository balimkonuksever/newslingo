# Separating the article levels: the one test, 2026-12-12

Written by `python -I -m newslingo_ml.article_eval_separation`. Do not edit by hand; rerun it.

## Setup

- The rule fixed in the plan on 2026-12-12 before this test: words, at share 0.88, rounded half up (`newslingo_ml.level_signals`). Its share was set on CEFR-SP's training split and its reading chosen on the OneStopEnglish corpus (`ml/reports/2026-12-12-article-level-separation-dev.md`).
- Beside it: the app's level lines since 2026-12-07 (`reports/2026-12-07-article-level-v2.json`, cuts 2.46, 2.67, 3.50, 4.50, 5.50) and the plain rule, both on the mean of the sentences' expected levels under the four-run average (`reports/2026-11-19-ensemble-dev-all-four.json`).
- Texts as prepared on 2026-12-10 (`ml/datasets/outside-texts.md`), and the user's 40 blind texts of sets v1 and v2 with their first answers.
- Intervals are 95% bootstrap intervals over texts (seed 20261104).
- This report's code is at `1ce756640048b3ec8c604ee3dedebd0fe0d308e9`.

## Decision

On the Cambridge passages the new rule gives the exam's level on 5.2% of them, against 19.4% for the app's lines and 32.0% for the plain rule, and is within one level on 43.1%, against the plain rule's 65.2%. By the rule fixed beforehand it is not adopted: the app's level lines stay.

## Cambridge exam passages, the main set

325 texts.

| Rule | Same level as the exam's level | Within one level | MAE |
|---|---|---|---|
| New rule: words, rounded half up | 5.2% (2.8%–7.7%) | 43.1% (37.5%–48.3%) | 1.80 |
| Classifier, the app's level lines | 19.4% (15.1%–23.7%) | 64.0% (58.5%–69.2%) | 1.27 |
| Classifier, mean rounded half up | 32.0% (26.8%–37.2%) | 65.2% (59.7%–70.5%) | 1.13 |

Other readings developed with the rule, rounded half up, as evidence only:

| Rule | Same level as the exam's level | Within one level | MAE |
|---|---|---|---|
| sentences | 30.5% (25.2%–36.0%) | 87.7% (84.0%–91.1%) | 0.82 |
| mean and words, averaged | 24.9% (20.3%–29.8%) | 56.0% (50.5%–61.2%) | 1.38 |
| sentences and words, averaged | 35.1% (29.8%–40.3%) | 72.0% (67.1%–76.9%) | 0.96 |

Rank correlation between each reading and the exam's level:

| Reading | Rank correlation (95% interval) |
|---|---|
| mean | 0.82 (0.76–0.86) |
| words | 0.84 (0.80–0.87) |
| sentences | 0.86 (0.82–0.89) |
| mean and words, averaged | 0.85 (0.81–0.88) |
| sentences and words, averaged | 0.86 (0.83–0.89) |

Rows are the exam's level, columns the new rule.

| Level | A1 | A2 | B1 | B2 | C1 | C2 |
|---|---|---|---|---|---|---|
| A2 | 51 | 13 | 0 | 0 | 0 | 0 |
| B1 | 5 | 52 | 2 | 0 | 0 | 0 |
| B2 | 4 | 47 | 15 | 0 | 0 | 0 |
| C1 | 0 | 15 | 45 | 5 | 2 | 0 |
| C2 | 0 | 6 | 61 | 2 | 0 | 0 |

## EDIA's other texts

379 texts.

| Rule | Same level as the set's level | Within one level | MAE |
|---|---|---|---|
| New rule: words, rounded half up | 17.7% (14.0%–21.6%) | 69.4% (64.9%–74.1%) | 1.18 |
| Classifier, the app's level lines | 29.6% (25.3%–34.6%) | 72.0% (67.5%–76.3%) | 1.03 |
| Classifier, mean rounded half up | 43.3% (38.8%–48.3%) | 92.9% (90.2%–95.3%) | 0.65 |

Other readings developed with the rule, rounded half up, as evidence only:

| Rule | Same level as the set's level | Within one level | MAE |
|---|---|---|---|
| sentences | 45.9% (40.9%–50.7%) | 89.4% (86.0%–92.6%) | 0.65 |
| mean and words, averaged | 31.4% (26.9%–36.2%) | 89.2% (86.3%–92.1%) | 0.82 |
| sentences and words, averaged | 49.6% (44.9%–54.6%) | 95.5% (93.4%–97.4%) | 0.56 |

Rank correlation between each reading and the set's level:

| Reading | Rank correlation (95% interval) |
|---|---|
| mean | 0.73 (0.68–0.77) |
| words | 0.70 (0.63–0.75) |
| sentences | 0.73 (0.68–0.77) |
| mean and words, averaged | 0.72 (0.67–0.77) |
| sentences and words, averaged | 0.72 (0.67–0.77) |

Rows are the set's level, columns the new rule.

| Level | A1 | A2 | B1 | B2 | C1 | C2 |
|---|---|---|---|---|---|---|
| A1 | 24 | 0 | 0 | 0 | 0 | 0 |
| A2 | 50 | 21 | 5 | 0 | 0 | 0 |
| B1 | 62 | 71 | 13 | 0 | 0 | 0 |
| B2 | 5 | 29 | 61 | 8 | 0 | 0 |
| C1 | 2 | 9 | 9 | 9 | 1 | 0 |

## The user's 40 blind texts

40 texts.

| Rule | Same level as the user's level | Within one level | MAE |
|---|---|---|---|
| New rule: words, rounded half up | 30.0% (17.5%–45.0%) | 65.0% (50.0%–80.0%) | 1.15 |
| Classifier, the app's level lines | 52.5% (37.5%–67.5%) | 82.5% (70.0%–92.5%) | 0.65 |
| Classifier, mean rounded half up | 40.0% (25.0%–55.0%) | 80.0% (67.5%–92.5%) | 0.80 |

Other readings developed with the rule, rounded half up, as evidence only:

| Rule | Same level as the user's level | Within one level | MAE |
|---|---|---|---|
| sentences | 20.0% (7.5%–32.5%) | 80.0% (67.5%–92.5%) | 1.02 |
| mean and words, averaged | 47.5% (32.5%–62.5%) | 72.5% (57.5%–85.1%) | 0.85 |
| sentences and words, averaged | 30.0% (15.0%–45.0%) | 82.5% (70.0%–92.5%) | 0.88 |

Rank correlation between each reading and the user's level:

| Reading | Rank correlation (95% interval) |
|---|---|
| mean | 0.80 (0.65–0.89) |
| words | 0.59 (0.36–0.77) |
| sentences | 0.78 (0.63–0.87) |
| mean and words, averaged | 0.70 (0.51–0.83) |
| sentences and words, averaged | 0.68 (0.49–0.81) |

Rows are the user's level, columns the new rule.

| Level | A1 | A2 | B1 | B2 | C1 | C2 |
|---|---|---|---|---|---|---|
| A1 | 2 | 2 | 1 | 0 | 0 | 0 |
| A2 | 3 | 3 | 1 | 0 | 0 | 0 |
| B1 | 0 | 6 | 7 | 0 | 0 | 0 |
| B2 | 0 | 3 | 2 | 0 | 0 | 0 |
| C1 | 0 | 2 | 6 | 0 | 0 | 0 |
| C2 | 0 | 0 | 2 | 0 | 0 | 0 |

