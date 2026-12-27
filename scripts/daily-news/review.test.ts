// @vitest-environment node
import { describe, expect, it } from "vitest";

import type { EditorialSense } from "../../prisma/editorial-dictionary";
import { writtenNews } from "../../tests/support/written-articles";
import { MAX_BODY_LENGTH, newWords, pullRequestBody } from "./review";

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
  it("lists each entry the article is first to use, once, by sentence", () => {
    const earlier = {
      slug: "earlier",
      paragraphs: [{ english: "Banks. Rivers." }],
      senseChoices: { 1: { banks: ["bank-money"] } },
    };
    const article = {
      slug: "article",
      paragraphs: [
        { english: "Rivers. Fish near banks of rivers. Fish." },
        { english: "Of fish? Boats!" },
      ],
      senseChoices: { 1: { banks: ["bank-river"] } },
    };
    const dictionary = [
      { ...sense("bank", "bank-money"), forms: ["banks"] },
      { ...sense("bank", "bank-river"), forms: ["banks"] },
      { ...sense("river"), forms: ["rivers"] },
      { ...sense("boat"), forms: ["boats"] },
      sense("fish"),
      sense("near"),
      sense("of"),
    ];

    expect(
      newWords(article, [earlier], dictionary).map(({ sentence, senses }) => [
        sentence,
        senses.map(({ id, lemma }) => id ?? lemma),
      ]),
    ).toEqual([
      [
        "**Fish** **near** **banks** **of** rivers.",
        ["fish", "near", "bank-river", "of"],
      ],
      ["**Boats**!", ["boat"]],
    ]);
  });
});

describe("pullRequestBody", () => {
  const article = writtenNews();
  const section = {
    article,
    facts: { numbers: ["12"], names: [], copied: [], turkish: [] },
    words: [
      { sentence: "The **ovens** are hot.", senses: [sense("oven")] },
      { sentence: "**We** **bake**.", senses: [sense("we"), sense("bake")] },
    ],
  };
  const body = pullRequestBody([section]);

  it("shows both languages, the source, the new words and the checks", () => {
    for (const { english, turkish } of article.paragraphs) {
      expect(body).toContain(`${english}\n\n> ${turkish}`);
    }
    expect(body).toContain(`](${article.source.url})`);
    expect(body).toContain("New dictionary words (3)");
    expect(body).toContain(
      "The **ovens** are hot.\n\n- oven (noun): oven (tr)",
    );
    expect(body).toContain("Numbers the story does not give: 12");
  });

  it("leaves the new words out when GitHub would refuse the length", () => {
    const long = {
      ...section,
      words: [
        {
          sentence: "x".repeat(MAX_BODY_LENGTH),
          senses: [sense("we"), sense("bake")],
        },
      ],
    };
    const short = pullRequestBody([long]);

    expect(short.length).toBeLessThan(MAX_BODY_LENGTH);
    expect(short).toContain("**New dictionary words:** 2, in the files");
    expect(short).toContain(article.paragraphs[0]!.turkish);
  });

  it("says what merging and closing do, for one article or several", () => {
    expect(body).toMatch(/^\*\*Merging this puts this article on the site/u);
    expect(pullRequestBody([section, section])).toMatch(
      /^\*\*Merging this puts these 2 articles on the site/u,
    );
  });
});
