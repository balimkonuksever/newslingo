// @vitest-environment node
import { describe, expect, it } from "vitest";

import { writtenNews } from "../../tests/support/written-articles";
import {
  categoryNeeds,
  heldSubjects,
  newsAddresses,
  newsPath,
  plainText,
} from "./stories";

describe("heldSubjects", () => {
  it.each([
    ["PM statement on the ceasefire", "war and terrorism"],
    ["Man jailed over waste site", "crime and justice"],
    ["Flood warnings for the weekend", "disasters and health"],
    ["Meeting with President Erdoğan", "Turkey"],
    ["Trade talks with Türkiye", "Turkey"],
    ["New rules for vapes", "advice and promotion"],
  ])("holds back “%s”", (title, subject) => {
    expect(heldSubjects(title)).toMatchObject([{ subject }]);
  });

  it("matches whole words only", () => {
    expect(
      heldSubjects("Award for software that warns growers about their grapes"),
    ).toEqual([]);
  });

  it("reports every subject, so one never hides a mention of Turkey", () => {
    expect(
      heldSubjects("Fraud charges after a court case in Cyprus").map(
        ({ subject }) => subject,
      ),
    ).toEqual(["crime and justice", "Turkey"]);
  });
});

describe("newsAddresses", () => {
  it("finds the stories a pull request's description links to", () => {
    expect(
      newsAddresses(
        "From [Defra](https://www.gov.uk/government/news/new-river-walks) and <https://www.gov.uk/government/news/old-bridge>, not https://www.gov.uk/help.",
      ),
    ).toEqual([
      "https://www.gov.uk/government/news/new-river-walks",
      "https://www.gov.uk/government/news/old-bridge",
    ]);
  });
});

describe("newsPath", () => {
  it("takes a GOV.UK news page's address or path", () => {
    const path = "/government/news/new-river-walks";

    expect(newsPath(`https://www.gov.uk${path}`)).toBe(path);
    expect(newsPath(`https://www.gov.uk${path}?utm=1#top`)).toBe(path);
    expect(newsPath(path)).toBe(path);
  });

  it.each([
    "https://www.gov.uk/government/speeches/a-speech",
    "https://www.gov.uk.example/government/news/new-river-walks",
    "https://example.com/government/news/new-river-walks",
    "/government/news/../../api/content",
    "new-river-walks",
  ])("refuses %s", (address) => {
    expect(() => newsPath(address)).toThrow("Not a GOV.UK news page");
  });
});

describe("plainText", () => {
  it("gives a line per paragraph and list item, without markup", () => {
    expect(
      plainText(
        '<div class="govspeak"><h2 id="a">What\n changes</h2><p>It costs <strong>&pound;4.4&nbsp;million</strong> &amp; opens&#x2019;s soon.</p><ul><li><p>One</p></li><li>Two</li></ul></div>',
      ),
    ).toBe("What changes\nIt costs £4.4 million & opens’s soon.\nOne\nTwo");
  });
});

describe("categoryNeeds", () => {
  const article = (
    categorySlug: "world" | "technology",
    difficulty: "A2" | "B1" | "B2" | "C1",
    day: string,
  ) => ({
    ...writtenNews(),
    categorySlug,
    difficulty,
    publishedOnSite: new Date(day),
  });

  it("puts the category that has waited longest first", () => {
    const needs = categoryNeeds([
      article("world", "A2", "2026-12-02"),
      article("technology", "A2", "2026-12-01"),
    ]);

    expect(needs.at(-1)).toMatchObject({ category: "world", articles: 1 });
    expect(needs.at(-2)).toMatchObject({
      category: "technology",
      newest: "2026-12-01",
    });
    expect(needs[0]).toMatchObject({ articles: 0, newest: null });
  });

  it("continues a category with the level it has fewest articles at", () => {
    const level = (...articles: ReturnType<typeof article>[]) =>
      categoryNeeds(articles).find(({ category }) => category === "world")!
        .nextLevel;

    expect(level()).toBe("A2");
    // The category's own rotation counts before the whole site's.
    expect(
      level(
        article("world", "A2", "2026-12-01"),
        ...(["B1", "B2", "C1"] as const).flatMap((difficulty) => [
          article("technology", difficulty, "2026-12-02"),
          article("technology", difficulty, "2026-12-03"),
        ]),
      ),
    ).toBe("B1");
    expect(
      level(
        article("world", "A2", "2026-12-01"),
        article("world", "B1", "2026-12-02"),
        article("technology", "B2", "2026-12-03"),
      ),
    ).toBe("C1");
    expect(
      level(
        article("world", "A2", "2026-12-01"),
        article("world", "B1", "2026-12-02"),
        article("world", "B2", "2026-12-03"),
        article("world", "C1", "2026-12-04"),
        article("world", "A2", "2026-12-05"),
      ),
    ).toBe("B1");
  });
});
