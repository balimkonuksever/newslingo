import { sentenceSpanAt } from "../../src/lib/text/segment";
import { normalizeWord, tokenize } from "../../src/lib/text/tokenize";

// Automatic checks of an adaptation against its story. They list what to look
// at again and prove nothing: a fact can be wrong with every number right.

/** As many words in a row as an adaptation may share with its story. */
export const LONGEST_SHARED_RUN = 8;

const NUMBER = /\d+(?:[.,]\d+)*/gu;

const NUMBER_WORDS: Record<string, string> = {
  one: "1",
  two: "2",
  three: "3",
  four: "4",
  five: "5",
  six: "6",
  seven: "7",
  eight: "8",
  nine: "9",
  ten: "10",
  eleven: "11",
  twelve: "12",
};

const words = (text: string) =>
  tokenize(text)
    .filter(({ kind }) => kind === "word")
    .map((token) => ({ ...token, word: normalizeWord(token.text) }));

/** A number as English writes it, without its thousands separators. */
const plainNumber = (number: string) => number.replaceAll(",", "");

/** Numbers in `english` that the story does not give, in digits or words. */
export function numbersNotInStory(english: string, story: string) {
  const known = new Set([
    ...[...story.matchAll(NUMBER)].map(([number]) => plainNumber(number)),
    ...words(story).flatMap(({ word }) => NUMBER_WORDS[word] ?? []),
  ]);

  return [
    ...new Set(
      [...english.matchAll(NUMBER)]
        .map(([number]) => number)
        .filter((number) => !known.has(plainNumber(number))),
    ),
  ];
}

/**
 * Capitalized words in `english` that the story never uses. A sentence's
 * first word is left out, since its capital says nothing.
 */
export function namesNotInStory(english: string, story: string) {
  const known = new Set(words(story).map(({ word }) => word));

  return [
    ...new Set(
      words(english)
        .filter(({ text, start, word }) => {
          const sentence = sentenceSpanAt(english, start);
          const isFirst =
            !sentence ||
            !/[\p{L}\p{N}]/u.test(english.slice(sentence.start, start));

          return (
            /^\p{Lu}/u.test(text) &&
            !isFirst &&
            word !== "i" &&
            !known.has(word) &&
            !known.has(word.replace(/'s$/u, ""))
          );
        })
        .map(({ text }) => text),
    ),
  ];
}

/** Runs of more than LONGEST_SHARED_RUN words that `english` copies. */
export function copiedRuns(english: string, story: string) {
  const size = LONGEST_SHARED_RUN + 1;
  const storyWords = words(story).map(({ word }) => word);
  const runs = new Set(
    storyWords.map((_, index) =>
      storyWords.slice(index, index + size).join(" "),
    ),
  );
  const own = words(english);
  const copied: string[] = [];
  let end = 0;

  for (let index = 0; index + size <= own.length; index += 1) {
    const isCopied = (at: number) =>
      at + size <= own.length &&
      runs.has(
        own
          .slice(at, at + size)
          .map(({ word }) => word)
          .join(" "),
      );

    if (index >= end && isCopied(index)) {
      let last = index;
      while (isCopied(last + 1)) {
        last += 1;
      }
      end = last + size;
      copied.push(english.slice(own[index]!.start, own[end - 1]!.end));
    }
  }

  return copied;
}

/** A number's digits alone: English 17,000 and Turkish 17.000 agree. */
const digits = (text: string) =>
  [...text.matchAll(NUMBER)]
    .map(([number]) => number.replace(/[.,]/gu, ""))
    .sort();

/** Paragraphs whose Turkish does not give the same numbers as the English. */
export function numbersThatDiffer(
  paragraphs: ReadonlyArray<{ english: string; turkish: string }>,
) {
  return paragraphs.flatMap(({ english, turkish }, index) => {
    const inEnglish = digits(english).join(", ");
    const inTurkish = digits(turkish).join(", ");

    return inEnglish === inTurkish
      ? []
      : [
          `¶${index + 1}: English has ${inEnglish || "none"}, Turkish has ${inTurkish || "none"}`,
        ];
  });
}

export type FactCheck = ReturnType<typeof checkFacts>;

export function checkFacts(
  article: {
    title: string;
    shortSummary: string;
    paragraphs: ReadonlyArray<{ english: string; turkish: string }>;
  },
  story: string,
) {
  const texts = article.paragraphs.map(({ english }) => english);
  // A title capitalizes ordinary words, so only its numbers are checked.
  const everything = [article.title, article.shortSummary, ...texts].join(
    "\n\n",
  );

  return {
    numbers: numbersNotInStory(everything, story),
    names: [
      ...new Set(
        [article.shortSummary, ...texts].flatMap((text) =>
          namesNotInStory(text, story),
        ),
      ),
    ],
    copied: texts.flatMap((text) => copiedRuns(text, story)),
    turkish: numbersThatDiffer(article.paragraphs),
  };
}
