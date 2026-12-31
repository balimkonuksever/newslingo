/*
 * The written articles (milestone W): production content that Claude writes
 * in Claude Code sessions and the user reviews in the admin before
 * publishing. Each article lives in its own file in this folder, named after
 * its slug, and is listed here; a unit test checks that every file is.
 * `pnpm articles:import` checks them all and writes new and changed ones as
 * drafts. The format is `WrittenArticle` in prisma/written-articles.ts.
 */
import type { WrittenArticle } from "../../written-articles";
import { A_FUND_FOR_EMPTY_BUILDINGS } from "./a-fund-for-englands-empty-high-street-buildings";
import { A_NEW_NATIONAL_FOREST } from "./a-new-national-forest-for-north-east-england";
import { ALDI_AND_LIDL_SUPERMARKET_RULES } from "./aldi-and-lidl-must-follow-the-same-rules-as-big-supermarkets";
import { FOUR_NEW_RIVER_WALKS } from "./four-new-river-walks-planned-for-england";
import { HOW_PERFUME_IS_MADE } from "./how-perfume-is-made";
import { HOW_SUBTITLES_WORK } from "./how-subtitles-work";
import { SOLAR_PANELS_FOR_THE_NHS } from "./solar-panels-for-75-more-health-sites-in-england";
import { THE_CHANCELLORS_PLAN_FOR_AI } from "./the-chancellors-plan-for-ai";
import { UK_CALLS_FOR_A_FINANCIAL_RESET } from "./uk-calls-for-a-reset-of-the-global-financial-system";
import { UK_MISSION_TO_CLEAN_UP_SPACE } from "./uk-mission-to-clean-up-rubbish-in-space";

export const WRITTEN_ARTICLES: readonly WrittenArticle[] = [
  ALDI_AND_LIDL_SUPERMARKET_RULES,
  HOW_SUBTITLES_WORK,
  HOW_PERFUME_IS_MADE,
  UK_MISSION_TO_CLEAN_UP_SPACE,
  THE_CHANCELLORS_PLAN_FOR_AI,
  UK_CALLS_FOR_A_FINANCIAL_RESET,
  FOUR_NEW_RIVER_WALKS,
  A_FUND_FOR_EMPTY_BUILDINGS,
  SOLAR_PANELS_FOR_THE_NHS,
  A_NEW_NATIONAL_FOREST,
];
