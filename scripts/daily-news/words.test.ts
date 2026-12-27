// @vitest-environment node
import { readFile } from "node:fs/promises";

import { describe, expect, it } from "vitest";

import { EDITORIAL_DICTIONARY } from "../../prisma/editorial/dictionary";
import type { EditorialSense } from "../../prisma/editorial-dictionary";
import {
  changeDictionary,
  DICTIONARY_FILES,
  dictionaryCode,
  keepMeanings,
  replaceChoices,
  WordChangesError,
  wordSheet,
} from "./words";

const sense = (
  lemma: string,
  extra: Partial<EditorialSense> = {},
): EditorialSense => ({
  lemma,
  pos: "noun",
  ipa: "/test/",
  tr: `${lemma} (tr)`,
  en: `The meaning of ${lemma}.`,
  example: `An example with ${lemma}.`,
  ...extra,
});

const bankMoney = sense("bank", { id: "bank-money", forms: ["bank", "banks"] });
const bankRiver = sense("bank", { id: "bank-river", forms: ["bank"] });
const plan = sense("plan", { pos: "verb" });
const the = sense("the", { pos: "determiner" });
const dictionary = [bankMoney, bankRiver, plan, the];

function problemsOf(run: () => unknown) {
  try {
    run();
  } catch (error) {
    if (error instanceof WordChangesError) {
      return error.problems;
    }
    throw error;
  }
  return [];
}

describe("wordSheet", () => {
  it("sorts an article's words into missing, to choose and in use", () => {
    const sheet = wordSheet(
      {
        paragraphs: [
          { english: "The bank planned. The bank opened." },
          { english: "The banks." },
        ],
        senseChoices: { 1: { bank: ["bank-river", "bank-lake"] } },
      },
      dictionary,
    );

    expect(sheet.missing).toEqual([
      {
        form: "planned",
        paragraph: 1,
        sentence: "The bank planned.",
        similar: ["plan (verb)"],
      },
      {
        form: "opened",
        paragraph: 1,
        sentence: "The bank opened.",
        similar: [],
      },
    ]);
    expect(
      sheet.choices.map(({ occurrence, chosen }) => [occurrence, chosen]),
    ).toEqual([
      [0, "bank-river"],
      [1, null],
    ]);
    expect([...sheet.used.keys()]).toEqual([the, bankMoney]);
  });
});

describe("changeDictionary", () => {
  it("adds entries in order, spellings and ids, and says what they split", () => {
    const planNoun = sense("plan", { id: "plan-noun" });
    const { dictionary: next, split } = changeDictionary(dictionary, {
      entries: [planNoun, sense("open", { pos: "verb" })],
      forms: { "plan (verb)": ["planned"] },
      ids: { "plan (verb)": "plan-verb" },
    });

    expect(next.map(({ id, lemma }) => id ?? lemma)).toEqual([
      "bank-money",
      "bank-river",
      "open",
      "plan-verb",
      "plan-noun",
      "the",
    ]);
    expect(next[3]!.forms).toEqual(["plan", "planned"]);
    expect([...split]).toEqual([["plan", "plan-verb"]]);
  });

  it("refuses a second meaning until every one has an id", () => {
    expect(
      problemsOf(() =>
        changeDictionary(dictionary, { entries: [sense("plan")] }),
      ),
    ).toEqual([
      '"plan" now has 2 meanings, so "plan (verb)" needs an id under "ids"',
      '"plan" now has 2 meanings, so "plan (noun)" needs an id',
    ]);
  });

  it("refuses a name that fits no entry or several", () => {
    const old = sense("old", { pos: "adjective" });
    const older = sense("old", { pos: "adjective", forms: ["older"] });

    expect(
      problemsOf(() =>
        changeDictionary([old, older], {
          forms: {
            "new (adjective)": ["newer"],
            "old (adjective)": ["oldest"],
          },
        }),
      ),
    ).toEqual([
      'No entry is named "new (adjective)"; name one by its id, or as "plan (verb)"',
      '"old (adjective)" names 2 entries; choose "old (adjective): old" or "old (adjective): older"',
    ]);
    expect(
      changeDictionary([old, older], {
        forms: { "old (adjective): older": ["oldest"] },
      }).dictionary[1]!.forms,
    ).toEqual(["older", "oldest"]);
  });
});

describe("keepMeanings", () => {
  const paragraphs = [
    { english: "The plan is a good plan." },
    { english: "The bank." },
    { english: "Plan it." },
  ];

  it("gives every occurrence of a split spelling the meaning it had", () => {
    expect(
      keepMeanings(
        paragraphs,
        { 2: { bank: ["bank-money"] }, 3: { it: ["it-thing"] } },
        new Map([["plan", "plan-noun"]]),
      ),
    ).toEqual({
      1: { plan: ["plan-noun", "plan-noun"] },
      2: { bank: ["bank-money"] },
      3: { it: ["it-thing"], plan: ["plan-noun"] },
    });
  });

  it("leaves an article alone that uses no split spelling", () => {
    expect(
      keepMeanings(paragraphs, {}, new Map([["river", "river-water"]])),
    ).toBeNull();
  });
});

describe("replaceChoices", () => {
  const before = { 1: { bank: ["bank-money"] }, 2: { it: ["it-thing"] } };
  const after = {
    1: { bank: ["bank-money"] },
    2: { it: ["it-thing"], plan: ["plan-noun"] },
  };

  it("replaces only the choices of the article it is given", () => {
    const code = `const ALL = {
  "first-article": { 1: { bank: ["bank-money"] }, 2: { it: ["it-thing"] } },
  "second-article": { 2: { it: ["it-thing"] } },
};`;
    const next = replaceChoices(code, "first-article", before, after);

    expect(next).toContain('1: { bank: ["bank-money"] },');
    expect(next).toContain('2: { "it": ["it-thing"], "plan": ["plan-noun"] },');
    expect(next).toContain('"second-article": { 2: { it: ["it-thing"] } },');
  });

  it("adds choices to an article that has none, before its key words", () => {
    const next = replaceChoices(
      "const A = { slug: 'a', keyVocabulary: [] };",
      "senseChoices",
      {},
      after,
    );

    expect(next).toMatch(
      /senseChoices: \{[^]*plan-noun[^]*\},\nkeyVocabulary/u,
    );
  });
});

describe("dictionaryCode", () => {
  it("writes the committed files exactly, so a change touches only its words", async () => {
    for (const { file, code } of await dictionaryCode(EDITORIAL_DICTIONARY)) {
      const path = new URL(
        `../../prisma/editorial/dictionary/${file}`,
        import.meta.url,
      );

      expect(code).toBe(await readFile(path, "utf8"));
    }
  });

  it("writes an entry's fields in the usual order", async () => {
    const [file] = await dictionaryCode([
      { ...sense("bank"), id: "bank-money" },
    ]);

    expect(file!.code).toMatch(
      /\{\s+id: "bank-money",\s+lemma: "bank",\s+pos:/u,
    );
  });

  it("files every entry under its first letter", async () => {
    const files = await dictionaryCode(EDITORIAL_DICTIONARY);

    expect(files.map(({ file }) => file)).toEqual(
      DICTIONARY_FILES.map(({ file }) => file),
    );
    expect(files.reduce((total, { entries }) => total + entries, 0)).toBe(
      EDITORIAL_DICTIONARY.length,
    );
  });
});
