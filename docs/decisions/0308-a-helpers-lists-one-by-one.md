# 0308. A helper's lists one by one

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decided by:** User 1 for the rule ("Everything is consent based."); Claude for how it is built (delegated).
- **Builds on:** 0082, 0086 and 0093 (helper keys), 0120 (private lists), 0158 (Money for helpers), 0191 (a grant that
  could touch health needs User 1), 0301 (health lists are never given to helpers), 0305 (a helper's own yes for health
  lists and access hints), 0307 (a restore brings back no yes taken back since), VISION principle 13
- **Acts on:** an audit of helper keys that found two gaps: a helper's yes was per part, all or nothing, and the place
  where the yes is given did not plainly say that what an AI helper reads can leave this computer.

## In plain words
When you tick a part for a helper, such as Pets, its lists now show under it, all ticked: Pets, Weigh-ins, Treatments
and medicine, and so on. Untick any list the helper does not need, and it never sees that list. On a helper you
already have, the same ticks are on its card: untick one and press **Save what it may read**, and it holds from the
helper's next request. Helpers you already have keep exactly what they have today until you untick something. Health
lists and access hints still need their own yes as well, and private lists are never given.

## User 1's words
- **Decision (User 1), 18 December 2026: "Everything is consent based."** and **"it should be consent for sharing with
  anyone, another user, an agent, a family."** A part's tick gave every list in it, including lists the household may
  not have meant to give; under this rule each list can now be given or kept back on its own.

## What we chose
- **One list of names for each helper, kept in the database** (core migration `0023_helper_lists.sql`): `lists` on
  `core__helpers`, the table names of the lists it was given inside its parts. A helper uses a list only if its part
  is ticked and the list is named there (and, as before, the health yes for a health list, never a private list or a
  bank file layout).
- **The single gate:** `helpers.allowed_registry`, where every helper route starts (0301), now also leaves out any list
  not named for that helper. So `/me`, `/guide` (and the starting message on Settings, Helpers), `/tables`, a list's
  records and one record, `/attention`, new suggestions and suggested changes all follow it, and a list taken back
  answers exactly like a list that does not exist (0074). Links into a list taken back are hidden like links into a
  part not given (`hidden_links` uses the same gate). One route did not start there: a receipt line a helper could not
  match chose its Stock in list from the helper's parts directly; it now uses `allowed_registry` too, so a household
  that unticks Stock in gets no receipt lines either. `private_columns` and the health and access-hint yeses are
  unchanged and still apply on top.
- **Helpers made before this change keep exactly what they have.** The column starts empty, and empty means every list
  of the helper's parts, as before. At the next start (`helpers.settle_lists`, in `startup.prepare`) every such helper
  has its lists written in by name: every list of its parts, health lists included (they still need the health yes).
  Nothing a household sees or a helper reads changes. From then on, a list that a later update adds to a part is not
  given to that helper until the household ticks it. A helper with a part whose module is not loaded at that start
  waits for a later start, so it loses nothing. Each is one history line, `helper_lists_named` by `system`.
- **A part newly ticked: its lists start ticked.** On **Add a helper**, ticking a part shows its lists under it, every
  one already ticked. We chose this because ticking the part is itself the household's yes to that part, made by its
  own tick (parts still start unticked, "Nothing is ticked until you choose."); the lists then show right there, before
  **Make a key**, so the household sees exactly what the yes covers and narrows it in the same place. Lists that start
  unticked would mean ticking Pets gave nothing at all until each list was ticked too, which reads as a broken tick
  and would push people to tick every box without reading. A key is made only after **Make a key**, so nothing is given
  before the household has seen every ticked list.
- **Ticks only where there is a choice.** A part with one list a helper could use has no list ticks: its own tick
  already says it all. Private lists (0120) and bank file layouts (0158) never get a box, since they are never given.
- **Taking a list back works at once:** the key check reads the helper afresh on every request, and
  `helpers.still_current` also refuses a suggestion checked while a list was given that reaches the write after it was
  taken back (as for a key turned off, 0093, or a yes taken back, 0305).
- **A list is never given to a turned-off helper** (taking one back still works), and never outside the helper's parts.
- **History:** every real change from a helper's card is one line, `helper_lists` by `person`, holding the lists
  before and after and which were given and taken back (names only, never a key). A new helper's `helper_add` line
  names its lists. Saving the card with nothing changed writes nothing.
