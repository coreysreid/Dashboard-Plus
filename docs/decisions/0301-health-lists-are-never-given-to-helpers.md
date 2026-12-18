# 0301. Health lists are never given to helpers

- **Status:** Accepted; decision 0305 adds a yes for each helper, off until the household ticks it, that gives that helper its parts' health lists (and a separate yes for access hints)
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1), confirmed by User 1 on 18 December 2026 with a rule for the whole project (below).
- **Builds on:** 0074 (a list not given answers like one that does not exist), 0082 and 0086 (helper keys), 0093 (key changes), 0120 (private lists), 0145 (health lists ask first), 0191 (a grant that could touch health needs User 1)
- **Acts on:** finding 3 of an independent review of the consent and access model (helper keys ignored `health = true`)

## In plain words
A helper you give Pets can still see your pets and log their weigh-ins, but it can no
longer read a pet's treatments, treatments given or vet visits. The same goes for every
health list: People's Important details, Food and weight notes, Medicine doses, Medicine
plans and doctor visits. No helper sees them, whatever parts you tick.

## What we chose
- `helpers.allowed_registry` leaves out every list whose module says `health = true`, as it already left out
  private lists and bank file layouts. Every helper route starts from it, so the one change covers them all:
  `/me`, `/guide` (and the starting message on Settings, Helpers), `/tables`, a list's records and one record,
  `/attention` (running low, use-by and due dates, supplies, worth filling in), new suggestions and suggested
  changes (`/proposals`), and links into a health list, which become links into a part not given.
- A health list answers exactly like a list that does not exist (decision 0074): the same 404 and the same words,
  for reading, for one record and for a suggestion or change, so a helper learns nothing, not even that one exists.
- Today the health lists are `people__important_info`, `pets__treatments`, `pets__given`, `pets__vet_visits`,
  `pet_feeding__compare_notes`, `medicine_doses__doses`, `medicine_plan__plans` and `person_visits__visits`. The
  last three were already private and refused; the first five were readable before this.
- Settings, Helpers drops a part whose every list is private or health from the parts a helper can be given
  (no part today is only health lists without also being private, so nothing on the page changes for that).
- **UI decision (Settings, Helpers, under "Which parts of your records?"):** one line, always shown, after
  "Nothing is ticked until you choose.":
  "Health lists are never given to helpers, whichever parts you tick: medical details, medicines, pet treatments,
  vet and doctor visits, and notes on why a weight changed."
  There is no setting, tick box or other way to give a helper a health list.
- **Words for helpers:** the guide's "NEVER FOR HELPERS" section gains: "Anything about health: medical details,
  treatments, appointments with a vet or doctor, and notes on why a weight changed. Health lists are never given to helpers,
  whichever parts the household ticks, so leave health out of every name, note and why, and tell the person to
  type it in themselves." It names no list, so it tells a helper nothing about what a household keeps (and it
  avoids the word "visits", which decision 0181's test keeps out of the guide). The
  connector's tool description and the published API description (`openapi-v1.json`, `/tables`) say the same.
- **Words for the household:** the Helpers help page lists health lists under "What helpers never see", and says a
  helper given Pets still sees pets and weigh-ins. README and DESIGN say it too.
- No example helper flow, guide or document told a helper to read or add a treatment, vet visit or medical detail,
  so nothing else needed rewording. The guide's worked examples (pet weigh-ins, feedings, odometer readings, a
  routine's times, Garden jobs) are untouched.

## Why we chose it
- Decision 0145 keeps exactly these lists off the household's own other computers until someone answers; a helper
  that may pass what it reads to an online service was getting them with no question at all.
- Decision 0191 says a grant that could touch health needs User 1. Ticking Pets to log weigh-ins handed over a pet's
  medical history without anyone choosing that.
- One check in the one place every route uses cannot be forgotten by a new route; a test walks every health list
  through every route and fails if a new route is added without being walked.

## What else we considered
- A separate "health" tick on each helper (the review's suggestion). Not built here: it gives helpers more reach.
  User 1's rule (below) makes it the next step, as a yes that is off until ticked.
- Hiding only the health columns and keeping the lists. Lost: a list's records still say what happened and when
  (a vet visit on a day, a medication record existing), which is itself health information.

## What this costs us (the downsides)
- A helper can no longer help with those lists at all: it cannot read a pet's treatment schedule, remind about a
  treatment due on Needs attention, or suggest a treatment given or a vet visit. The household types these itself.
- A helper given People no longer sees Important details of any kind, including access entries ("who to ask") and
  dietary notes, because the whole list is a health list.
- A helper's own earlier suggestions into those lists (made before this change) still show in its batches by list
  name and record number, which it already knew; nothing new is revealed.

## How hard it is to undo
Easy in code (one condition in `allowed_registry`), but undoing it gives helpers health records without a yes, which
User 1's rule rules out.

## User 1's answer
- **Decision (User 1), 18 December 2026: "Everything is consent based."** Asked whether helpers should be kept out of
  health lists for good, User 1 answered with a rule for the whole project: nothing is read or shared unless the
  household has said yes to it. So helpers stay out of health lists by default, as built here, and a yes for each
  helper, off until someone ticks it, comes next in its own decision record. Until then there is no way to give a
  helper a health list.
- **Home layout access hints.** Decision 0300 stops "who to ask, or where the code is kept" hints travelling to
  other computers, but a helper given Home layout can still read them (they are ordinary fields there). Under User
  1's rule these follow in the same next step: kept from helpers unless the household says yes.

## We should revisit this if
- A household asks a helper for help with treatments or vet visits and is surprised it cannot (the per-helper yes
  is the answer).
- A new list holds health details without saying `health = true` (then mark it; this rule follows the mark).
