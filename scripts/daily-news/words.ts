import { readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";

import * as prettier from "prettier";
import ts from "typescript";

import type { EditorialSense } from "../../prisma/editorial-dictionary";
import type { WrittenArticle } from "../../prisma/written-articles";
import { sentenceSpanAt } from "../../src/lib/text/segment";
import { normalizeWord, tokenize } from "../../src/lib/text/tokenize";

// The dictionary work a new article needs (docs/editorial/daily-news.md):
// which of its words have no entry or need a meaning chosen, and adding
// entries to prisma/editorial/dictionary without breaking earlier articles.

type Choices = Readonly<
  Record<number, Readonly<Record<string, readonly string[]>>>
>;
type Paragraphs = ReadonlyArray<{ english: string }>;

const formsOf = (sense: EditorialSense) =>
  sense.forms ?? [normalizeWord(sense.lemma)];

/** An entry's id, or its lemma and part of speech, such as "plan (verb)". */
const shortName = (sense: EditorialSense) =>
  sense.id ?? `${sense.lemma} (${sense.pos})`;

/** The same with its spellings: "old (adjective): older". */
const fullName = (sense: EditorialSense) =>
  `${shortName(sense)}: ${formsOf(sense).join("/")}`;

/** How a changes file names an existing entry: the short name if one has it. */
const nameOf = (
  sense: EditorialSense,
  dictionary: readonly EditorialSense[],
) =>
  dictionary.filter((other) => shortName(other) === shortName(sense)).length > 1
    ? fullName(sense)
    : shortName(sense);

const sensesOf = (dictionary: readonly EditorialSense[], form: string) =>
  dictionary.filter((sense) => formsOf(sense).includes(form));

/** Every word of the paragraphs, with its place and its sentence. */
function* occurrences(paragraphs: Paragraphs) {
  for (const [index, { english }] of paragraphs.entries()) {
    const counted = new Map<string, number>();

    for (const token of tokenize(english)) {
      if (token.kind === "word") {
        const form = normalizeWord(token.text);
        const occurrence = counted.get(form) ?? 0;
        const span = sentenceSpanAt(english, token.start);

        counted.set(form, occurrence + 1);
        yield {
          form,
          text: token.text,
          paragraph: index + 1,
          occurrence,
          sentence: span ? english.slice(span.start, span.end) : english,
        };
      }
    }
  }
}

/** Entries whose spelling suggests that `form` is another form of them. */
function similarEntries(dictionary: readonly EditorialSense[], form: string) {
  return dictionary.filter((sense) => {
    const stem = normalizeWord(sense.lemma).replace(/[ey]$/u, "");
    return stem.length >= 3 && form.startsWith(stem);
  });
}

/** What is left to do for an article's words, and the entries it uses. */
export function wordSheet(
  article: { paragraphs: Paragraphs; senseChoices?: Choices },
  dictionary: readonly EditorialSense[],
) {
  const missing = new Map<
    string,
    { form: string; paragraph: number; sentence: string; similar: string[] }
  >();
  const choices: Array<{
    form: string;
    paragraph: number;
    occurrence: number;
    sentence: string;
    chosen: string | null;
    options: EditorialSense[];
  }> = [];
  const used = new Map<EditorialSense, Set<string>>();

  for (const word of occurrences(article.paragraphs)) {
    const { form, paragraph, occurrence, sentence } = word;
    const options = sensesOf(dictionary, form);

    if (options.length === 0) {
      if (!missing.has(form)) {
        missing.set(form, {
          form,
          paragraph,
          sentence,
          similar: similarEntries(dictionary, form).map((sense) =>
            nameOf(sense, dictionary),
          ),
        });
      }
    } else if (options.length === 1) {
      const [sense] = options as [EditorialSense];
      used.set(sense, (used.get(sense) ?? new Set()).add(form));
    } else {
      const chosen = article.senseChoices?.[paragraph]?.[form]?.[occurrence];
      choices.push({
        form,
        paragraph,
        occurrence,
        sentence,
        chosen: options.some(({ id }) => id === chosen) ? chosen! : null,
        options,
      });
    }
  }

  return { missing: [...missing.values()], choices, used };
}

/** A changes file: what `pnpm news add-words` puts into the dictionary. */
export type WordChanges = {
  /** New entries, in any order. */
  entries?: EditorialSense[];
  /** New spellings of existing entries, by name: { "plan (verb)": ["planned"] }. */
  forms?: Record<string, string[]>;
  /** Ids for existing entries whose spelling gets a second meaning. */
  ids?: Record<string, string>;
};

export class WordChangesError extends Error {
  constructor(readonly problems: readonly string[]) {
    super(`The words were not added:\n- ${problems.join("\n- ")}`);
    this.name = "WordChangesError";
  }
}

/**
 * The dictionary with `changes` made, and the spellings that had one meaning
 * and now have several, each with the id of the meaning it had.
 */
export function changeDictionary(
  dictionary: readonly EditorialSense[],
  { entries = [], forms = {}, ids = {} }: WordChanges,
) {
  const problems: string[] = [];
  const named = (name: string) => {
    const matches = dictionary.filter(
      (sense) => shortName(sense) === name || fullName(sense) === name,
    );

    if (matches.length === 0) {
      problems.push(
        `No entry is named "${name}"; name one by its id, or as "plan (verb)"`,
      );
    } else if (matches.length > 1) {
      problems.push(
        `"${name}" names ${matches.length} entries; choose ${matches.map((sense) => `"${fullName(sense)}"`).join(" or ")}`,
      );
    }
    return matches.length === 1 ? matches[0] : undefined;
  };
  const changed = new Map<EditorialSense, EditorialSense>();
  const change = (sense: EditorialSense, fields: Partial<EditorialSense>) =>
    changed.set(sense, { ...(changed.get(sense) ?? sense), ...fields });

  for (const [name, added] of Object.entries(forms)) {
    const sense = named(name);
    if (sense) {
      change(sense, { forms: [...new Set([...formsOf(sense), ...added])] });
    }
  }
  for (const [name, id] of Object.entries(ids)) {
    const sense = named(name);
    if (sense?.id) {
      problems.push(`"${name}" already has an id`);
    } else if (sense) {
      change(sense, { id });
    }
  }

  const existing = dictionary.map((sense) => changed.get(sense) ?? sense);
  const next = [...existing];

  for (const entry of entries) {
    const after = next.findIndex(
      ({ lemma }) => lemma.localeCompare(entry.lemma, "en") > 0,
    );
    next.splice(after === -1 ? next.length : after, 0, entry);
  }

  const split = new Map<string, string>();

  for (const form of new Set(next.flatMap(formsOf))) {
    const before = sensesOf(dictionary, form);
    const now = sensesOf(next, form);

    if (now.length > 1) {
      for (const sense of now.filter(({ id }) => !id)) {
        problems.push(
          `"${form}" now has ${now.length} meanings, so "${nameOf(sense, next)}" needs an id${existing.includes(sense) ? ' under "ids"' : ""}`,
        );
      }
      if (before.length === 1) {
        const kept = changed.get(before[0]!) ?? before[0]!;
        split.set(form, kept.id ?? "");
      }
    }
  }

  if (problems.length > 0) {
    throw new WordChangesError(problems);
  }

  return { dictionary: next, split };
}

/**
 * An earlier article's choices once the spellings in `split` have several
 * meanings: each of its occurrences keeps the meaning it had. Null when the
 * article uses none of them.
 */
export function keepMeanings(
  paragraphs: Paragraphs,
  choices: Choices,
  split: ReadonlyMap<string, string>,
): Choices | null {
  const next: Record<number, Record<string, string[]>> = {};

  for (const { form, paragraph } of occurrences(paragraphs)) {
    const id = split.get(form);
    if (id !== undefined) {
      ((next[paragraph] ??= {})[form] ??= []).push(id);
    }
  }

  if (Object.keys(next).length === 0) {
    return null;
  }

  return Object.fromEntries(
    paragraphs.flatMap((_, index) => {
      const order = index + 1;
      const all = { ...choices[order], ...next[order] };
      return Object.keys(all).length > 0 ? [[order, all]] : [];
    }),
  );
}

type Property = ts.PropertyAssignment & { initializer: ts.Expression };

function properties(object: ts.ObjectLiteralExpression) {
  return object.properties.filter(
    (property): property is Property =>
      ts.isPropertyAssignment(property) &&
      (ts.isIdentifier(property.name) ||
        ts.isStringLiteral(property.name) ||
        ts.isNumericLiteral(property.name)),
  );
}

const keyOf = (property: Property) =>
  (property.name as ts.Identifier | ts.StringLiteral | ts.NumericLiteral).text;

function objectLiterals(source: ts.SourceFile) {
  const found: ts.ObjectLiteralExpression[] = [];
  const visit = (node: ts.Node) => {
    if (ts.isObjectLiteralExpression(node)) {
      found.push(node);
    }
    ts.forEachChild(node, visit);
  };

  visit(source);
  return found;
}

/**
 * `code` with the sense choices under the key `owner` replaced: an article's
 * slug in the demo articles' choices, or "senseChoices" in a written
 * article's own file, where the key is added when it is missing. Paragraphs
 * whose choices stay the same keep their text, so a diff shows only the new
 * ones.
 */
export function replaceChoices(
  code: string,
  owner: string,
  before: Choices,
  after: Choices,
) {
  const source = ts.createSourceFile(
    "choices.ts",
    code,
    ts.ScriptTarget.Latest,
    true,
  );
  const owners = objectLiterals(source)
    .flatMap(properties)
    .filter((property) => keyOf(property) === owner);
  const [property] = owners;
  const old = new Map(
    property && ts.isObjectLiteralExpression(property.initializer)
      ? properties(property.initializer).map((paragraph) => [
          Number(keyOf(paragraph)),
          paragraph.getText(source),
        ])
      : [],
  );
  const text = `{\n${Object.entries(after)
    .map(([order, choices]) =>
      JSON.stringify(before[Number(order)]) === JSON.stringify(choices) &&
      old.has(Number(order))
        ? old.get(Number(order))
        : `${order}: { ${Object.entries(choices)
            .map(
              ([form, ids]) =>
                `${JSON.stringify(form)}: ${JSON.stringify(ids)}`,
            )
            .join(", ")} }`,
    )
    .join(",\n")},\n}`;

  if (owners.length > 1) {
    throw new Error(`"${owner}" appears ${owners.length} times.`);
  }
  if (property) {
    return (
      code.slice(0, property.initializer.getStart(source)) +
      text +
      code.slice(property.initializer.getEnd())
    );
  }

  const keyVocabulary = objectLiterals(source)
    .flatMap(properties)
    .find((candidate) => keyOf(candidate) === "keyVocabulary");

  if (!keyVocabulary) {
    throw new Error(
      `There is no "${owner}" and no "keyVocabulary" to add it to.`,
    );
  }

  const at = keyVocabulary.getStart(source);
  return `${code.slice(0, at)}${owner}: ${text},\n${code.slice(at)}`;
}

/** The dictionary's files, by the first letters of the entries they hold. */
export const DICTIONARY_FILES = [
  { file: "words-a-c.ts", name: "WORDS_A_C", upTo: "c" },
  { file: "words-d-g.ts", name: "WORDS_D_G", upTo: "g" },
  { file: "words-h-o.ts", name: "WORDS_H_O", upTo: "o" },
  { file: "words-p-s.ts", name: "WORDS_P_S", upTo: "s" },
  { file: "words-t-z.ts", name: "WORDS_T_Z", upTo: "z" },
] as const;

const initial = ({ lemma }: EditorialSense) =>
  normalizeWord(lemma).normalize("NFKD").charAt(0);

/** An entry's fields in the order every entry of the files has them. */
const inOrder = ({
  id,
  lemma,
  forms,
  pos,
  ipa,
  tr,
  en,
  example,
}: EditorialSense) => ({
  id,
  lemma,
  forms,
  pos,
  ipa,
  tr,
  en,
  example,
});

/** The code of the dictionary's files, holding exactly `dictionary`. */
export async function dictionaryCode(dictionary: readonly EditorialSense[]) {
  let from = "";

  return Promise.all(
    DICTIONARY_FILES.map(async ({ file, name, upTo }) => {
      const after = from;
      from = upTo;
      const entries = dictionary.filter(
        (sense) => initial(sense) > after && initial(sense) <= upTo,
      );

      return {
        file,
        entries: entries.length,
        code: await format(
          `import type { EditorialSense } from "../../editorial-dictionary";\n\nexport const ${name}: EditorialSense[] = ${JSON.stringify(entries.map(inOrder), null, 2)};\n`,
        ),
      };
    }),
  );
}

async function format(code: string) {
  const config = await prettier.resolveConfig(fileURLToPath(import.meta.url));
  return prettier.format(code, { ...config, parser: "typescript" });
}

const PRISMA = new URL("../../prisma/", import.meta.url);

/**
 * Adds `changes` to the dictionary for the article `slug`, keeping every
 * other article's meanings, and writes only the files that change.
 */
export async function addWords(
  slug: string,
  changes: WordChanges,
  data: {
    dictionary: readonly EditorialSense[];
    writtenArticles: readonly WrittenArticle[];
    demoArticles: ReadonlyArray<{ slug: string; paragraphs: Paragraphs }>;
    demoChoices: Readonly<Record<string, Choices>>;
  },
) {
  const { dictionary, split } = changeDictionary(data.dictionary, changes);
  const written = new Set<string>();
  const update = async (path: string, change: (code: string) => string) => {
    const url = new URL(path, PRISMA);
    const code = await readFile(url, "utf8");
    const next = await format(change(code));

    if (next !== code) {
      await writeFile(url, next);
      written.add(`prisma/${path}`);
    }
  };
  const files = await dictionaryCode(dictionary);
  const filed = files.reduce((total, { entries }) => total + entries, 0);

  if (filed !== dictionary.length) {
    throw new Error(
      `${dictionary.length - filed} entries begin with no letter from a to z.`,
    );
  }

  for (const { file, code } of files) {
    await update(`editorial/dictionary/${file}`, () => code);
  }
  for (const article of data.demoArticles) {
    const before = data.demoChoices[article.slug] ?? {};
    const after = keepMeanings(article.paragraphs, before, split);

    if (after) {
      await update("fixtures/sense-choices.ts", (code) =>
        replaceChoices(code, article.slug, before, after),
      );
    }
  }
  for (const article of data.writtenArticles) {
    const before = article.senseChoices ?? {};
    const after =
      article.slug === slug
        ? null
        : keepMeanings(article.paragraphs, before, split);

    if (after) {
      await update(`editorial/articles/${article.slug}.ts`, (code) =>
        replaceChoices(code, "senseChoices", before, after),
      );
    }
  }

  return {
    added: changes.entries?.length ?? 0,
    split,
    written: [...written],
  };
}
