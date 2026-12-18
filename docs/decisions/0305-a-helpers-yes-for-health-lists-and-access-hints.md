# 0305. A helper's own yes for health lists and access hints

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decided by:** User 1 for the rule ("Everything is consent based."); Claude for how it is built (delegated).
- **Builds on:** 0082, 0086, 0093 and 0191 (helper keys and what they may do), 0120 (private lists), 0141 (who to ask
  or where a code is kept), 0145 (health lists), 0300 (access hints never travel), 0301 (health lists are never given
  to helpers), VISION principle 13

## In plain words
A helper still cannot see your health lists or Home layout's "Who to ask, or where the code is kept", whatever parts
you tick. But you can now say yes for one helper: tick **Let it use health lists** or **Let it read access hints** on
that helper. Both start unticked, for every helper you already have and every new one. Untick and press **Save what
it may read** to take a yes back; it holds from the helper's very next request. Medicine doses, medicine plans and
doctor visits stay private and are never given, ticked or not.

## User 1's words
- **Decision (User 1), 18 December 2026: "Everything is consent based."** Asked (decision 0301) whether helpers should
  be kept out of health lists for good, User 1 answered with a rule for the whole project: nothing is read or shared
  unless the household has said yes to it; the default is no; a yes can be taken back. 0301 built the default; this
  record builds the yes.

## What we chose
- **Two yeses, kept in the database for each helper** (core migration `0022_helper_consents.sql`):
  `health_yes_at` and `access_hints_yes_at` on `core__helpers`, each the time the yes was given, empty for no. The
  migration adds them empty, so every helper made before is off; a new helper is off unless its form was ticked.
  `helpers.set_yes` gives or takes back one yes; giving one already given keeps its first time. Each real change is
  noted in the history like other helper changes (`helper_health_yes`, `helper_health_no`, `helper_hints_yes`,
  `helper_hints_no` in `core__audit`, by `person`).
- **Health lists with the yes:** `helpers.allowed_registry`, where every helper route starts (0301), now lets a
  `health = true` list through only for a helper with the yes. It is then used exactly like any other list in a part
  it was given: `/tables`, a list's records and one record, `/attention`, `/guide`, new suggestions and suggested
  changes. Without the yes nothing changes from 0301: the same 404 as a list that does not exist.
- **Still never given, ticked or not:** private lists (`private = true`, 0120: medicine doses, medicine plans, doctor
  visits), private (`sensitive`) fields inside a health list (such as the detail of People's Important details), and
  a money ledger's bank file layouts (0158).
- **Access hints get their own yes, not a share of an existing grant.** DESIGN said `sensitive` columns are "kept
  from helpers unless granted", but there has never been a grant: they are never returned and never accepted (DESIGN
  section 12, "There is no grant for them in v1"). Joining them would have kept hints out for good, which is not what
  User 1 asked. So an access hint is any column with `guard = "where_kept"` that is not `sensitive` (today the four
  Home layout `access_hint` columns; People's detail and Grab list's private place are already private).
  `helpers.private_columns` treats them as private for a helper without the yes: left out of `/tables` and only
  counted in `private_columns_left_out`, left out of records and the guide's field lists (named under "Private, never
  for helpers"), and refused with `private_detail` in a new record or a change. With the yes they are ordinary fields.
  `access_hint` is **not** made `sensitive`: the household still sees it without Show and keeps it in its export (0300).
  The two yeses are separate: a yes for health lists gives no access hints, and the other way round.
- **Taking a yes back works at once:** the key check reads the helper afresh on every request, and
  `helpers.still_current` now also refuses a suggestion that was checked while a yes was held and reaches the write
  after it was taken back (as with a key turned off, decision 0093).
- **A restore takes every yes back** (`helpers.clear_yeses`, noted in the history by `system`): a copy from before
  the yes was taken back could otherwise give it again. The household ticks it again if it still wants it.
