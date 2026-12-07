# CEFR classifier on whole articles, set v2, 2026-12-07

Written by `python -I -m newslingo_ml.article_eval_v2`. Do not edit by hand; rerun it.

## Setup

- Texts: set v2 (`ml/data/article-set/v2.json`), 20 texts written for it, five per level from A2 to C1, on subjects set v1 does not cover. Labels: the user's, under protocol `article-labels-v2` (`ml/data/article-labels/v2.jsonl`), blind to the level each text was written for, with each text read in full; labelled from 2026-11-30T03:59:36.345Z to 2026-12-07T11:55:34.699Z.
- Classifier: the four-run average of 2026-11-19 (`reports/2026-11-19-ensemble-dev-all-four.json`). The plain rule is set v1's: the mean of a text's sentences' expected levels, rounded half up.
- Adjusted rule: the same mean, cut at points fit on the 20 blind texts of set v1 with `newslingo_ml.ordinal.fit_cutpoints`: A1/A2 at 2.46, A2/B1 at 2.67, B1/B2 at 3.50, B2/C1 at 4.50, C1/C2 at 5.50. On set v1, where they were fit, they give the user's level on 75.0% of texts against the plain rule's 55.0%; only set v2 can tell whether that holds.
- Fixed before set v2 was written: the adjusted rule replaces the plain one only if it gives the user's level on more of set v2's texts; on a tie, the lower mean absolute error wins; if that ties too, the plain rule stays.
- Intervals are 95% bootstrap intervals over texts (1,000 resamples).
- This report's code is at `17090fd56ce2013df5c865dd414bc22ef1fcf175`.

## Set v2

| Model | Same level as the user | Within one level | MAE |
|---|---|---|---|
| Classifier, mean of sentence levels | 25.0% (10.0%–45.0%) | 70.0% (50.0%–85.0%) | 1.05 |
| Classifier, adjusted level lines | 30.0% (10.0%–50.0%) | 75.0% (55.0%–90.0%) | 0.95 |
| Readability formula, mean of sentence levels | 15.0% (0.0%–30.0%) | 80.0% (60.0%–95.0%) | 1.05 |
| Level the text was written for | 55.0% (35.0%–75.0%) | 100.0% (100.0%–100.0%) | 0.45 |

- Second reading, not chosen from (75th percentile of sentence levels): 25.0% the same level as the user.
- Plain rule: The user's level differs from the level written for on 9 of 20 texts, and the classifier disagrees with the level written for on 66.7% of those, and on 63.6% of the 11 the user says hit it.
- Adjusted rule: The user's level differs from the level written for on 9 of 20 texts, and the classifier disagrees with the level written for on 55.6% of those, and on 54.5% of the 11 the user says hit it.

## Decision

The adjusted rule gives the user's level on 6 of 20 texts, the plain rule on 5; their mean absolute errors are 0.95 and 1.05. By the rule fixed beforehand, the adjusted level lines replace rounding.

## The plain rule on all 40 blind texts

| Model | Same level as the user | Within one level | MAE |
|---|---|---|---|
| Classifier, mean of sentence levels, sets v1 and v2 | 40.0% (25.0%–55.0%) | 80.0% (67.5%–92.5%) | 0.80 |

## The user

On the 5 texts of set v2 shown twice, the second answer matched the first on 80.0% and was within one level on 100.0%. The median time spent on a text was 22 seconds in set v2, against 18 in set v1.

## Each text

| Text | User | Written for | Plain (mean) | Adjusted | Second reading | Readability |
|---|---|---|---|---|---|---|
| rainbows | A2 | A2 | B1 (2.59) | A2 | B1 | B1 |
| leap-years | A2 | A2 | A2 (2.13) | A1 | A2 | B1 |
| snails | A1 | A2 | B1 (2.73) | B1 | B1 | B1 |
| bread-rising | A2 | A2 | B1 (2.54) | A2 | B1 | B1 |
| lighthouses | A1 | A2 | B1 (2.65) | A2 | B1 | B1 |
| ocean-plastic | B1 | B1 | B1 (3.00) | B1 | B1 | B1 |
| left-handed | B2 | B1 | B1 (2.90) | B1 | B1 | B1 |
| hybrid-cars | B1 | B1 | B1 (3.01) | B1 | B1 | B2 |
| community-gardens | B2 | B1 | B1 (2.75) | B1 | B1 | B1 |
| postcodes | B1 | B1 | B1 (2.96) | B1 | B1 | B2 |
| solar-panels | C1 | B2 | B2 (3.72) | B2 | B2 | B2 |
| museums | B1 | B2 | B1 (3.19) | B1 | B2 | B2 |
| phantom-jams | C1 | B2 | B1 (3.40) | B1 | B2 | B2 |
| tides | B2 | B2 | B1 (3.36) | B1 | B2 | B2 |
| second-hand-clothes | B2 | B2 | B1 (2.99) | B1 | B1 | B2 |
| choice-overload | C2 | C1 | B2 (3.60) | B2 | B2 | B2 |
| housing-costs | C1 | C1 | B1 (3.29) | B1 | B2 | B2 |
| antibiotic-resistance | C1 | C1 | B2 (4.04) | B2 | B2 | B2 |
| deep-sea-mining | C2 | C1 | B2 (3.96) | B2 | B2 | B2 |
| procrastination | C1 | C1 | B2 (3.76) | B2 | B2 | B2 |

## Confusion matrices on set v2

Rows are the user's levels, columns the rule's.

Classifier, mean of sentence levels:

| User | A1 | A2 | B1 | B2 | C1 | C2 |
|---|---|---|---|---|---|---|
| A1 | 0 | 0 | 2 | 0 | 0 | 0 |
| A2 | 0 | 1 | 2 | 0 | 0 | 0 |
| B1 | 0 | 0 | 4 | 0 | 0 | 0 |
| B2 | 0 | 0 | 4 | 0 | 0 | 0 |
| C1 | 0 | 0 | 2 | 3 | 0 | 0 |
| C2 | 0 | 0 | 0 | 2 | 0 | 0 |

Classifier, adjusted level lines:

| User | A1 | A2 | B1 | B2 | C1 | C2 |
|---|---|---|---|---|---|---|
| A1 | 0 | 1 | 1 | 0 | 0 | 0 |
| A2 | 1 | 2 | 0 | 0 | 0 | 0 |
| B1 | 0 | 0 | 4 | 0 | 0 | 0 |
| B2 | 0 | 0 | 4 | 0 | 0 | 0 |
| C1 | 0 | 0 | 2 | 3 | 0 | 0 |
| C2 | 0 | 0 | 0 | 2 | 0 | 0 |
