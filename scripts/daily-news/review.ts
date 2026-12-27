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

export type NewWord = { sense: EditorialSense; word: string; sentence: string };

/** Each entry the article uses and no article in `earlier` does, once. */
export function newWords(
  article: ArticleWords,
  earlier: readonly ArticleWords[],
  dictionary: readonly EditorialSense[],
): NewWord[] {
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
  const found: NewWord[] = [];

  for (const { paragraphOrder, start, end, sense } of resolve([article])) {
    if (!known.has(sense)) {
      const { english } = article.paragraphs[paragraphOrder - 1]!;
      const span = sentenceSpanAt(english, start)!;

      known.add(sense);
      found.push({
        sense,
        word: english.slice(start, end),
        sentence: `${english.slice(span.start, start)}**${english.slice(start, end)}**${english.slice(end, span.end)}`,
      });
    }
  }

  return found;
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

function articleSection({
  article,
  facts,
  words,
}: {
  article: WrittenNews;
  facts: FactCheck;
  words: readonly NewWord[];
}) {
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
    details(
      `New dictionary words (${words.length})`,
      words.map(
        ({ sense, sentence }) =>
          `- **${sense.lemma}** (${sense.pos}): ${sense.tr}. ${sentence}`,
      ),
    ),
    details("Automatic checks against the story", factLines(facts)),
  ].join("\n\n");
}

export function pullRequestBody(
  sections: ReadonlyArray<Parameters<typeof articleSection>[0]>,
) {
  const many = sections.length > 1;

  return [
    `**Merging this puts ${many ? `these ${sections.length} articles` : "this article"} on the site within a few minutes.** To turn ${many ? "them" : "it"} down, close it: the daily news does not use a story from a closed pull request again.`,
    ...sections.map(articleSection),
  ].join("\n\n");
}