- **A restore** (and its Undo) keeps for each helper only the lists it has both in the copy and in today's records
  (`restore._narrow_lists`, inside `_narrow_helpers` from 0307), so a list taken back since the backup never comes back,
  noted as `helper_narrowed` by `system:restore`. A copy from before this change has its lists written in first.
- **Settings, Helpers** (UI decisions, exact words):
  - **Add a helper**, under "Which parts of your records?": each part's box, and under it (indented) one box per list,
    labelled by the list's own title, with **" (health list)"** after a health list. The list boxes show only once the
    part is ticked (a small style rule, no script; a browser without it shows them all the time, and boxes under a part
    left unticked give nothing). The line under the parts now reads:
    "Nothing is ticked until you choose. When you tick a part, its lists show under it, all ticked. Untick any list
    this helper does not need."
  - When any part offered has a health list: "A health list is given only if you also tick Let it use health lists
    below."
  - **Where the yes is given, the second gap:** "What you tick here can leave this computer: an AI assistant sends what
    it reads to the company that runs it, unless it runs entirely on this computer. Tick only what you are happy for
    that company to see." The paragraph at the top of the page already said this in general; this puts it beside the
    ticks themselves, where the yes is given.
  - If every list of the parts ticked is unticked, no key is made and the form says: "Tick at least one list in the
    parts you chose."
  - **Each turned-on helper's card**, inside the form that already holds its health and access-hint ticks, before them:
    a group headed **"Which lists may {name} use?"**, the part's title on its own line, its list boxes under it (ticked
    for each list given), and the line "Untick a list and save to take it back. It holds from the helper's next
    request." The same **Save what it may read** button saves both. Only parts switched on with two lists or more are
    shown; a part switched off keeps its lists as they are.
  - **Each helper's card, Parts line:** a part with some lists taken back says how many it has, as
    **"Pets (4 of 6 lists)"**; a part with all its lists stays just its name.
  - **No extra confirmation step,** as in 0305: untick, then Save, is already two deliberate actions, and a mistake is
    undone by ticking again.
- **Words for helpers:** the guide's reason for having nothing to use now ends "Ask the person if they want to tick
  other parts or lists in Settings, Helpers." Nothing else a helper is told changes: a list taken back is simply not
  listed, like a part not given.
- **Project decision: the decisions index may grow to 400 lines** (`tools/check_indexes.py`, was 300). This record's
  row was its 301st line; the index is a catalogue of one row per record, and splitting it would scatter the one place
  that lists every decision.
- **Words for the household:** the Helpers help page (adding a helper, and "What helpers never see"), README and DESIGN
  say a helper gets only the lists left ticked in its parts, and that what an AI helper reads can leave this computer.

## Why we chose it
- It is User 1's rule applied to helpers: each list is given only with a yes the household can see and take back.
- One condition in the one gate every route uses (0301) cannot be missed by a route; the tests walk every route.
- Writing older helpers' lists in by name keeps today's access exactly while making sure a list that arrives in a later
  update is not handed over without a tick.

## What else we considered
- **Keeping a list of lists taken back instead of lists given:** simpler for older helpers, but a list a later update
  adds would then be given without anyone ticking it.
- **Lists starting unticked under a newly ticked part:** see above; it reads as if the part's tick did nothing.
- **Changing a helper's parts on its card too:** not asked for; parts are still chosen when the helper is made (untick
  every list of a part to take the whole part back).
- **A confirmation page:** see above.

## What this costs us (the downsides)
- The Add a helper form is longer once several parts are ticked (Pets alone shows six lists).
- An older helper whose part's module is missing at every start keeps its old meaning (every list of its parts) until
  that module loads again.
- A list taken back after a helper's suggestion into it was sent stays waiting on Review; the household decides it
  there. A helper's own earlier batches still name the list, which it already knew.
- Unticking a list that others link to (such as Pets itself) hides those links from the helper, so it can no longer
  suggest weigh-ins that need a pet; this is the same rule as a part not given.
- In a browser without the style rule, list boxes under unticked parts are shown; they give nothing.

## How hard it is to undo
Easy. Drop the condition from `allowed_registry` and the boxes from the page; the column stays and is unread. Taking
the per-list yes away would need User 1, since the rule is theirs.

## We should revisit this if
- Households find the list boxes confusing, or untick lists and are surprised by what then cannot be suggested.
- A household wants to change a helper's parts, not only its lists, after making it.
