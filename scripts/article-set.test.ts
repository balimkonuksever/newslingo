// @vitest-environment node
import { readFileSync } from "node:fs";

import { describe, expect, it } from "vitest";

import {
  buildSet,
  seededRandom,
  type SetVersion,
  SETS,
  shuffled,
  splitSentences,
} from "./article-set";

const directory = new URL("../ml/data/article-set/", import.meta.url);

describe("splitSentences", () => {
  it("splits as the reader does, keeping a title with its name", () => {
    expect(
      splitSentences("Mr. Brown opened the shop. Was it busy? Yes!"),
    ).toEqual(["Mr. Brown opened the shop.", "Was it busy?", "Yes!"]);
  });

  it("keeps a closing quotation mark with its sentence", () => {
    expect(
      splitSentences("They call it the “wobbly bridge”. It no longer moves."),
    ).toEqual(["They call it the “wobbly bridge”.", "It no longer moves."]);
  });
});

describe.each(Object.keys(SETS) as SetVersion[])(
  "article set %s",
  (version) => {
    const { evaluationSet, labelling } = buildSet(version);

    it("is the committed set, so the data never drifts from the script", () => {
      expect(readFileSync(new URL(`${version}.json`, directory), "utf8")).toBe(
        `${JSON.stringify(evaluationSet, null, 2)}\n`,
      );
      expect(
        readFileSync(new URL(`${version}-labelling.json`, directory), "utf8"),
      ).toBe(`${JSON.stringify(labelling, null, 2)}\n`);
    });

    it("shows every text once, then a few again", () => {
      const ids = evaluationSet.texts.map((text) => text.id).sort();
      const first = labelling.items.slice(0, ids.length).map((item) => item.id);
      const again = labelling.items.slice(ids.length).map((item) => item.id);

      expect([...first].sort()).toEqual(ids);
      expect(again).toHaveLength(SETS[version].repeats);
      expect(new Set(again).size).toBe(SETS[version].repeats);
      expect(again.every((id) => ids.includes(id))).toBe(true);
    });

    it("never tells the labeller a text's intended level", () => {
      const shown = JSON.stringify(labelling);

      expect(shown).not.toContain("intended");
      for (const item of labelling.items) {
        expect(Object.keys(item).sort()).toEqual([
          "id",
          "paragraphs",
          "position",
          "title",
        ]);
      }
    });

    it("holds the published articles it was built with and no later one", () => {
      const published = evaluationSet.texts.filter(
        (text) => text.source === "published article",
      );

      expect(published.map((text) => text.id)).toEqual(
        SETS[version].published.map((slug) => `published-${slug}`),
      );
    });
  },
);

it("never reuses a text across sets", () => {
  const ids = (Object.keys(SETS) as SetVersion[]).flatMap((version) =>
    buildSet(version).evaluationSet.texts.map((text) => text.id),
  );

  expect(new Set(ids).size).toBe(ids.length);
});

describe("shuffled", () => {
  it("gives the same order for the same seed and keeps every item", () => {
    const items = ["a", "b", "c", "d", "e", "f"];
    const once = shuffled(items, seededRandom(7));

    expect(shuffled(items, seededRandom(7))).toEqual(once);
    expect([...once].sort()).toEqual(items);
  });
});
