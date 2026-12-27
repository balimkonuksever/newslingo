// @vitest-environment node
import { describe, expect, it } from "vitest";

import {
  checkFacts,
  copiedRuns,
  LONGEST_SHARED_RUN,
  namesNotInStory,
  numbersNotInStory,
  numbersThatDiffer,
} from "./facts";

const story =
  "The Environment Agency will open five new river walks in Leeds. They cost £4,400,000 and 12.5% of the paths are new, Environment Secretary Emma Reynolds said.";

describe("numbersNotInStory", () => {
  it("lists numbers the story does not give, however it writes them", () => {
    expect(
      numbersNotInStory(
        "The 5 walks cost £4400000. About 12.5% are new, and 30 more will open in 2027.",
        story,
      ),
    ).toEqual(["30", "2027"]);
  });
});

describe("namesNotInStory", () => {
  it("lists capitalized words the story does not use, not sentence starts", () => {
    expect(
      namesNotInStory(
        "Walkers in Leeds and York are happy. Families like the Agency's paths, Emma Reynolds said. I do too.",
        story,
      ),
    ).toEqual(["York"]);
  });
});

describe("copiedRuns", () => {
  it("lists only wording longer than the limit, once and whole", () => {
    const copied =
      "The Environment Agency will open five new river walks in Leeds";
    const words = copied.split(" ");

    expect(copiedRuns(`Good news. ${copied}, it says.`, story)).toEqual([
      copied,
    ]);
    expect(
      copiedRuns(words.slice(0, LONGEST_SHARED_RUN).join(" "), story),
    ).toEqual([]);
  });
});

describe("numbersThatDiffer", () => {
  it("compares each paragraph's numbers, whatever separates thousands", () => {
    expect(
      numbersThatDiffer([
        {
          english: "It costs £4,400 and 12.5% is new.",
          turkish: "4.400 sterline mal oluyor ve %12,5'i yeni.",
        },
        { english: "It opens on 26 December.", turkish: "Aralık'ta açılıyor." },
      ]),
    ).toEqual(["¶2: English has 26, Turkish has none"]);
  });
});

describe("checkFacts", () => {
  it("checks the title, the summary and every paragraph", () => {
    expect(
      checkFacts(
        {
          title: "6 New River Walks",
          shortSummary: "New walks open in Hull.",
          paragraphs: [
            { english: "The walks are in Bath.", turkish: "Yollar Bath'ta." },
          ],
        },
        story,
      ),
    ).toEqual({
      numbers: ["6"],
      names: ["Hull", "Bath"],
      copied: [],
      turkish: [],
    });
  });
});
