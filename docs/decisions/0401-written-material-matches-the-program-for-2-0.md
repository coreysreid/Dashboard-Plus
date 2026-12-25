# 0401. The written material matches the program for 2.0

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decided by:** User 1 ("Aim for a polished 2.0 release across all three platforms", 24 December 2026); Claude for how it is done (delegated)
- **Builds on:** 0386 (2.0 made ready), 0387 (the J2 note), 0388 (Help and What's new), 0373 (four planned modules), 0365 and 0385 (region layers), 0395 (the checklist), 0398

## In plain words
The pages a household and a reviewer read were written while 2.0 was still being built, so some said things that had since changed: the roadmap still listed finished work as planned, the release notes had no word on filters, Text size, or damaged-file messages, and a journey promised that use-by dates are "remembered from last time" when the program only shows the last date beside the box. They now say what the program does, no more and no less, and a test keeps links and version numbers from drifting.

## What we chose
- **Release notes** (`docs/releases/v2.0.0.md`): added filters, Text size, Help and What's new, accessibility, backups and restore, plain words for a damaged or full data file, the system-stop save, black-on-white printing and the plan kept apart from doses. "Not in 2.0" now names the four later modules (0373) and the state and council layers that wait on official pages. A short "What changed since the earlier drafts" paragraph, and a note that closing the black Windows window is not a *Save and exit*. The Linux download is "about 27 MB" (0395).
- **README top:** *What 2.0 includes* lists the 27 modules, accounts and sharing, sorting, filters and saved views, backups and restore, printing and sheets, and says what is not in 2.0. "No account" became "no online account", since a local password now exists.
- **Roadmap:** a "Where we are" section (done in 2.0, 2.1, 3.0 phones, the four later modules, region layers waiting on official sources, Apple signing); the M2, M3, M3a, M3b and M5 rows say what is built; hands-on checks point at the 2.0 checklist.
- **Journeys, J2:** reworded to what is built. The *Use by* box on Stock in says "Last time: …" with the date of that item's newest batch (0213), shown and not filled in. We did not make it fill itself in: a wrong date saved by habit is worse than typing one.
- **Modules guide, core page and docs index:** the modules that come with 2.0 are listed; the core page says 2.0 carries the promise; the index rows match.
- **Checklist:** adds Filter, Text size, Help and What's new, and restore with Undo to the hands-on list, and the machine checks since the dry run to Part A.
- **In the program:** What's new in 2.0 and its Help page now mention Text size, filters, Help, plain words for a damaged file, black-on-white printing and the four later modules; the Backups Help page says what is shown when a file is damaged or a backup fails. No behaviour changed.
- **A test** (`tests/test_docs_0401.py`): every relative link, image and heading link in `docs/*.md` and the README resolves; `docs/INDEX.md` and `docs/releases/INDEX.md` list every file; the package version, the release notes' download names, the README's and the release file name agree.

## Decisions taken for User 1 to review (2.1)

| Taken | Not taken |
|---|---|
| J2 says the last use-by date is shown beside the box. | Fill the box in from last time. |
| The README keeps "Status: beta" until real computers have been tried. | Calling 2.0 stable now. |
| Region layers and the four later modules are listed as waiting, with no dates. | Giving 2.1 or 3.0 dates. |
| EXAMPLES.md is left to the screenshot tool; its pictures show the old look until it is run. | Editing generated text by hand. |

## Why we chose it
- A household and a reviewer trust the words first. A claim of something not built costs more than an honest "not yet".
- Links and versions are the things that rot unnoticed; a test is cheaper than a read-through.

## What else we considered
- **Making J2 true.** It would change the form's behaviour, which this piece may not.
- **Rewriting DESIGN.md and WORKSTREAMS.md.** They are long histories of choices and a work log; checked for dead links and stale download names only.

## What this costs us (the downsides)
- The roadmap's M4 row is still very long.
- The test checks that links resolve, not that the words are true; the lists in the README and notes were checked by reading against the program and the decision records.

## How hard it is to undo
Easy: words and one test.

## We should revisit this if
- A release changes a download name, a heading someone links to, or what a module list says, and the test fails for a good reason.
