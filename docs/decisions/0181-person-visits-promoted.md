# 0181. Doctor and other visits are switched on: Add a visit from a person's page, private until Show

- **Status:** Accepted (the sentence that Go back by reminds no one is superseded by 0350)
- **Date:** 2026-12-10
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
A household can write down that someone saw a doctor, dentist or other clinician: who
went, the day, the kind of visit, who they saw, why in a few words, an optional **Go back
by** date and private notes. A person's page has an **Add a visit** button that opens the
form with that person already chosen. Visits are health information, so they stay closed:
a person's page and timeline say only how many visits a day until someone presses
**Show**, and the list never goes to a helper, Home, a printed sheet or the ordinary
export. **Go back by** is only a date saved with the visit. It does not remind anyone, and
a later visit never closes it.

## What we chose
- **A new module, `modules/person_visits/`**, built on Lane B's draft
  (`workbench/drafts/person_visits/`, left for the lead to remove). One list, Visits,
  linked to People twice: the person who went (kept safe from deletion while visits
  exist) and an optional person seen (cleared if that person is deleted). Version 1.0.0.
- **Health and private, by the shipped rules.** `private = true` and `health = true`
  (decisions 0120, 0121, 0145), the same as Medicine doses: unanswered, the list stays on
  this computer until the household answers "Share them or keep them here?"; sharing it
  asks "Start sharing these private things?" first. Closed until Show on the list, the
  visit's page, the person's page and timeline (one line a day saying how many, the kind
  after Show, never the reason or notes), the browser title and every sheet. Helpers get
  no access and cannot suggest visits. The ordinary export names the list as left out.
- **Add a visit from a person's page (a small general rule, DESIGN.md 5.14).** Until now a
  private list was never offered an Add button on another record's page ("private history is
  added from its own panel", 0120). A private list that has a timeline, no daily panel and
  an `add_button` in its labels is now offered one on the page its timeline `per` points
  at. The button opens `/t/<list>/new?<column>=<id>`, the same address pet treatments and
  vehicle services use, so the person is chosen and Save comes back to their page. The
  address holds a list name and a number, never a private word. Only the `per` link
  (who went) gets a button, not the "who they saw" link. A clinician is also a person in
  People, so their page offers Add a visit as well; that visit is for them, as it would be
  for any person.
- **Go back by creates no reminder (Project decision).** The column is a plain date. Its
  help says "it does not remind you". Nothing reads it for Home, Needs attention, Things to
  do or calendars, and a later visit changes nothing about an earlier one.
- **Sync stage 1: a record whose required reason stays here still travels whole.** The
  change log already lists a value kept on this computer by name only (`withheld`). With
  `reason` kept here (its own choice, or "Shared, but not the private details", which also
  keeps notes), a visit's create line carries person, day, kind, who they saw and Go back
  by, and names `reason` under `withheld`; the snapshot does the same. Every required
  field is therefore either in the line or named as kept, never silently missing, and no
  private word leaves. Money's required private amount already works this way. `reason`
  stays required (a visit with no reason is not a useful record) instead of being made
  optional just for this case. Tests lock the shape in; the receiving side does not exist
  yet (see the questions).
- **No fraud-grade details (0141).** There is no field for an ID, health card, insurance
  or card number; the help says keep results and numbers with the clinic's own letters. The
  shipped guard refuses full numbers pasted into free text but cannot spot every medical
  result, and the help does not promise it can.
- **Example households:** the Garcia household has two ordinary visits for Rosa, one with a
  Go back by date. The invented modules line has no duplicates.
- An outline icon (calendar page with a cross), the module's INDEX rows (merged into the
  People glob rows because both indexes are at their 25-line limit), tests, and a 320px
  browser check step for Add a visit.
- **Sheets:** none. Visits are private, so a printed sheet would have to leave out
  everything useful, and the private-table rule keeps them off every other module's sheet.

## Why we chose it
- The same private health pattern as Medicine doses means one set of rules to keep right.
- Reusing the existing `?column=id` address means no new route and no new form.
- Naming a kept-here field rather than dropping it tells a receiving computer what is
  missing and why.

## What else we considered
- **A daily panel on the person's page, as doses have.** Visits are not a repeating log
  needing totals, a calendar or bars, so the panel's words would not fit.
- **Offering the button for every private list.** Some private lists are entered only
  from their own panel on purpose; the rule needs an explicit timeline, no daily panel and
  an `add_button`.
- **Making `reason` optional.** It would remove the receiving-side question but weaken the
  record for everyone, to cover one sharing choice.
- **A private reminder for Go back by.** Not wanted until User 1 decides; see below.

## What this costs us (the downsides)
- The receiving computer is not built. Whether it accepts a record whose required field is
  listed as withheld is a rule that stage 2 must keep. If it is not kept, such visits
  would be held back.
- A person's page also shows an Add a visit button for people who are not patients, such
  as a clinic listed in People.
- The kind of visit is shown after Show on the timeline, and a person's name is in the
  timeline page title (as for doses); that a visit exists is not hidden from the page.
- The help cannot stop someone typing a test result into the reason or notes.

## How hard it is to undo
Easy. Switch the module off in Settings (records are kept) or remove the folder. The small
general rule is one condition in `pages.py`, and nothing else uses it.

## Questions for User 1
- Should Go back by ever remind anyone? If so, how: a private line on Needs attention a
  few days before, quiet when the date has passed, with a dismiss that is remembered? A
  later visit would still not close it unless a person did. Today it is a saved date only.
- When a visit's reason is kept on one computer and the list is shared, should the other
  computers show the visit as "Reason kept on another computer", or not show it at all?
- Should a clinic or doctor listed in People get its own page showing the visits where they
  were seen, or stay a name on the visit?
- Do you want the list shared with other computers by default for a household, or always
  asked first? Today it asks first, like every health list.

## We should revisit this if
- Households put results, numbers or long clinical notes in the reason or notes.
- People expect Go back by to remind them and are surprised that it does not.
