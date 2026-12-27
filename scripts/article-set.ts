// Builds the article-level evaluation sets of milestone C from the texts
// written for them in ml/data/article-set/<version>-texts.json, set v1 with
// the six written articles of October 2026 too. Each paragraph is split into
// sentences exactly as the app splits them (sentenceSpanAt in
// src/lib/text/segment.ts), and each new text's English length is checked
// against TARGET_WORDS for its intended level.
//
// Writes ml/data/article-set/<version>.json, which the evaluation reads, and
// <version>-labelling.json, which the labelling page shows: every text once in
// an order fixed by the set's seed, then a few of them again, without their
// intended levels.
//
//   tsx scripts/article-set.ts [--check]
//
// --check writes nothing and fails if either file differs from what it would
// write.
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

import { WRITTEN_ARTICLES } from "../prisma/editorial/articles";
import { TARGET_WORDS } from "../prisma/written-articles";
import type { Difficulty } from "../src/generated/prisma/enums";
import { countWords } from "../src/lib/reading-time";
import { sentenceSpanAt } from "../src/lib/text/segment";

/**
 * Each set's labelling protocol, fixed in IMPLEMENTATION_PLAN.md (C) before its
 * texts were written. `published` names the written articles a set holds, in
 * the order it was built with: the set is labelled, so articles published
 * later never join it.
 */
export const SETS = {
  v1: {
    seed: 20261129,
    repeats: 6,
    published: [
      "aldi-and-lidl-must-follow-the-same-rules-as-big-supermarkets",
      "how-subtitles-work",
      "how-perfume-is-made",
      "uk-mission-to-clean-up-rubbish-in-space",
      "the-chancellors-plan-for-ai",
      "uk-calls-for-a-reset-of-the-global-financial-system",
    ],
    protocol: "article-labels-v1",
    note: "Every text once in a seeded order, then six again. Intended levels are left out on purpose.",
  },
  v2: {
    seed: 20261130,
    repeats: 5,
    published: [],
    protocol: "article-labels-v2",
    note: "Every text once in a seeded order, then five again. Intended levels are left out on purpose.",
    instruction:
      "Read each text all the way through before you choose its level.",
  },
} as const;

export type SetVersion = keyof typeof SETS;
const DIRECTORY = new URL("../ml/data/article-set/", import.meta.url);
const LEVELS: readonly Difficulty[] = ["A2", "B1", "B2", "C1"];

type NewText = {
  id: string;
  intended_level: Difficulty;
  title: string;
  paragraphs: string[];
};

type SetText = {
  id: string;
  source: "written for the set" | "published article";
  intended_level: Difficulty;
  title: string;
  words: number;
  paragraphs: { text: string; sentences: string[] }[];
};

/** A paragraph's sentences as the app finds them, trimmed, in order. */
export function splitSentences(text: string): string[] {
  const sentences: string[] = [];
  let index = 0;

  while (index < text.length) {
    const span = sentenceSpanAt(text, index);

    if (!span) {
      break;
    }

    if (span.end > span.start) {
      sentences.push(text.slice(span.start, span.end));
    }

    index = Math.max(span.end, index + 1);
    while (index < text.length && /\s/u.test(text.charAt(index))) {
      index++;
    }
  }

  if (sentences.join("").replace(/\s/gu, "") !== text.replace(/\s/gu, "")) {
    throw new Error(
      `The sentences of a paragraph do not add up to it: ${text.slice(0, 60)}…`,
    );
  }

  return sentences;
}

/** A seeded generator of numbers in [0, 1) (mulberry32). */
export function seededRandom(seed: number): () => number {
  let state = seed >>> 0;

  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let value = state;
    value = Math.imul(value ^ (value >>> 15), value | 1);
    value ^= value + Math.imul(value ^ (value >>> 7), value | 61);
    return ((value ^ (value >>> 14)) >>> 0) / 4294967296;
  };
}

export function shuffled<T>(items: readonly T[], next: () => number): T[] {
  const result = [...items];

  for (let index = result.length - 1; index > 0; index--) {
    const other = Math.floor(next() * (index + 1));
    [result[index], result[other]] = [result[other]!, result[index]!];
  }

  return result;
}

function setText(
  id: string,
  source: SetText["source"],
  intendedLevel: Difficulty,
  title: string,
  paragraphs: readonly string[],
): SetText {
  return {
    id,
    source,
    intended_level: intendedLevel,
    title,
    words: paragraphs.reduce(
      (total, paragraph) => total + countWords(paragraph),
      0,
    ),
    paragraphs: paragraphs.map((text) => ({
      text,
      sentences: splitSentences(text),
    })),
  };
}

