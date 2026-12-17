# 0306. Share only with a yes: every list starts "not answered yet"

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decided by:** User 1 (the rule, 18 December 2026: "Everything is consent based." and "it should be consent for sharing with anyone, another user, an agent, a family."); Claude (the technical shape and the page's words, delegated)
- **Builds on:** 0140 (sharing choices), 0145 (health lists ask first), 0300 (waiting lines follow today's rules), 0302 (pairing consent), 0304 (links to records kept here)

## In plain words
Nothing goes to your household's other computers until someone in the household
says yes to it. Every list that may be shared now starts **Not answered yet, so
only on this computer**, as health lists already did. On Settings, *What your
other computers get*, you answer each list, or press **Share all of these** for a
whole part (such as Household stock). Pairing cannot start while any list is
unanswered. Nothing is sent today, so no household loses anything.

## What User 1 said
**Decision (User 1), 18 December 2026:** "Everything is consent based." and "it
should be consent for sharing with anyone, another user, an agent, a family."
An audit then found that 51 of 80 lists started **Shared** with nobody asked,
and that one yes at pairing (decision 0302) would have sent all of them.

## What we chose
1. **Where a list starts** (`sync_sharing.list_default`): "not answered yet"
   (`ask`) for every list whose module lets it travel; Only on this computer for
   a list whose module says `travels = "never"` (Money, belongings, collections,
   the grab list, refunds, site capabilities). The module's rule in
   `tables.toml` stays the most a list or detail may ever share.
2. **Not answered is kept here everywhere.** The one check `kept_here` already
   treats `ask` exactly as Only on this computer (decision 0145), so with no new
   rule: `sync.record` writes no change-log line, `sync.snapshot` leaves the
   list out, a link from a shared list into it travels only as the kept-here
   marker and pairs into it are left out (0304), a reminder move naming it is
   left out, and every start removes lines still waiting from before
   (`clean_waiting`, 0300). Fails closed.
3. **Private details.** A private detail starts kept here, because its list does.
   It goes only once its list is answered **Share them** (Shared), and that
   answer always asks **Start sharing these private things?** naming it first
   (decision 0140's confirmation). **Share all of these** never shares one: a
   list with private details is answered **Shared, but not the private details**
   (or "but not the amount").
4. **Pairing** (`sync.before_pairing`, so also `sync_consent.record`): refused
   while any list is unanswered. A health list keeps its words ("holds health
   details and nobody has answered "Share them or keep them here?" for it yet");
   any other says "<list>: nobody in the household has said yet whether it may go
   to another computer."
5. **Saved choices are kept.** A row in `core__sharing_choices` is left as it is.
   From now on an answer of **Shared** is saved as a row too (it no longer equals
   where a list starts), so it outlives any later change of where lists start. A
   saved word this version does not offer reads as "not answered" (fails closed;
   "but not the private details" on a list that no longer has any still reads as
   Shared, the same thing).
6. **The page** (Settings, *What your other computers get*), every word:
   - A card at the top, **Not answered yet**: "Nothing goes to your other
     computers until someone in your household says yes to it. N lists have not
     been answered yet, so they stay only on this computer and nothing of them is
     kept ready to go." and "Answer each list on its own further down, or share a
     whole part here. "Share all of these" is a yes only to the lists named above
     it. Private details stay on this computer, and a list of health details is
     always answered on its own."
   - Under it, one small heading per part (the module's title), a list of that
     part's unanswered lists, each a link to its own card, with ": shared, but
     not the private details" (or "but not the amount") beside a list with private
     details, and one button **Share all of these** (its screen-reader name adds
     the part, "Share all of these: Household stock"). Health lists are named
     below, not in the button's list: "Answer on its own, because it holds health
     details: …" (or "their own, because they hold").
   - No box is ticked and no answer is chosen for you: the card has only links,
     names and one button per part.
   - Each unanswered list's own card keeps decision 0145's question **Share them
     or keep them here?**, with "Until someone answers, it stays only on this
     computer." ("This list holds health details." first on a health list, "Sharing
     it asks you to confirm first." after on a list with private details), and the
     buttons **Share them**, **Share, but not the private details** (or **Share,
     but not the amount**, only on a list with private details) and **Keep them
     here**, the first filled and the others quiet; each button's screen-reader
     name adds the list's title.
   - An answered list's help line says "You answered this. Until someone did, it
     stayed only on this computer."
   - The line under the jump links: "You have answered or changed N things: …"
     once anything is chosen; before that "No sharing choices made yet. These
     lists still need an answer and stay only on this computer." (one list: "This
     list still needs an answer and stays only on this computer.").
   - "How these choices work" says: "Nothing goes to your other computers until
     someone in your household says yes to it. Each list starts "Not answered
     yet, so only on this computer". A list its part of the program keeps here,
     such as money, starts "Only on this computer". Codes and access details are
     never shared."
   - Settings section 8's note: "Share them or keep them here? N lists have not
     been answered yet, so they stay only on this computer and nothing of them
     goes to your other computers. Answer now" (a count, since naming 60 lists
     would bury the note).
7. **Share all of these** (`POST /settings/sharing/share-all`, page token
   needed): the form sends the part and each list it named. The server works out
   that part's unanswered, non-health lists again and goes ahead only if they are
   exactly the ones sent; a list added, left out, answered meanwhile, from
   another part, a health list or an unknown name changes nothing and shows "The
   lists in this part changed while the page was open, so nothing was shared.
   Check them and answer again." (409). The answer is saved with the existing
   `sharing.apply`: one line in history and one **Undo**, which puts every one of
   those lists back to not answered. A part with a list that has private details
   goes through **Start sharing these private things?** first, as any choice does.
8. **Per part, not one button for everything.** There is no single "share all
   60 lists" button: a yes for one part at a time is still quick (21 parts in a
   household with every module) and each yes is to a short list a person can read.

## Why we chose it
- It is User 1's rule: consent for sharing with anyone. A list another computer
  would get is a thing someone in the household said yes to.
- Using the existing "not answered yet" and `kept_here` means every writer for
  another computer already obeys it; decisions 0145, 0300, 0302 and 0304 tested
  the edge cases (links, pairs, reminder moves, waiting lines, the first copy).
- Answering 50 lists one by one is too much; a part at a time, with the lists
  named and no private detail or health list in it, keeps each yes small and
  readable.
- Recording the answer through `apply` gives history, Undo and the private
  confirmation with no new code paths.

## What else we considered
- **Making each private detail its own "not answered" question:** a second
  kind of question on top of the list's. The list's answer, which names private
  details before they go, is already that yes, and "Share all of these" never
  includes them.
- **Recovering earlier "Shared" choices from history:** before this decision a
  choice of Shared was never stored (it equalled the start), so a household that
  once chose Shared looks like one that never chose. Reading the history back
  would share again on an old answer given when "Shared" was the start; asking
  once more is the safe side, as decision 0145 did.
- **One "Share everything" button:** fewer presses, but a yes to 60 lists at
  once is not something a person reads. Left out.
- **Including health lists in "Share all of these":** decision 0145 asks about
  each on its own; kept that way.

## What this costs us (the downsides)
- Every household answers once, list by list or part by part, before pairing.
  A household that had chosen Shared before this decision is asked again.
- Lines waiting in the change log for lists now unanswered are removed at the
  next start; if the household then shares, earlier records reach another
  computer only through the first full copy at pairing (as decision 0140 already
  says for a list shared again).
- A private detail is answered through its list's answer, not on its own. A
  private detail a module adds later to a list already answered Shared would
  follow the module's rule without its own question.
- The "You have answered or changed" line grows as lists are answered.

## How hard it is to undo
Easy while nothing is paired: put back `list_default`'s "shared", drop the
share-all route and card. Saved answers stay as ordinary choices.

## We should revisit this if
- Pairing is built: its consent step must call `sync_sharing.unanswered` and ask
  for every list it returns (the phone plan's "module travel rules" wording should
  follow this decision).
- A module adds a private detail to a list households have already shared.
- Households find "Share all of these" too coarse or too fine.
