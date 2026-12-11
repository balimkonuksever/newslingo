# Dataset card: whole texts levelled outside Newslingo

Whole English texts whose CEFR levels were set by someone other than this project, used only to measure the classifier's article levels (`IMPLEMENTATION_PLAN.md`, C, fixed on 2026-12-10). Nothing the app uses is trained or fit on them.

## Sources

Both copies come from UniversalCEFR (Imperial et al., 2025), which gathers CEFR-labelled datasets into one JSON format and keeps each one's licence.

| Set       | What it is                                                                                                                                                                                                                                                                                                                             | Copy used                                                                                                       | Licence                                                                                                                                        |
| --------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| Cambridge | The Cambridge English Readability Dataset (Xia, Kochmar and Briscoe, 2016): reading passages taken from past reading papers of five Cambridge English exams. Each passage has its exam's level: KET A2, PET B1, FCE B2, CAE C1, CPE C2. Original: <https://ilexir.co.uk/datasets/index.html>.                                          | `UniversalCEFR/cambridge_exams_en`, revision `27cb64a28f823e56638a5b029f3716e438311168`, `cambridge_exams.json` | CC BY-NC-SA 4.0, as UniversalCEFR states. The original is downloaded from Cambridge after agreeing to its licence.                             |
| ELG       | EDIA's English texts "labelled on CEFR readability level" for the European Language Grid (Breuker, 2023, "CEFR Labelling and Assessment Services"). Neither EDIA's page nor UniversalCEFR's card says who set the levels or how. Many read like excerpts from graded readers. Original: <https://www.edia.nl/resources/elg/downloads>. | `UniversalCEFR/elg_cefr_en`, revision `5bcca039738fa3e611847964741234b73405718d`, `elg-cefr-en.json`            | CC BY-NC 4.0, as UniversalCEFR's card and EDIA's page state ("non-commercial, academic purposes"); the records themselves say CC BY-NC-SA 4.0. |

Download and check: `python -I -m newslingo_ml.outside_texts`. Each file's SHA-256 digest and record count are in `ml/data/outside-texts.json`, and every read checks them. The raw files and everything made from them stay out of git, in `ml/data/raw/outside-texts/`.

## Licence and use

Both sets are licensed for non-commercial use only. They are used for comparison only, as the decision of 2026-09-25 already allowed for the Cambridge set: the texts never enter git, the reports hold text ids, levels and scores but no text, and nothing the app ships is fit to them without the user's decision.

## Contents, as published

- Cambridge: 331 texts. A2 64, B1 60, B2 71, C1 67, C2 69; no A1. A median of 563 words (76–1,322). Most start with a title line.
- ELG: 712 texts. A1 24, A1+ 1, A2 110, A2+ 31, B1 158, B1+ 48, B2 140, B2+ 34, C1 97, C2 69. It holds every Cambridge passage again, at the same level; the other texts run from A1 to C1, with no C2, and are 228–322 words long.

## Preparation

Fixed in the plan before any text was scored, and done by `newslingo_ml.outside_texts` and `scripts/outside-texts.ts`:

- A text found more than once in a set, compared with its spacing and letter case ignored, is kept once, or dropped if its copies' levels differ. Each set holds 6 extra copies; no copies disagree.
- ELG texts that are Cambridge passages (half or more of the shorter text's 8-word runs appear in the other) are left out of the ELG set: 325 of them.
- A first line followed by a blank line is a title and is left out. A line of at most eight words that does not end in `.`, `!`, `?` or `…` is a heading or label (a memo's "To:" line, a section name, an option letter) and is left out: 496 lines in the Cambridge set and 34 in the ELG set. Every other line is a paragraph, split into sentences as the app splits them.
- A "+" level counts as its base level (B1+ as B1): 114 ELG texts.

After preparation: 325 Cambridge texts (A2 64, B1 59, B2 66, C1 67, C2 69) and 379 ELG texts (A1 24, A2 76, B1 146, B2 103, C1 30); two ELG texts had no paragraph left and were dropped.

## Limitations

- Exam passages and graded-reader excerpts, not news. Some exam tasks are notices, emails or several short texts rather than one article.
- A Cambridge passage's level is its exam's, not a rating of the passage itself; passages inside one exam vary in difficulty.
- The ELG levels come from a process nobody has described, so the ELG set is a second check, not the main result.
- The Cambridge set has no A1 text, and the ELG texts left after removing the Cambridge passages have no C2.