type WrittenTexts = {
  version: string;
  written: string;
  writer: string;
  licence: string;
  texts: NewText[];
};

function readWritten(version: SetVersion): WrittenTexts {
  return JSON.parse(
    readFileSync(new URL(`${version}-texts.json`, DIRECTORY), "utf8"),
  ) as WrittenTexts;
}

export function buildSet(version: SetVersion = "v1") {
  const settings = SETS[version];
  const written = readWritten(version);
  const problems: string[] = [];

  if (written.version !== version) {
    problems.push(`${version}-texts.json says it is set ${written.version}`);
  }
  const texts: SetText[] = written.texts.map((text) => {
    const entry = setText(
      text.id,
      "written for the set",
      text.intended_level,
      text.title,
      text.paragraphs,
    );
    const target = TARGET_WORDS[text.intended_level];

    if (entry.words < target.min || entry.words > target.max) {
      problems.push(
        `${text.id}: ${entry.words} words, outside ${target.min}–${target.max} for ${text.intended_level}`,
      );
    }

    return entry;
  });

  for (const level of LEVELS) {
    const count = written.texts.filter(
      (text) => text.intended_level === level,
    ).length;

    if (count !== 5) {
      problems.push(`${count} new texts at ${level}, expected 5`);
    }
  }

  for (const slug of settings.published) {
    const article = WRITTEN_ARTICLES.find(
      (candidate) => candidate.slug === slug,
    );

    if (!article) {
      problems.push(`No written article has the slug "${slug}"`);
      continue;
    }
    texts.push(
      setText(
        `published-${article.slug}`,
        "published article",
        article.difficulty,
        article.title,
        article.paragraphs.map(({ english }) => english),
      ),
    );
  }

  const ids = new Set(texts.map((text) => text.id));

  if (ids.size !== texts.length) {
    problems.push("Two texts share an id");
  }

  // Sets are scored together, so a text id never repeats across them.
  for (const other of Object.keys(SETS) as SetVersion[]) {
    if (other !== version) {
      for (const text of readWritten(other).texts) {
        if (ids.has(text.id)) {
          problems.push(`${text.id} is also in set ${other}`);
        }
      }
    }
  }

  if (problems.length > 0) {
    throw new Error(problems.join("\n"));
  }

  const next = seededRandom(settings.seed);
  const order = shuffled(texts, next);
  const repeats = shuffled(order, next).slice(0, settings.repeats);
  const evaluationSet = {
    version: written.version,
    built_by: "tsx scripts/article-set.ts",
    new_texts: {
      written: written.written,
      writer: written.writer,
      licence: written.licence,
    },
    texts,
  };
  const labelling = {
    protocol: settings.protocol,
    seed: settings.seed,
    note: settings.note,
    ...("instruction" in settings ? { instruction: settings.instruction } : {}),
    items: [...order, ...repeats].map((text, index) => ({
      position: index + 1,
      id: text.id,
      title: text.title,
      paragraphs: text.paragraphs.map(({ text: paragraph }) => paragraph),
    })),
  };

  return { evaluationSet, labelling };
}

function main() {
  const check = process.argv.includes("--check");
  const files: Record<string, string> = {};
  const summaries: string[] = [];

  for (const version of Object.keys(SETS) as SetVersion[]) {
    const { evaluationSet, labelling } = buildSet(version);
    files[`${version}.json`] = `${JSON.stringify(evaluationSet, null, 2)}\n`;
    files[`${version}-labelling.json`] =
      `${JSON.stringify(labelling, null, 2)}\n`;
    const counts = LEVELS.map(
      (level) =>
        `${level} ${evaluationSet.texts.filter((text) => text.intended_level === level).length}`,
    );
    summaries.push(
      `set ${version}: ${evaluationSet.texts.length} texts (${counts.join(", ")}) and ${labelling.items.length} labelling items`,
    );
  }

  const stale: string[] = [];

  for (const [name, content] of Object.entries(files)) {
    const url = new URL(name, DIRECTORY);

    if (check) {
      let current = "";
      try {
        current = readFileSync(url, "utf8");
      } catch {
        // A missing file is stale.
      }
      if (current !== content) {
        stale.push(name);
      }
    } else {
      writeFileSync(url, content);
    }
  }

  if (stale.length > 0) {
    console.error(
      `Out of date: ${stale.join(", ")}. Run tsx scripts/article-set.ts.`,
    );
    process.exit(1);
  }

  console.log(`${check ? "Checked" : "Wrote"} ${summaries.join("; ")}.`);
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(process.argv[1]).href
) {
  main();
}
