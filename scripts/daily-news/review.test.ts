// @vitest-environment node
import { describe, expect, it } from "vitest";

import type { EditorialSense } from "../../prisma/editorial-dictionary";
import { writtenNews } from "../../tests/support/written-articles";
import { newWords, pullRequestBody } from "./review";

const sense = (lemma: string, id?: string): EditorialSense => ({
  ...(id ? { id } : {}),
  lemma,
  pos: "noun",
  ipa: "/test/",
  tr: `${lemma} (tr)`,
  en: `The meaning of ${lemma}.`,
  example: `An example with ${lemma}.`,
});

describe("newWords", () => {
  it("lists each entry the article is first to use, once, in its sentence", () => {
    const earlier = {
      slug: "earlier",
      paragraphs: [{ english: "Banks. Rivers." }],
      senseChoices: { 1: { banks: ["bank-money"] } },
    };
    const article = {
      slug: "article",
      paragraphs: [{ english: "Rivers. Fish near banks. Fish." }],
      senseChoices: { 1: { banks: ["bank-river"] } },
    };
    const dictionary = [
      { ...sense("bank", "bank-money"), forms: ["banks"] },
      { ...sense("bank", "bank-river"), forms: ["banks"] },
      { ...sense("river"), forms: ["rivers"] },
      sense("fish"),
      sense("near"),
    ];

    expect(
      newWords(article, [earlier], dictionary).map(
        ({ sense: { id, lemma }, sentence }) => [id ?? lemma, sentence],
      ),
    ).toEqual([
      ["fish", "**Fish** near banks."],
      ["near", "Fish **near** banks."],
      ["bank-river", "Fish near **banks**."],
    ]);
  });
});

describe("pullRequestBody", () => {
  const article = writtenNews();
  const section = {
    article,
    facts: { numbers: ["12"], names: [], copied: [], turkish: [] },
    words: [
      {
        sense: sense("oven"),
        word: "ovens",
        sentence: "The **ovens** are hot.",
      },
    ],
  };
  const body = pullRequestBody([section]);

  it("shows both languages, the source, the new words and the checks", () => {
    for (const { english, turkish } of article.paragraphs) {
      expect(body).toContain(`${english}\n\n> ${turkish}`);
    }
    expect(body).toContain(`](${article.source.url})`);
    expect(body).toContain(
      "- **oven** (noun): oven (tr). The **ovens** are hot.",
    );
    expect(body).toContain("Numbers the story does not give: 12");
  });

  it("says what merging and closing do, for one article or several", () => {
    expect(body).toMatch(/^\*\*Merging this puts this article on the site/u);
    expect(pullRequestBody([section, section])).toMatch(
      /^\*\*Merging this puts these 2 articles on the site/u,
    );
  });
});
