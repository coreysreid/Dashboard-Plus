# 0193. Country packs shipped: national numbers, bodies and water, each sourced and dated, chosen by country

- **Status:** Accepted
- **Date:** 2026-12-11
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0025 (country packs: sourced, dated and link-first), 0046 (show the water basis), 0108 (Think it
  through drills and their emergency numbers), 0188 (national sources only); Lane B's drafts in
  `workbench/drafts/country-packs/` (`AU.toml`, `NZ.toml`, `UK.toml`, `US.toml`, `NOTES.md`, `ROUND2.csv`,
  `ROUND3.md`).

## In plain words
**Settings → Your country pack** (also linked from the emergency sheet, Have you thought about…? and Needs
attention) now shows, for Australia, New Zealand, the United Kingdom and the United States, the national emergency
numbers, the national bodies and the drinking water amount an official page gives. Each item is a link to that page
with the day it was checked, such as "911.gov, checked 11/16/26". The page ends with one question: "Have you
checked your local emergency authority's advice for your address and current conditions?" The fridge copy of the
emergency sheet now prints the country's number under its first line, with where it came from and when it was
checked. A country without a pack says "No country pack yet" and nothing is made up. When a pack passes its
review date the page and sheet say "Due for a re-check"; nothing else changes.

## What was already shipped of 0025, and what was missing
- Shipped: the readiness questions link the official page each was written from, with its check date (0104); the
  drills and the way-out sketch name a checked emergency number for Australia, the US and the UK from the readiness
  module's own list (0108); seasonal checklists use national sources only, chosen by country (0188); the home water
  card says what daily amount it assumes (0046).
- Missing: packs as data with a review date, a pack per country chosen by the household's country, the
  local-authority question, a calm "no pack" answer, the emergency sheet naming the number (it said only "call your
  local emergency number"), and the water amount with its source. Decision 0172 (A year in Money) has nothing to do
  with country packs beyond saying the program does not name a country's tax year; nothing of it changed here.
- Still not done: 0025's weekly link check. This program never goes on the internet, and this session could not
  reach the source sites either (see the downsides).

## What we chose
1. **Packs are data files** in `src/dashboard/packs/` (`schema = 1`): `country` (as Settings writes it),
   `review_by`, `local_question` and its `local_source`, `reuse`, then `[[number]]` (number, service, source),
   `[[body]]` (name, about, source) and an optional `[water]` (amount, unit `litres` or `US gallon`, about,
   source). Every source is `{ url = "https://...", checked = "2026-11-16" }`. `core/country_packs.py` reads and
   checks them once; a pack with any mistake is left out whole, so nothing half-checked is shown.
2. **National level only.** Every state, territory, nation-within-the-UK, region, city and their agencies in Lane
   B's drafts is dropped or made general: a state emergency service, a state fire service's water figure, the
   UK's local and nation-level bodies, and every hazard list. New Zealand's local Civil
   Defence group stays only as "Your local Civil Defence Emergency Management group", linked to the national list.
   A test holds a list of Australian states and territories with their short forms, emergency services and
   government sites, US states and counties, UK nations and councils, NZ regions and the larger cities, and checks
   none appears in the pack files or the code and page that show them. This keeps the project's rule against
   naming where a household lives.
3. **What each pack holds** (all Lane B's check dates, 16 or 17 November 2026; review by 16 February 2027):
   - **United States:** 911 (911.gov), FEMA (usa.gov), the National Weather Service (weather.gov), 1 US gallon a
     person a day for a three-day supply (cdc.gov), shown with "about 3.8 litres".
   - **United Kingdom:** 999 and 112 (gov.uk), the Cabinet Office COBR Directorate (gov.uk), 3 litres a person a
     day for three days (Be Ready).
   - **New Zealand:** 111 (police.govt.nz), the National Emergency Management Agency and the local group finder
     (civildefence.govt.nz), 3 litres a person a day (getready.govt.nz).
   - **Australia:** the National Emergency Management Agency (homeaffairs.gov.au) and the local question
     (disasterassist.gov.au). **No number and no water amount:** the only checked pages giving 000 are state
     government pages, and the only checked water figure is one state fire service's. The page says "Not in this
     pack yet" for both.
4. **Where the pack is used.**
   - The Think it through drills and the way-out sketch take the pack's first number; while a pack has none
     (Australia) they keep the readiness module's own checked number, as before (`drills.emergency`). New Zealand
     households now see 111 there instead of "your local emergency number".
   - A sheet may say `country_pack = true` (DESIGN 5.2). People's two emergency sheets do: they print "Emergency
     numbers: 999 (Emergency services), 112 (...)" with each source site and check date said once, falling back
     to the readiness module's checked number in the same way, or "No country pack yet for Canada. Call your local
     emergency number." The pack adds at most one short printed line, and the browser check prints the sheet on one
     A4 page (Australia, United Kingdom) and one Letter page (United States).
   - Needs attention adds one line under Days of cover: "Your country pack: 1 US gallon a person a day (about 3.8
     litres), a starting amount for a three-day supply of drinking water. cdc.gov, checked 11/16/26." **The
     program's own working (3 litres a person a day) does not change**: Lane B's notes say a pack must not silently
     override the household's water basis, and existing numbers must not move.
   - Settings (beside Country) and Have you thought about…? link to the pack page.
5. **Link-first, plain words.** Each item's link text is the site's name (911.gov), or the body's name for a body,
   with "checked" and the date in the household's own date order. Summaries are our own short words; no guidance is
   copied. The page says Dashboard Plus is not an authority and that nothing in it says what applies at the
   household's address. No hazard is listed anywhere, so nothing implies a hazard applies to the household.
6. **Review date.** A pack's "checked" date is the oldest check in it. After `review_by` the page, sheet and water
   line say "Due for a re-check" and that the links still go to the official pages, which have the current advice.
   No alarm words, and nothing is hidden or switched off.

## Why we chose it
- 0025 was accepted but most of it had not shipped; the drafts were ready and the de-identification rule is met by
  keeping only national content.
- The fridge sheet is where a number matters most, and it named none.
- Keeping the drills' own list as the fallback means no household loses a number it sees today.

## What else we considered
- **Keep Lane B's state sources** (a state page for 000, a state fire service's water figure). Rejected: they name
  a state and the project must not point at where any household lives; 0188 made the same call.
