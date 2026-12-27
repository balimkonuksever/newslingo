# Pre-launch security review — 2026-11-01

The review `IMPLEMENTATION_PLAN.md` §15 asks for before the repository becomes public and the site goes live on GitHub Pages (M9). Done by Claude in a Claude Code session on 2026-11-01, at `main` commit `8182e81` (`e70c89a` before the history was rewritten on 2026-11-08).

## 1. Secrets and personal data in the history

**Method.** A one-off script read every blob reachable from every local branch and from the heads of all 27 pull requests, fetched from GitHub (76 commits, 631 distinct versions of text files, 1 binary file), all 76 commit messages, and the title and body of every pull request. The repository has no issues, issue or review comments, or releases. Its two Actions artifacts are built static sites, uploaded by the Pages workflow. Patterns searched for:

- secrets: Anthropic, OpenAI-style, GitHub, AWS, Google, Slack, Stripe and npm keys and tokens; private key blocks; JWTs; URLs with a password; secret-like assignments (`secret`, `password`, `token`, `api_key`); `BETTER_AUTH_SECRET=` and API key settings with a value;
- personal data: email addresses, IPv4 addresses, home-directory paths, phone numbers, family words, the owner's name;
- file names: `.env*`, `*.pem`, `*.key`, SSH keys, `.npmrc`, `settings.local.json`, credentials files, and the agent loaders `AGENTS.md` and `CLAUDE.md`.

**Findings.**

- No secret. The only matches are test values (for example `integration-tests-only-secret-…`), the development-only auth secret in `src/lib/env.ts`, which production refuses, and development or build-only database passwords for local and throwaway containers (`compose.yaml`, `.env.example`, the workflows).
- No `.env` file was ever committed. `.env.example` holds no secret, and `.npmrc` only `engine-strict=true`.
- `AGENTS.md` and `CLAUDE.md` were committed once, in the scaffold commit of 2026-08-30, as create-next-app's boilerplate, and removed on 2026-09-25 when the loaders moved to the agent-config repository. They never held a local path or anything personal.
- No personal data in any file, commit message or pull request, beyond the GitHub account name, which the repository's address shows anyway. Emails in files are test addresses on `example.test` and `db.example.com`, plus Anthropic's no-reply address in commit trailers. IP addresses are loopback, documentation ranges (RFC 5737) or test values. The one binary file is Next.js's default favicon.
- **Open, for the owner:** every commit records the author's personal email address, including GitHub's merge commits. Making the repository public publishes it. The choices are to accept it, or to use GitHub's no-reply address for future commits, with "Keep my email addresses private" and "Block command line pushes that expose my email" in GitHub's email settings. Changing past commits would break their signatures and need a force-push, so it is not proposed. **Resolved on 2026-11-08:** the owner chose to publish the code as a new public repository whose history was rewritten so that every commit carries GitHub's no-reply address. The files are unchanged and the rewritten commits are unsigned; the original repository stays private as `balimkonuksever/newslingo-archive` (decision log, 2026-11-08).

## 2. What the static build contains

`scripts/site-security.ts` now checks the built site at the end of every `pnpm site:build`, so CI checks every pull request and the Pages workflow checks every deployment. A failed check fails the build, and nothing is deployed. It refuses:

- any article but the written ones marked published that has a page, a word file or a search entry, and any marked article that lacks one;
- the admin, sign-in or the dictionary endpoint, source maps and environment files;
- any file that mentions a demo article or a draft (by slug, the demo source's name or the demo domain), a database setting or address, a secret's setting or a private key;
- any page that does not start its `<head>` with its content security policy.

The site build sets no secret: only the site's address and a throwaway database. The first checked build, on 2026-11-01, had 23 pages and nothing to report.

## 3. Content security policy and referrer policy

GitHub Pages cannot send response headers, so each page carries its policy in a `<meta>` tag, first in its `<head>`:

```text
default-src 'none'; script-src 'self' 'sha256-…' …; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'self'
```

Next.js writes each page's React payload into inline scripts. A nonce needs a server to make a new one per request, so the policy lists the page's own inline scripts by their SHA-256 hashes, computed after the build. A script injected into a page has another hash and does not run. The site has no inline styles, frames, plugins or workers, and loads nothing from other origins. A `<meta>` tag cannot carry `frame-ancestors` or reporting, so clickjacking protection waits for a host that sends headers; the reader has no action worth clickjacking. The local server, which only the owner uses, has no policy.

The referrer policy is `same-origin`, so other sites never learn which article a reader came from; links to sources also carry `noreferrer`. `no-referrer` would blank the Origin header of the local admin's form posts, which Next.js checks before running a server action.

Checked in Chrome on 2026-11-01 against the static build served by `pnpm site:serve`: the homepage, a client-side move to an article, a word card on desktop and the bottom sheet at phone width, the translation switch, a search with its index, a direct article load and the not-found page all ran with no policy violation. An inline script, an inline style and an image from another origin, injected by hand, were all blocked.

## 4. Input validation and raw HTML

- Routes: the static site holds only the parameters listed at build time, and GitHub Pages answers anything else with the not-found page. The local server looks slugs up as query parameters and answers not found.
- Homepage filters keep only known categories, levels and lengths and real calendar days; the search query is its first `q`, with spaces collapsed, cut at 100 characters and 10 words.
- All article text is plain text rendered through React, which escapes it. No source HTML enters the site while ingestion (M6) is on hold. The only raw HTML a page writes is its JSON-LD, with `<` escaped.
- External links open with `noopener noreferrer`.

## 5. Error pages and logs

The route error page shows only the error's reference, and production server errors reach the browser without their message. The global error page shows nothing about the error. The static site has no server, so it writes no logs.

## 6. Dependencies

`pnpm audit` on 2026-11-01 found 57 advisories (3 critical, 20 high). Next.js went from 16.3.3 to 16.3.8 and zod from 4.5.2 to 4.6.7, which left 48 (2 critical, 18 high). None of them reaches the static site, whose only third-party code in the browser is React and Next.js's client runtime:

- Next.js 16.3.8: two critical advisories and one high one, fixed only in 16.4.1. They concern the image optimization API and `use cache`, which the project does not use (the site build is a static export, and `sharp` is not even built), and Server Actions, which only the local admin runs. **Resolved on 2026-11-25:** Next.js 16.4.6 fixes them and the medium advisories published since (decision log, 2026-11-25).
- Prisma's command-line tooling (`deepmerge-ts`, `mysql2`, `fast-uri`), pinned with Prisma by ADR-001. It runs only during builds and on the owner's computer, and `mysql2` is never used. **Partly resolved on 2026-11-25:** `fast-uri` was updated; the rest remain (below).
- Test, lint and build tooling: `undici`, `vite` and `@vitest/mocker` through Vitest and jsdom, `brace-expansion` and `minimatch` through ESLint, and `source-map-js` through the CSS and React tooling. **Resolved on 2026-11-25** (below).

Follow-ups: Next.js 16.4 in its own change, re-checking Next's agent-file writer as the loader rules require, and routine updates of the test and lint tooling. All three were done on 2026-11-25: the writer changed in 16.4, so `next.config.ts` switches it off, and the tooling updates follow (decision log).

**Tooling updates, 2026-11-25.** With Next.js 16.4.6, `pnpm audit` listed 45 advisories (17 high, none critical), none of them in Next.js. Updating the tooling within the ranges already declared left 4 (3 high), all in packages Prisma pins (below). What changed:

- Vitest 4.1.11 to 4.1.12, which brought `@vitest/mocker` 4.1.12, and jsdom 29.0.0 to 29.1.1, both within their ranges in `package.json`.
- Within the ranges of the packages that depend on them: `undici` 7.30.2, `vite` 8.3.8, `typescript-eslint` 8.74.0, whose parser moved to `minimatch` 11, `brace-expansion` 1.1.22 and 5.1.0, `source-map-js` 1.2.4, and `fast-uri` 3.1.9, which Prisma's command line reaches through `ajv`.
- No override was kept. `pnpm update` holds on to the version pnpm installed for a peer dependency, so `vite` moved through an override in `pnpm-workspace.yaml` (pnpm 11 reads overrides there, not from `package.json`), which was removed once the lockfile held 8.3.8.

**Updates, 2026-12-27.** GitHub had listed more advisories by then, two of them critical: `vite`'s, which the update above already fixes, and `cross-spawn`'s. On top of the update above, `pnpm audit` listed 13 (1 critical, 8 high). These changes left 5 (4 high), all in packages Prisma pins (below):

- `cross-spawn` 7.0.6 to 7.1.2, for one critical advisory and two high ones: on Windows, a crafted argument or command name can run other commands. ESLint and Prisma's command line use it, and this project runs on macOS and, in CI, on Linux.
- Better Auth 1.7.12 to 1.7.32, for one high advisory, fixed in 1.7.16: its phone number plugin stored numbers before anyone proved they own them. The admin signs in with a password and an authenticator app and does not use that plugin. The advisory came out weeks after its fix, so the exact pin moved to the latest 1.7 release, which `tests/integration/admin-auth.test.ts` confirms with Prisma 7.10.0 (ADR-003).
- `parse5` 8.0.1 to 8.1.1, for one high advisory: two stray surrogate characters crash the parser. Only jsdom uses it, in the unit tests.
- `semver` 6.3.1 to 6.3.2 and 7.8.5 to 7.8.6, for one medium advisory, and `minimatch` 11.0.9 to 11.0.27, for one low one. Lint and build tooling uses them, and so does `sharp`, Next.js's image library, which this project does not use.
- Again no override was kept: `semver` and `minimatch` moved through a temporary one, as `vite` did.

**Remaining on 2026-12-27:** five advisories in packages that Prisma 7.10.0 pins to exact versions. Only Prisma's command line uses them, in CI, in site builds and on the owner's computer:

- `mysql2` 3.15.3, two high advisories and one moderate: a malicious MySQL server can make it send the password in plain text, or exhaust its memory with compressed packets, and on a MySQL server set to `NO_BACKSLASH_ESCAPES` a value can break out of its query. Prisma Studio loads it only to open a MySQL database, and this project's database is PostgreSQL. Better Auth lists it as an optional peer and uses Prisma here.
- `deepmerge-ts` 7.1.5, one high advisory: merging two objects that refer to themselves exhausts the stack. Prisma merges the layers of the project's own `prisma.config.ts` with it.
- `effect` 3.20.0, one high advisory, published on 2026-11-19: decoding untrusted text with a `Schema.TemplateLiteral` of several string parts can block for seconds. `@prisma/config` checks the project's own configuration with Effect's `Schema` and uses no `Schema.TemplateLiteral`.

Overriding them would run Prisma's command line on versions its release does not pin, and `deepmerge-ts` 8 is a new major version. **Open, for the owner:** moving Prisma means amending ADR-001's exact pin, and neither newer release clears the list:

- Prisma 7.10.1, published on 2026-10-15, pins `mysql2` 3.24.4 and `deepmerge-ts` 8.0.2, which fix three of the five. It still pins `effect` 3.20.0, and the `NO_BACKSLASH_ESCAPES` advisory covers its `mysql2` too.
- Prisma 8.0.1, published on 2026-12-22, has none of the five, but brings in `tar` 7.5.24 with 22 advisories of its own (21 high). It is a new major version and needs Node.js 24.11, above this project's 24.7.0.

**Also open, for the owner:** `ml/requirements.txt` pins `transformers` 5.22.2 and `filelock` 4.2.10, the versions behind the committed classifier results, and GitHub lists advisories for both. The one for `transformers`, high and fixed in 5.25.0, concerns its `serve` command, which the project never runs. The 30 for `filelock`, 5 medium and 25 low, all fixed by 4.3.0, concern file locks shared between programs or users on one computer. Nothing in `ml/` runs in CI or on the site, and updating the two means checking that the results still hold.

Major versions were left for their own changes: ESLint 10, Vitest 5 and jsdom 31. npm marks every ESLint 9 release as no longer supported.

## 7. GitHub, once the repository is public

- The workflows use no secrets. Their token is read-only except in the deploy job, which can only write to Pages.
- Pull requests from forks run CI with a read-only token, and by default GitHub holds runs from first-time contributors until the owner approves them.
- Actions are pinned to major versions, from GitHub and from pnpm. Pinning them to commit hashes would guard against a moved tag, at the cost of updating them by hand.
- Confirm in the repository's settings that secret scanning, push protection and Dependabot alerts are on; GitHub offers them free for public repositories. Done on 2026-11-08: secret scanning and push protection were on by default, and Dependabot alerts were turned on.
