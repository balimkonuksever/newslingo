import {
  type EditorialSense,
  resolveEditorialSenses,
  type SenseChoices,
} from "../../prisma/editorial-dictionary";
import { REFERENCE_CATEGORIES } from "../../prisma/reference/categories";
import type { WrittenNews } from "../../prisma/written-articles";
import { countWords } from "../../src/lib/reading-time";
import { sentenceSpanAt } from "../../src/lib/text/segment";
import type { FactCheck } from "./facts";

// The description of a daily news pull request: all its reviewer needs to
// read, on a phone too, before merging it puts the article on the site.

type ArticleWords = {
  slug: string;
  paragraphs: ReadonlyArray<{ english: string }>;
  senseChoices?: SenseChoices[string];
};

/** A sentence with its new words in bold, and the entry of each. */
export type NewWords = { sentence: string; senses: EditorialSense[] };

/** Each entry the article uses and no article in `earlier` does, once. */
export function newWords(
  article: ArticleWords,
  earlier: readonly ArticleWords[],
  dictionary: readonly EditorialSense[],
): NewWords[] {
  const resolve = (articles: readonly ArticleWords[]) =>
    resolveEditorialSenses(
      articles,
      dictionary,
      Object.fromEntries(
        articles.map(({ slug, senseChoices }) => [slug, senseChoices ?? {}]),
      ),
      { requireEveryEntryUsed: false },
    );
  const known = new Set(resolve(earlier).map(({ sense }) => sense));
  const sentences = new Map<
    string,
    { text: string; from: number; senses: EditorialSense[] }
  >();

  for (const { paragraphOrder, start, end, sense } of resolve([article])) {
    if (!known.has(sense)) {
      const { english } = article.paragraphs[paragraphOrder - 1]!;
      const span = sentenceSpanAt(english, start)!;
      const key = `${paragraphOrder}:${span.start}`;
      const found = sentences.get(key) ?? {
        text: "",
        from: span.start,
        senses: [],
      };

      known.add(sense);
      sentences.set(key, {
        text: `${found.text}${english.slice(found.from, start)}**${english.slice(start, end)}**`,
        from: end,
        senses: [...found.senses, sense],
      });
    }
  }

  return [...sentences].map(([key, { text, from, senses }]) => {
    const [paragraph, at] = key.split(":").map(Number) as [number, number];
    const { english } = article.paragraphs[paragraph - 1]!;

    return {
      sentence: text + english.slice(from, sentenceSpanAt(english, at)!.end),
      senses,
    };
  });
}

const day = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "long",
  year: "numeric",
  timeZone: "UTC",
});

function details(summary: string, lines: readonly string[]) {
  return [
    `<details><summary>${summary}</summary>`,
    "",
    ...lines,
    "",
    "</details>",
  ].join("\n");
}

/** What the automatic checks found, one line each. */
export function factLines({ numbers, names, copied, turkish }: FactCheck) {
  return [
    `- Numbers the story does not give: ${numbers.join(", ") || "none"}`,
    `- Names the story does not use: ${names.join(", ") || "none"}`,
    `- Long wording copied from the story: ${copied.map((run) => `“${run}”`).join("; ") || "none"}`,
    `- Numbers that differ between the English and the Turkish: ${turkish.join("; ") || "none"}`,
  ];
}

type Section = {
  article: WrittenNews;
  facts: FactCheck;
  words: readonly NewWords[];
};

function wordsSection(words: Section["words"], withList: boolean) {
  const count = words.reduce((total, { senses }) => total + senses.length, 0);

  return withList
    ? details(
        `New dictionary words (${count})`,
        words.flatMap(({ sentence, senses }) => [
          sentence,
          "",
          ...senses.map(({ lemma, pos, tr }) => `- ${lemma} (${pos}): ${tr}`),
          "",
        ]),
      )
    : `**New dictionary words:** ${count}, in the files under \`prisma/editorial/dictionary/\`. Their list does not fit here.`;
}

function articleSection(
  { article, facts, words }: Section,
  withWordList: boolean,
) {
  const category = REFERENCE_CATEGORIES.find(
    ({ slug }) => slug === article.categorySlug,
  )!.name;
  const length = article.paragraphs.reduce(
    (total, { english }) => total + countWords(english),
    0,
  );
  const keyWords = article.keyVocabulary.map(({ word }) => word).join(", ");

  return [
    `## ${article.title}`,
    `**${category} · ${article.difficulty} · ${length} words**, from [${article.source.name}, ${day.format(article.source.publishedAt)}](${article.source.url})`,
    `_${article.shortSummary}_`,
    ...article.paragraphs.map(
      ({ english, turkish }) => `${english}\n\n> ${turkish}`,
    ),
    `**Key words:** ${keyWords}`,
    wordsSection(words, withWordList),
    details("Automatic checks against the story", factLines(facts)),
  ].join("\n\n");
}

/** GitHub refuses a longer description. */
export const MAX_BODY_LENGTH = 65_536;

/** The description, without the lists of new words if it would be too long. */
export function pullRequestBody(sections: readonly Section[]): string {
  const many = sections.length > 1;
  const body = (withWordList: boolean) =>
    [
      `**Merging this puts ${many ? `these ${sections.length} articles` : "this article"} on the site within a few minutes.** To turn ${many ? "them" : "it"} down, close it: the daily news does not use a story from a closed pull request again.`,
      ...sections.map((section) => articleSection(section, withWordList)),
    ].join("\n\n");
  const full = body(true);

  return full.length <= MAX_BODY_LENGTH ? full : body(false);
}
