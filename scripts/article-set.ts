// Builds the article-level evaluation set of milestone C from the texts
// written for it in ml/data/article-set/v1-texts.json and the published
// written articles. Each paragraph is split into sentences exactly as the app
// splits them (sentenceSpanAt in src/lib/text/segment.ts), and each new text's
// English length is checked against TARGET_WORDS for its intended level.
//
// Writes ml/data/article-set/v1.json, which the evaluation reads, and
// ml/data/article-set/v1-labelling.json, which the labelling page shows: every
// text once in an order fixed by the seed, then six of them again, without
// their intended levels.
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

export const SEED = 20261129;
export const REPEATS = 6;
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

export function buildSet() {
  const written = JSON.parse(
    readFileSync(new URL("v1-texts.json", DIRECTORY), "utf8"),
  ) as {
    version: string;
    written: string;
    writer: string;
    licence: string;
    texts: NewText[];
  };
  const problems: string[] = [];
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

  for (const article of WRITTEN_ARTICLES) {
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

  if (problems.length > 0) {
    throw new Error(problems.join("\n"));
  }

  const next = seededRandom(SEED);
  const order = shuffled(texts, next);
  const repeats = shuffled(order, next).slice(0, REPEATS);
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
    protocol: "article-labels-v1",
    seed: SEED,
    note: "Every text once in a seeded order, then six again. Intended levels are left out on purpose.",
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
  const { evaluationSet, labelling } = buildSet();
  const files = {
    "v1.json": `${JSON.stringify(evaluationSet, null, 2)}\n`,
    "v1-labelling.json": `${JSON.stringify(labelling, null, 2)}\n`,
  };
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

  const counts = LEVELS.map(
    (level) =>
      `${level} ${evaluationSet.texts.filter((text) => text.intended_level === level).length}`,
  );
  console.log(
    `${check ? "Checked" : "Wrote"} ${evaluationSet.texts.length} texts (${counts.join(", ")}) and ${labelling.items.length} labelling items.`,
  );
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(process.argv[1]).href
) {
  main();
}
