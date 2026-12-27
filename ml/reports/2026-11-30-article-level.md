# CEFR classifier on whole articles, 2026-11-30

Written by `python -I -m newslingo_ml.article_eval`. Do not edit by hand; rerun it.

## Setup

- Texts: set v1 (`ml/data/article-set/v1.json`): 20 texts written for the set in a Claude Code session, five per level from A2 to C1, and 6 published written articles.
- Labels: the user's, under protocol `article-labels-v1` (`ml/data/article-labels/v1.jsonl`), one level per text from A1 to C2, given blind to the level each text was written for, one text at a time in a seeded order. A text's label is the first answer; six texts were shown again at the end to measure the user's agreement with themself. Labelled from 2026-11-29T03:21:51.700Z to 2026-11-29T11:20:58.700Z.
- Classifier: the four-run average of 2026-11-19 (`reports/2026-11-19-ensemble-dev-all-four.json`). A text's level is the mean of its sentences' expected levels, rounded half up: the only rule scored, fixed before any text was written. Sentences are split as the app splits them.
- Baselines: the readability formula's sentence levels combined by the same rule, and the level each text was written for.
- The published articles are reported apart: the user reviewed them with their levels showing, so their labels are not blind.
- Intervals are 95% bootstrap intervals over texts (1,000 resamples). With so few texts they are wide.
- This report's code is at `047c500d934a935290854f5e274fa85ee371149a`.

## The 20 texts written for the set

| Model | Same level as the user | Within one level | MAE |
|---|---|---|---|
| Classifier, mean of sentence levels | 55.0% (35.0%–80.0%) | 90.0% (75.0%–100.0%) | 0.55 |
| Readability formula, mean of sentence levels | 5.0% (0.0%–15.0%) | 85.0% (70.0%–100.0%) | 1.10 |
| Level the text was written for | 30.0% (10.0%–50.0%) | 85.0% (70.0%–100.0%) | 0.85 |

- Second reading, not chosen from (75th percentile of sentence levels): 25.0% the same level as the user, 90.0% within one.
- The user's level differs from the level written for on 14 of 20 texts, and the classifier disagrees with the level written for on 64.3% of those, and on 33.3% of the 6 the user says hit it.

| Text | User | Written for | Classifier (mean) | Second reading | Readability |
|---|---|---|---|---|---|
| autumn-leaves | A1 | A2 | A2 (2.38) | A2 | B1 |
| honey | A1 | A2 | A2 (2.42) | B1 | B1 |
| purring | A2 | A2 | B1 (2.65) | B1 | B1 |
| first-bicycles | A2 | A2 | A2 (2.48) | B1 | B1 |
| ice-houses | A1 | A2 | A2 (2.45) | B1 | B1 |
| recycling | B1 | B1 | B1 (2.88) | B1 | B2 |
| weather-forecast | B1 | B1 | B1 (2.97) | B1 | B2 |
| city-trees | A2 | B1 | B1 (2.79) | B1 | B1 |
| libraries | B1 | B1 | B1 (2.70) | B1 | B2 |
| yawning | A2 | B1 | B1 (3.17) | B1 | B1 |
| noise-cancelling | B1 | B2 | B1 (3.44) | B2 | B2 |
| swaying-bridges | B1 | B2 | B1 (3.21) | B2 | B2 |
| coffee | C1 | B2 | B1 (3.21) | B2 | B2 |
| bird-migration | C1 | B2 | B1 (3.40) | B2 | B2 |
| city-centres | B1 | B2 | B1 (3.20) | B1 | B2 |
| earthquakes | B2 | C1 | B2 (3.92) | B2 | B2 |
| free-apps | B1 | C1 | B1 (3.47) | B2 | B2 |
| borrowed-words | B1 | C1 | B1 (3.43) | B2 | B2 |
| sleep-memory | C1 | C1 | B2 (3.75) | B2 | B2 |
| fast-delivery | B1 | C1 | B1 (3.44) | B2 | B2 |

## The published articles, not blind

| Model | Same level as the user | Within one level | MAE |
|---|---|---|---|
| Classifier, mean of sentence levels | 66.7% (33.3%–100.0%) | 100.0% (100.0%–100.0%) | 0.33 |
| Readability formula, mean of sentence levels | 16.7% (0.0%–50.0%) | 100.0% (100.0%–100.0%) | 0.83 |
| Level the text was written for | 66.7% (33.3%–100.0%) | 100.0% (100.0%–100.0%) | 0.33 |

- Second reading, not chosen from (75th percentile of sentence levels): 66.7% the same level as the user, 100.0% within one.
- The user's level differs from the level written for on 2 of 6 texts, and the classifier disagrees with the level written for on 100.0% of those, and on 50.0% of the 4 the user says hit it.

| Text | User | Written for | Classifier (mean) | Second reading | Readability |
|---|---|---|---|---|---|
| published-aldi-and-lidl-must-follow-the-same-rules-as-big-supermarkets | B1 | B1 | B1 (2.88) | B1 | B2 |
| published-how-subtitles-work | A2 | A2 | B1 (2.78) | B1 | B1 |
| published-how-perfume-is-made | A2 | A2 | B1 (2.70) | B1 | B1 |
| published-uk-mission-to-clean-up-rubbish-in-space | B1 | B1 | B1 (3.09) | B1 | B2 |
| published-the-chancellors-plan-for-ai | B1 | B2 | B1 (3.22) | B1 | B2 |
| published-uk-calls-for-a-reset-of-the-global-financial-system | B2 | C1 | B2 (3.54) | B2 | B2 |

## The user's agreement with themself

On the 6 texts shown twice, the second answer matched the first on 83.3% and was within one level on 100.0%.

## Confusion matrix of the classifier on the 20 texts written for the set

Rows are the user's levels, columns the classifier's.

| User | A1 | A2 | B1 | B2 | C1 | C2 |
|---|---|---|---|---|---|---|
| A1 | 0 | 3 | 0 | 0 | 0 | 0 |
| A2 | 0 | 1 | 3 | 0 | 0 | 0 |
| B1 | 0 | 0 | 9 | 0 | 0 | 0 |
| B2 | 0 | 0 | 0 | 1 | 0 | 0 |
| C1 | 0 | 0 | 2 | 1 | 0 | 0 |
| C2 | 0 | 0 | 0 | 0 | 0 | 0 |