- **Settings, Helpers** (UI decisions, exact words):
  - 0301's line "Health lists are never given to helpers, whichever parts you tick: ..." is removed.
  - **Add a helper**, after "Which parts of your records?", a group headed **"Health lists and access hints"** (only
    **"Health lists"** when no part offered has access hints), with two unticked boxes:
    - **"Let it use health lists"**, help: "Off until you tick it. Ticked, this helper may read the health lists in the
      parts you tick, and suggest records there if it may suggest: pet treatments and when they were given, vet visits,
      food and weight notes, and which kinds of important details a person has. Private fields stay hidden, and
      medicine doses, medicine plans and doctor visits are never given. If the helper uses an online AI service, what
      it reads is sent there."
    - **"Let it read access hints"** (shown only when a part offered has access hints), help: "Off until you tick it.
      Ticked, a helper given Home layout may read “Who to ask, or where the code is kept” for ways out, shut-offs,
      alarms and meters, and suggest it if it may suggest. Dashboard Plus never keeps the codes themselves."
    - Access hints are given only if a part with them is also ticked.
  - **Each helper's card**, under its access and parts, one line: **"Health lists: not given"** or **"Health lists:
    given 18 Dec 2026"**, followed by **" · Access hints: not given"** or **"· Access hints: given 18 Dec 2026"** when
    the helper has a part with access hints.
  - **Each turned-on helper's card**, a small form headed **"What else may {name} read?"** with the same two box
    labels (the access hints box only when it has such a part), the line "Untick and save to take a yes back. It holds
    from the helper's next request." and a quiet button **"Save what it may read"**. After saving, the notice
    "Saved for {name}. {the card's line}. This holds from its next request."
  - **No extra confirmation step.** Ticking a box and pressing a button is already two deliberate actions, the words
    beside the box say what it gives and that an online service would see it, nothing is given until saved, and a
    mistake is undone by unticking at once. A confirmation page would add a click without saying anything new.
- **Words for helpers:** the guide's NEVER FOR HELPERS section keeps 0301's line, word for word, for a helper without
  the yes. A helper with it reads instead: "Health: the household has said yes to this helper reading the health lists
  in the parts it was given, so those lists are shown above and you may read them and suggest records there. Use them
  only for what the person asks, and never copy a health detail into another list's name, note or why. Medicines taken
  or given, and anything marked Private, are still never for helpers." Neither names a list, and neither says
  "visits" (decision 0181's test); a helper given People and Doctor visits with the yes still reads no "visits",
  because doctor visits are private. The connector's tool description and the published `/tables` description
  (`openapi-v1.json`) now say health lists and access hints are given only with the household's yes.
- **Settings, Helpers offers a part whose lists are all health lists** again (it was hidden by 0301): with the yes it
  has something to give. A part of only private lists is still not offered. No such part exists today.
- **Words for the household:** the Helpers help page (adding a helper, and "What helpers never see"), README and
  DESIGN say both are off until ticked for a helper.

## Why we chose it
- It is exactly User 1's rule: default no, a yes per helper, taken back at any time.
- One condition in the one place every route starts (0301) cannot be missed by a route; the test walks every route
  with and without the yes.
- A separate yes for access hints keeps each tick about one kind of thing, so the words beside it can say plainly
  what it gives.

## What else we considered
- **One yes for both:** shorter, but a household giving a pet helper treatments would also hand over who holds the
  spare key, which it did not ask for.
- **Making access hints `sensitive`:** hides them on the household's own screen and drops them from its export (0300).
- **A confirmation page after ticking:** see above.
- **Keeping a yes through a restore when the records in use also had it:** more precise, but it needs the records
  from before the restore while the copy is prepared; clearing is simpler and never gives anything back by surprise.

## What this costs us (the downsides)
- A helper with the health yes reads every ordinary field of those lists, including a vet visit's cost, as with any
  other list it is given (a Wine helper reads prices today). The tick's words do not mention the cost.
- A restore takes every helper's yes back, even one the household still wanted; it has to tick again.
- A suggestion a helper sent into a health list while it had the yes stays waiting on Review after the yes is taken
  back; the household decides it there.
- A request that was checked just before a yes was taken back is refused with the "key no longer works" words, not
  words about the yes; a retry gets the ordinary answer.
- The yes cannot be given to a turned-off helper (taking one back still works).

## How hard it is to undo
Easy. Drop the yes from `allowed_registry` and `private_columns` and the forms from the page; the columns stay empty
and unread. Taking the rule back would need User 1, since it is theirs.

## We should revisit this if
- A household gives a helper health lists and is surprised by something it can then read (the vet visit cost is the
  likeliest).
- A new kind of hint is added that should travel with a different yes.
- Households say a restore taking back their helpers' yeses is a nuisance.
