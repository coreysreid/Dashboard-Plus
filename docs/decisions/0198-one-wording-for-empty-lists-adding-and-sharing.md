# 0198. One wording for empty lists, adding and nothing due; sharing names the household's things

- **Status:** Accepted
- **Date:** 2026-12-12
- **Decided by:** Claude (technical decision delegated by User 1)
- **Acts on:** the two wording items decision [0196](0196-lane-b-findings-swept.md) left open (Lane B's
  `2026-11-27-words-audit` and `2026-11-27-sharing-choices-check`), and "3 work done recorded"

## In plain words
Every list now says it is empty the same way: "Nothing in Vet visits yet.", followed by the module's own friendly
words where it has them and the list's add button. A list that a filter leaves empty says "Nothing in Treatments
and medicine matches “Kind is Worming”.", and every "nothing to do" page says "Nothing due this week, from the dates
you recorded." Lists named after what was done get their own add words ("Add a time the work was done"). Before
anything private starts going to your other computers, the question now names your own things ("Rex's treatments
and medicine and Bella's treatments and medicine") instead of field names. Home care's bars say "1 time recorded as
done" and "3 times recorded as done". Nothing about what is shared, or when, changed.

## What we chose
1. **One pattern per situation**, in one place (`display.py`: `EMPTY_LIST`, `EMPTY_FOR`, `EMPTY_FILTER`,
   `NOTHING_DUE`, and `add_words`), used by the shared templates:
   - **Empty list:** "Nothing in <List> yet." The list's name is written as in its heading, as a name, so every
     title reads plainly ("Nothing in Done or skipped yet.", where "No done or skipped yet" would not). Used on every
     list page (`grid.html`, private lists too), on a record's page for its batches and linked lists ("Nothing in
     Service estimates for Family car: Yearly service yet."), on printed sheets, on a view's table, and in an empty
     choice on a form ("Nothing in People yet. Add one in a new tab…").
   - **Module words kept:** a list's `empty` words in `labels.toml` follow the pattern on the list page, and still
     head Home's Start here card. Five that began with their own "No…"/"Nothing…" were trimmed so they do not say it
     twice (Harvests, Home care Work done, Routines Done or skipped, Tasting notes, Food taken from Stock).
   - **Offer to add:** the module's own `add_button` words, or "Add to <List>", on the list's add link, the form's
     heading, Home's Start here and Add buttons, a record's Add buttons, the supplies page and an action's earlier-entry
     link. Home care's Work done says "Add a time the work was done" and Routines' Done or skipped "Add a time it was
     done or skipped" (Lane B's words). Two buttons to one list still say which link each fills ("Add to Pets (vet)").
   - **Empty after a filter:** "Nothing in <List> matches “<filter>”." (My views' tables); Things to do with one list
     chosen says "Nothing due this month in Home care, …".
   - **Nothing due:** "Nothing due <when>, from the dates you recorded." then what it means: Things to do (today,
     week, month, year), a view's month panel ("Nothing due in December 2026, …") and Needs attention ("Nothing due or
     expiring in the coming weeks, …"). Home's "Nothing due" and "nothing due." already fit and are unchanged.
2. **Sharing confirmation names things** (`sharing_page._starts_words`): each list says its records by the names the
   household knows. A list whose records belong to another (a pet's treatments) is grouped by that record: "Rex's
   treatments and medicine and Bella's treatments and medicine" for names like Rex, otherwise "Work done for Clean the
   gutters and Mow the lawn"; a record with no name of its own (a Stock in line) is named by what it belongs to
   ("Money back for Kidney beans"). Four are named, then "and 3 more". A starting list names only its private details
   ("…, including Amount (private)") and says what stays: "These stay on this computer: Money back, Currency, …". A
   single private detail says "What you paid (optional) (private), in Stock in and out for Kidney beans and Rice.". A
   private list (medicine doses) is only counted, "1 entry", never named (decision 0121). An empty list says "nothing
   in it yet, only what is added from now on." `sync_sharing.starts` also returns `kept` for these words; what is
   shared is still decided only by the choices (a test checks the words change nothing).
3. **Home care's count:** its bars' entry words are "time done"/"times done", so the bars say "1 time recorded as
   done", "3 times recorded as done", as Routines do; the chart keeps its title "Work done per month" (0196's `_recorded`).
4. **A test walks every shipped list** (`tests/test_list_wording_0198.py`): every module switched on, every list's
   empty page says "Nothing in <List> yet.", its module words follow, its add link and form heading use the same add
   words, no template keeps an old wording, and the nothing-due and sharing words are checked.

## Why we chose it
- Lane B found five ways of saying "empty"; one pattern per situation is easier to read and to keep consistent.
- Writing the list's name as a name works for every title the modules declare; turning titles into "No <things>"
  needs a plural for each list, which many titles ("Spent", "Done or skipped") do not have.
- A household recognises Rex and the Kidney beans, not "Which Stock in"; consent is only informed if the question
  says what will go.
- The patterns live in one module and one test, so a new list gets them without new words.

## What else we considered
- **"No <things> yet." (Lane B's suggestion):** lost; it needs a plural noun for every list, and reads badly for
  titles that are not plural nouns.
- **A singular noun for every list ("Add a vet visit"):** lost for now; it means new words in every module. Modules
  can still declare `add_button`, and two now do.
- **Listing every record in the sharing question:** lost; four names and "and N more" is readable, and the full list
  is one click away.
- **Describing each detail in new words per module ("on what day the money came back"):** lost; it needs words for
  every detail of every list. The details' own labels are kept where a detail has to be named.

## What this costs us (the downsides)
- "Nothing in Stock in and out yet." and "Add to Stock in and out" read a little stiffly for lists whose titles are
  descriptions; a module can fix its own with `add_button`.
- Capitalised list names in sentences ("Add to Pets") differ from the lowercase some older help used.
- The sharing question reads up to 500 records of each list to name them; it is shown rarely and only on request.
- The possessive form is chosen from capital letters, so "Family car" gets "Vehicle services for Family car" while
  "Rex" gets "Rex's…". A record named in lower case is never wrongly made possessive, only less personal.
- Page-specific empties outside the lists keep their own words: Set up my home ("No storage spots yet."), Helpers,
  My views' lists of views and panels, and Money's own pages ("No accounts yet."). They are not lists a module
  declares, and Money's lists are reached through its own pages.

## How hard it is to undo
Easy. The words are four constants and one function in `display.py`, one in `checklist.py` and one in
`sharing_page.py`; the module words are in `labels.toml`. The sharing rules were not touched.

## We should revisit this if
- People read "Nothing in <List> yet." as a fault rather than a first step.
- A household's sharing question is still unclear about what goes, or names something it should not.

## Open questions for User 1
- **Add words for every list:** should each list get its own "Add a vet visit"-style words, as Home care's Work done
  and Routines now have, or is "Add to <List>" plain enough for the rest?
- **Names in the sharing question:** is naming up to four of your records (and only counting private lists) the
  right amount, or would you rather see every record before saying yes?
- **The remaining page empties:** should Set up my home, Helpers, My views and Money's pages also say "Nothing in …
  yet.", or keep their own words?
