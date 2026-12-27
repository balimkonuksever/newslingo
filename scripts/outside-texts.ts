// Splits texts prepared outside the app for milestone C into sentences
// exactly as the app splits them (splitSentences, built on sentenceSpanAt).
// Reads prepared.json in the folder given, by default
// ml/data/raw/outside-texts/ (written by `python -I -m newslingo_ml.outside_texts`,
// the comparison fixed in IMPLEMENTATION_PLAN.md on 2026-12-10), and writes
// split.json beside it. ml/data/raw/level-sources/onestop/ holds the
// OneStopEnglish texts (`python -I -m newslingo_ml.level_sources`). Both
// files stay out of git, as all raw data does.
//
//   tsx scripts/outside-texts.ts [folder]
import { readFileSync, writeFileSync } from "node:fs";
import { relative, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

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

const DEFAULT_DIRECTORY = new URL(
  "../ml/data/raw/outside-texts/",
  import.meta.url,
);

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
  const directory = process.argv[2]
    ? pathToFileURL(`${resolve(process.argv[2])}/`)
    : DEFAULT_DIRECTORY;
  const prepared = JSON.parse(
    readFileSync(new URL("prepared.json", directory), "utf8"),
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

  const target = new URL("split.json", directory);
  writeFileSync(target, `${JSON.stringify({ sets: prepared.sets, texts })}\n`);
  console.log(
    `${texts.length} texts, ${sentences} sentences: ${relative(process.cwd(), fileURLToPath(target))}`,
  );
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(process.argv[1]).href
) {
  main();
}
