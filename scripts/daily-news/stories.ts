import type { WrittenArticle } from "../../prisma/written-articles";
import {
  REFERENCE_CATEGORIES,
  type ReferenceCategorySlug,
} from "../../prisma/reference/categories";
import type { Difficulty } from "../../src/generated/prisma/enums";

// Finding a GOV.UK story to adapt (docs/editorial/daily-news.md): which
// recent ones the sensitive-news policy may allow, what one says, and which
// level each category needs next.

/** The only pages the daily news may adapt: GOV.UK news and press releases. */
const NEWS_PATH = /^\/government\/news\/[a-z0-9-]+$/;

/**
 * The hold terms of docs/editorial/sensitive-news.md. They only shorten the
 * list: whoever picks a story still applies the policy itself.
 */
const HELD_TERMS: Record<string, readonly string[]> = {
  "war and terrorism": [
    "war",
    "armed conflict",
    "armed forces",
    "military",
    "troops",
    "missile",
    "airstrike",
    "bomb",
    "explosion",
    "terror",
    "terrorism",
    "terrorist",
    "hostage",
    "ceasefire",
    "invasion",
    "genocide",
    "atrocity",
    "massacre",
  ],
  "violence and death": [
    "attack",
    "shooting",
    "stabbing",
    "killed",
    "killing",
    "murder",
    "dead",
    "death",
    "died",
    "fatal",
    "injured",
  ],
  "crime and justice": [
    "arrest",
    "arrested",
    "charged",
    "convicted",
    "sentenced",
    "jailed",
    "prison",
    "trial",
    "court",
    "police",
    "fraud",
    "trafficking",
  ],
  "abuse, sex and self-harm": [
    "abuse",
    "exploitation",
    "grooming",
    "sexual",
    "rape",
    "assault",
    "suicide",
    "self-harm",
    "overdose",
  ],
  "disasters and health": [
    "earthquake",
    "flood",
    "wildfire",
    "hurricane",
    "crash",
    "collision",
    "outbreak",
    "epidemic",
    "pandemic",
    "disease",
    "cancer",
    "vaccine",
    "surgery",
    "cosmetic procedure",
    "injection",
  ],
  "politics and protest": [
    "election",
    "referendum",
    "opposition",
    "protest",
    "riot",
    "coup",
  ],
  "religion, ethnicity and migration": [
    "religion",
    "religious",
    "mosque",
    "church",
    "synagogue",
    "temple",
    "migrant",
    "migration",
    "asylum",
    "refugee",
    "deportation",
    "ethnic",
    "racism",
    "racist",
  ],
  Turkey: [
    "turkey",
    "turkiye",
    "turkish",
    "ankara",
    "istanbul",
    "erdogan",
    "cyprus",
    "pkk",
  ],
  "advice and promotion": [
    "diet",
    "weight loss",
    "supplement",
    "cryptocurrency",
    "crypto",
    "gambling",
    "betting",
    "casino",
    "alcohol",
    "tobacco",
    "smoking",
    "vaping",
    "vape",
  ],
};

const HELD_PATTERNS = Object.entries(HELD_TERMS).map(
  ([subject, terms]) =>
    [subject, new RegExp(`\\b(${terms.join("|")})(?:s|es)?\\b`, "u")] as const,
);

/** Lower case without accents, so "Erdoğan" and "Türkiye" match their terms. */
function fold(text: string) {
  return text.toLowerCase().normalize("NFKD").replace(/\p{M}/gu, "");
}

/** Every held subject `text` mentions, each with the term that says so. */
export function heldSubjects(text: string) {
  const folded = fold(text);

  return HELD_PATTERNS.flatMap(([subject, pattern]) => {
    const term = pattern.exec(folded)?.[1];
    return term ? [{ subject, term }] : [];
  });
}

/** The GOV.UK news addresses `text` mentions. */
export function newsAddresses(text: string): string[] {
  return (
    text.match(/https:\/\/www\.gov\.uk\/government\/news\/[a-z0-9-]+/gu) ?? []
  );
}

/** The path of a GOV.UK news page, from its address or path. */
export function newsPath(address: string) {
  const path = address.startsWith("/")
    ? address
    : URL.canParse(address) && new URL(address).host === "www.gov.uk"
      ? new URL(address).pathname
      : "";

  if (!NEWS_PATH.test(path)) {
    throw new Error(
      `Not a GOV.UK news page: ${address}. Expected https://www.gov.uk/government/news/…`,
    );
  }

  return path;
}

const ENTITIES: Record<string, string> = {
  amp: "&",
  apos: "'",
  gt: ">",
  hellip: "…",
  ldquo: "“",
  lsquo: "‘",
  lt: "<",
  mdash: "—",
  nbsp: " ",
  ndash: "–",
  pound: "£",
  quot: '"',
  rdquo: "”",
  rsquo: "’",
};

/**
 * The text of a GOV.UK page's HTML, one line per paragraph, heading or list
 * item. It is for reading and comparing only and never reaches a page.
 */
export function plainText(html: string) {
  return html
    .replace(/\s+/gu, " ")
    .replace(/<\/(?:p|li|h[1-6]|td|th|blockquote|div)>|<br\s*\/?>/giu, "\n")
    .replace(/<[^>]*>/gu, "")
    .replace(/&(?:#x([\da-f]+)|#(\d+)|([a-z]+));/giu, (all, hex, code, name) =>
      hex || code
        ? String.fromCodePoint(hex ? parseInt(hex, 16) : Number(code))
        : (ENTITIES[name] ?? all),
    )
    .split("\n")
    .map((line) => line.replace(/\s+/gu, " ").trim())
    .filter((line) => line !== "")
    .join("\n");
}

const LEVELS: readonly Difficulty[] = ["A2", "B1", "B2", "C1"];

export type CategoryNeed = {
  category: ReferenceCategorySlug;
  articles: number;
  /** The day of its newest article, or null without one. */
  newest: string | null;
  nextLevel: Difficulty;
};

/**
 * What each category needs, the one that has waited longest first: its
 * rotation through the levels continues with the level it has fewest articles
 * at, then the one the whole site has fewest at, then the easier one.
 */
export function categoryNeeds(
  articles: readonly WrittenArticle[],
): CategoryNeed[] {
  const count = (level: Difficulty, category?: string) =>
    articles.filter(
      ({ difficulty, categorySlug }) =>
        difficulty === level && (!category || categorySlug === category),
    ).length;

  return REFERENCE_CATEGORIES.map(({ slug }) => {
    const own = articles.filter(({ categorySlug }) => categorySlug === slug);
    const days = own
      .map((article) =>
        (article.publishedOnSite ?? new Date()).toISOString().slice(0, 10),
      )
      .sort();
    const [nextLevel] = [...LEVELS].sort(
      (a, b) =>
        count(a, slug) - count(b, slug) ||
        count(a) - count(b) ||
        LEVELS.indexOf(a) - LEVELS.indexOf(b),
    );

    return {
      category: slug,
      articles: own.length,
      newest: days.at(-1) ?? null,
      nextLevel: nextLevel!,
    };
  }).sort((a, b) => (a.newest ?? "").localeCompare(b.newest ?? ""));
}
