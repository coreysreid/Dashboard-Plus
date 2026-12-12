# 0200. Official source check: one list of every linked page, what is due for a re-check, and a link test run by hand

- **Status:** Accepted
- **Date:** 2026-12-12
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0025 (country packs: sourced, dated and link-first, with "a weekly check"), 0104 and 0108 (readiness
  questions and drills, each with its source), 0188 (seasonal checklists, national sources only), 0193 (country
  packs shipped; it says the weekly check was still not done).

## In plain words
Nothing changes on any page a household sees. For the people who look after the project there is now one tool,
`tools/check_sources.py`, that lists every official page the app links to (country packs, readiness questions and
drills, seasonal checklists, and the Stock catalogue's dated links), with the day each was checked and where it is
written, and says which are **due for a re-check**, oldest first. Run with `--online` on a computer that can reach
the internet, it also opens each page once and says whether it opened, moved or failed. It never changes a file:
a person reads each page and updates the date by hand.

## What we chose
1. **What counts as a source.** Every module and pack file that holds a link (`modules/*/*.toml`,
   `modules/*/*.csv`, `src/dashboard/packs/*.toml`) is read, so a new file with links is picked up without changing
   the tool. In TOML a source is any `{ url, checked }` table: a `source` or `*_source` key, a `sources` list (the
   drills) or a `[sources.name]` table (seasonal checklists). In the Stock catalogue a link is dated as
   `URL (checked 2026-11-16)` or `observed 2026-11-16: URL` / `checked 2026-11-17: URL`, the two ways it is already
   written. Today this finds 53 different links in 133 places.
2. **When a source is due.** Its review date if the file gives one (a pack's `review_by`, or a question's
   `review_every` months after its check date; the earlier wins), otherwise 90 days after its check date
   (`--max-age` changes this). The report groups places by link and lists due links oldest check first. Nothing
   is due today; the first fall due in mid February 2027, when the packs' own review date also passes.
3. **Malformed entries fail the build.** A source with no link, no check date, a date that is not a date, a link
   that is not `https://`, a bad `review_by`, or a link written anywhere in these files with no check date beside it
   makes the tool exit with 1. That is the only thing that does: a due date or a failed link never fails it.
   `tools/check_all.py` runs it offline ("Official sources are well formed"), so CI catches a malformed entry.
4. **`--online` is run by a person, never by CI.** It opens each link once (HEAD, then GET if HEAD fails), with a
   10-second timeout, a one-second pause between links, and a plain User-Agent that names the tool and nothing about
   anyone. Each line says OK, MOVED (with the new address) or FAILED (with the status or why). Without `--online`
   the tool makes no network connection at all; a test makes sure of it.
5. **Nothing is written.** The tool prints a report and changes no file, with or without `--online`; a test
   compares every file's bytes and modification time before and after.
6. **Index limit.** The decisions index reached its 200-line limit with 0194, so `tools/check_indexes.py` now
   allows it 300 lines (one row per decision is the point of that index; merging rows would hide decisions).

## Why we chose it
- 0025 promised a regular check of the sources and 0193 recorded that it was never built; links go stale quietly.
- One list across every file makes the re-check a single sitting rather than a search through four formats.
- Failing only on malformed entries keeps CI steady: networks and official sites are often slow or down, and a
  date passing is a reminder, not a fault in the code.

## What else we considered
- **Run the link test weekly in CI**, as 0025 said. Rejected: CI's network is unreliable and many government sites
  refuse automated requests, so the build would fail for reasons nobody can fix in the code.
- **Have the tool update check dates when a page opens.** Rejected: a page that opens may have changed what it says;
  only a person reading it can say the summary still holds.
- **Read the sources through the app's own loaders** (`core/country_packs.py`, the readiness and seasonal readers).
  Rejected: each reads only its own file, and the tool should also catch a link in a file no loader knows about.
- **Show "due for a re-check" to households for every source.** Left for User 1 (question 3); 0193 already does
  this for packs.

## What this costs us (the downsides)
- **This session's network cannot reach the source sites**, so `--online` has never been run against the real
  pages; it is tested only with a made-up fetcher. A person, or a machine with internet access, must run
  `python tools/check_sources.py --online`, and who does it and how often is User 1's call (question 1).
- A "MOVED" or "OK" answer only says the address answers. It does not say the page still says what we summarised.
- Some sites answer automated requests with 403 or a challenge page even when the page is fine, so a FAILED line
  needs a look in a browser before anything is changed.
- The 90-day default is a guess; packs and questions set their own dates, but the drills', seasonal and catalogue
  links do not.
- The Stock catalogue's links live in free text, so the tool depends on the two ways they are written today; a new
  way of writing one is reported as "a link with no check date" until the tool is taught it.
- The full report is long (every place is listed); it is meant to be read once per re-check, not every day.

## How hard it is to undo
Easy. Remove `tools/check_sources.py`, its line in `tools/check_all.py`, its test and its index rows. Nothing in the
app or the database uses it.

## We should revisit this if
- CI gains a reliable network and sites accept the check, so a scheduled run would be useful.
- FAILED lines turn out to be mostly sites refusing automated requests rather than broken links.
- Sources start being written in a new place or format the tool does not read.

## Open questions for User 1
1. **Who runs `--online`, and how often?** It cannot run from this session. You, a helper on a computer with
   internet access, or nobody until the packs' review date (16 February 2027)? Monthly, or before each review date?
2. **Is 90 days right** for sources with no review date of their own (drills, seasonal checklists, Stock catalogue),
   or should they follow the packs' rhythm, or each file carry its own review date?
3. **Should households see "Due for a re-check"** beside a readiness question or seasonal checklist whose source is
   due, as the country pack page already does (0193)?
4. **The Stock catalogue's shop links** (example pack sizes from retailers) are commercial pages that move often.
   Should they stay, be dropped, or be exempt from the re-check?
