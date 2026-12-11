// Splits the outside texts of milestone C's comparison, fixed in
// IMPLEMENTATION_PLAN.md on 2026-12-10, into sentences exactly as the app
// splits them (splitSentences, built on sentenceSpanAt). Reads
// ml/data/raw/outside-texts/prepared.json, written by
// `python -I -m newslingo_ml.outside_texts`, and writes split.json beside it.
// Both files stay out of git: the texts are licensed for non-commercial use.
//
//   tsx scripts/outside-texts.ts
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

import { splitSentences } from "./article-set";

type PreparedText = {
  id: string;
  set: string;
  level: number;
  paragraphs: string[];
};

type Prepared = {
  sets: Record<string, { revision: string; sha256: string }>;
  texts: PreparedText[];
};

const DIRECTORY = new URL("../ml/data/raw/outside-texts/", import.meta.url);

export function splitTexts(texts: readonly PreparedText[]) {
  return texts.map((text) => ({
    id: text.id,
    set: text.set,
    level: text.level,
    paragraphs: text.paragraphs.map((paragraph) => ({
      text: paragraph,
      sentences: splitSentences(paragraph),
    })),
  }));
}

function main() {
  const prepared = JSON.parse(
    readFileSync(new URL("prepared.json", DIRECTORY), "utf8"),
  ) as Prepared;
  const texts = splitTexts(prepared.texts);
  const sentences = texts.reduce(
    (total, text) =>
      total +
      text.paragraphs.reduce(
        (sum, paragraph) => sum + paragraph.sentences.length,
        0,
      ),
    0,
  );

  writeFileSync(
    new URL("split.json", DIRECTORY),
    `${JSON.stringify({ sets: prepared.sets, texts })}\n`,
  );
  console.log(
    `${texts.length} texts, ${sentences} sentences: ml/data/raw/outside-texts/split.json`,
  );
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(process.argv[1]).href
) {
  main();
}