- **Cite a national page for 000 that nobody has checked.** Rejected: 0025 says every fact names a checked source,
  and this session cannot reach the sites to check a new one.
- **Use the pack's water amount in the days-of-water working.** Rejected for now: it would change existing
  households' numbers without asking (see question 2).
- **Region-level packs** from `ROUND2.csv` and `ROUND3.md`. Rejected: they need the household's region, which the
  de-identification rule keeps out of shipped content; the local-authority question points there instead.
- **Hazard topics** from the drafts. Left out: a national topic list beside a household's records reads as "this
  applies to you", which 0025 and Lane B's notes both warn against.

## What this costs us (the downsides)
- **The check dates are Lane B's, not new.** The source sites could not be reached from this session, so nothing
  was re-checked for this release; a page may have moved since 16 November 2026. The review date (16 February
  2027) will say so on the page.
- Australia's pack is thin: no number and no water amount until a national page is checked. Its emergency sheet and
  drills still show 000 from the readiness module's list, whose source is a state fire service page (0108).
- No weekly link check: a broken link only shows when pressed.
- Two places hold emergency numbers (the packs and the readiness module's list) until question 1 is answered.
- One more page, one more sheet setting.

## How hard it is to undo
Easy. Remove `src/dashboard/packs/`, `core/country_packs.py`, `web/country_pack_pages.py`, `country_pack.html`, the
`country_pack` sheet setting and the few template lines; `drills.emergency` goes back to the module's list. Nothing
is stored in the database.

## We should revisit this if
- Someone re-checks the sources, or a page moves (update the dates and review date).
- A national Australian page for 000 or a drinking water amount is checked.
- Households want the days-of-water working to follow their country's amount.

## Open questions for User 1
1. **Australia's 000:** may we add it to the pack once someone checks a national page (for example the Australian
   Government's Triple Zero page), and then drop the readiness module's state-sourced copy?
2. **Water:** should a US household's days of water be worked out with the pack's 1 US gallon (about 3.8 litres)
   rather than 3 litres, and should a household be able to choose its own daily amount? Today only the line on
   Needs attention shows the pack's figure.
3. **Re-checks:** who re-checks the packs by 16 February 2027, and should the program show the review date itself
   to households, or only "Due for a re-check" once it passes?
4. **More countries:** should Canada, Ireland and South Africa get packs once national sources are checked?
5. **Hazards:** should a pack ever list national hazard topics (for example "flood", linked to a national page),
   or stay with numbers, bodies and water only?
