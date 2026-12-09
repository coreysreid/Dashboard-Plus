# 0167. Money fixes: short account numbers in bank files, the helper guide's wording, money-back links

- **Status:** Accepted
- **Date:** 2026-12-09
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0141 and 0143 (never kept), 0150 and 0159 (bank files), 0102, 0138 and 0158 (the helper guide),
  0161 (linked money back)
- **Acts on:** Lane B's batch 27 rechecks: `workbench/reports/2026-12-05-money-import-privacy-recheck.md` (item 156),
  `workbench/reports/2026-12-05-helper-money-recheck.md` (item 158) and
  `workbench/drafts/money_refunds/BUILD_HANDOFF_0161.md` (item 159)

## In plain words
A bank file whose description says "Account-number 7314567" or "Acct. No. 7314567" now has that whole description
left out, as "[details left out]", before anything is shown, carried to the next step or saved; so does a column
headed "Account#". A helper that may suggest but was given only Money is no longer told it can suggest into its
lists, and a helper with nothing to use is told whether it was never given a part or its parts are switched off, and
still reads what is never for helpers. A money-back link can only use records that are saved (not still waiting on
Review), a purchase on or before the day the money came back, and a Stock in that keeps its price while it is linked.

## What we chose

| # | Finding | Choice |
|---|---|---|
| 1 | **Short account number with a joined label** (item 156, important) | `fraud_guard._LABELLED_NUMBER` accepts the label (account, acct, acc, card, policy, ...) reaching its number through punctuation or a hyphen ("Acct-No.", "Account-number", "Account-#"), up to two words before the number word ("Account reference number") and a final "is" ("Account no is"). A labelled run under 8 digits still leaves the whole cell out (0159); 8 or more keep only the last 4. Every place a cell travels (Review, the carried form, **Check again**, **Add**, the saved payee) goes through `mask_for_import`, so one change covers them all. |
| 2 | **Account# heading** (item 156, important) | `records_ledger_import._NEVER_KEPT` now ends with "not a letter or digit" instead of a word boundary, so a heading ending in `#` matches, and headings are read with dots, colons and slashes as spaces ("Account.No"). One function, `left_out_heading`, decides for `screen` and for `Layout.names`, so a heading that should have been left out is never remembered as a bank layout, even from a forged page. A column whose filled cells are all long numbers is still left out by its cells, as before. |
| 3 | **Labelled IBAN pieces** (item 156, minor) | Conservative and simple, in bank files only: "IBAN" followed by any piece holding a digit leaves the whole cell out, whether or not it passes the IBAN check. Typed text elsewhere is unchanged: see the open questions. |
| 4 | **Suggest line for a Money-only helper** (item 158, 1) | The line under WHAT THIS HELPER MAY DO is chosen from the lists actually granted: if any takes suggestions, "Suggest new records only in the lists marked "you may suggest new records here". A list marked look only, such as Money, takes no suggestions."; if none does, "Look at the lists below only. None of the lists this helper was given takes suggestions, so there is nothing to send; each list says why." A Look only helper's line is unchanged. |
| 5 | **Empty-access guide** (item 158, 2) | Three cases with their own words: never given a part; given parts that are all switched off now ("switched off at the moment ... they can switch a part back on in Settings, or tick other parts in Settings, Helpers"); given parts with no list a helper may use. No part is named. Each keeps the full NEVER FOR HELPERS section. |
| 6 | **Same words everywhere** (item 158) | New constants in `connector/tools.py`: `SUGGEST_WHERE`, `NONE_TAKE_SUGGESTIONS` and `EMPTY_GUIDE`. The guide uses the first two; the guide tool and `GET /api/v1/guide` in `openapi-v1.json` carry `SUGGEST_WHERE` and `EMPTY_GUIDE`; the suggest tool and `POST /api/v1/proposals` carry `SUGGEST_WHERE`. A test holds them together. Refusal codes are unchanged. |
| 7 | **Pending endpoints** (item 159, important) | A link's Money in or Money out still waiting on Review is refused: "is still waiting on Review. Accept it there first, then link it." `stock_record` reads only confirmed Stock money back records and confirmed Stock ins, so a waiting one is not offered, is refused at save, and is never counted with a link. `links()` already required confirmed Money endpoints. The same checks run on restore. |
| 8 | **Clearing a linked Stock in's price** (item 159, important) | A new check on every Stock in update (`check_stock_in`, called from `Records._update`): while money back for that Stock in is in a live Money link, its price can be corrected but not cleared and not moved to another currency: "can't be cleared while money back for this Stock in is linked to Money. Undo the money-back link first. The linked records will stay as they are." As a second guard, `links()` no longer attaches a Stock record whose Stock in has no price. The Money link itself keeps counting. |
| 9 | **A later purchase** (item 159) | Chronology is a rule, as the word "earlier" in 0161 says. The picker offers only Money out on or before the Money in's day (same day is fine). Saving a new or changed pair with a later Money out is refused: "is dated after this money came back. Choose the purchase it came back for, on or before the day it came back." Moving a linked entry's day out of order is refused with the Undo-first words; moving it within order is fine. A restore (Undo of an unlink) of the same pair is not refused by this rule, so a link saved before this decision can always be put back. |

## Why we chose it
- Decision 0159 promised that a short full account number never reaches Review or the records; these were the shapes
  it missed. Leaving the whole cell out is the safe default: a shop name is easy to retype, a leaked number is not.
- One screening function per question (`mask_for_import`, `left_out_heading`) means each path cannot drift.
- The guide is read by an assistant that acts on it; a line implying it can add to Money invites refused sends.
- A link that silently counts a record nobody accepted, or a Stock refund with no price, breaks 0161's promise that
  linked totals are honest. Refusing with words, and never changing either record, keeps Undo intact.

## What else we considered
- Masking only the digits after a joined label and keeping the rest of the description: lost, because a partial
  match next to another fragment could reveal most of the number (0159's reasoning).
- Leaving future-dated purchases allowed and only changing "earlier" in the words: lost, because a refund before its
  purchase is almost always a wrong pick, and the picker is easier to use with the impossible ones gone.
- Marking a link "needs review" instead of refusing a cleared Stock price: lost for now, as it adds a new state to
  every total. Refusing is calmer and the person can undo the link in one press.

## What this costs us (the downsides)
- More descriptions are left out whole: "Account ref 7314567 sample shop" loses the shop name too. The household can
  type it again on the entry.
- A real refund posted by the bank before the purchase (rare, for example a card hold) cannot be linked unless one
  day is corrected first.
- A record already saved with "Account#" as a remembered layout heading stays in the database until the next bring-in
  for that account replaces it; it is not shown anywhere and no file will match it.
- Free text typed elsewhere ("Account-number 7314567" in a note) is still not refused: the typed-text check refuses
  full bank accounts with a branch number, not a short account on its own (see the open questions).

## Open questions for User 1
- **Labelled IBAN pieces in typed text:** bank files now leave out any piece after "IBAN". Should a note or other
  typed text also refuse an incomplete IBAN after its word, or a short account number after its label (decision 0141
  speaks of full numbers)?
- **Printing after Show:** printed Money plan pages keep the after-money-back comparison once Show was pressed.
  Should printing it need its own choice, as Lane B's older draft asked?
- **The count before Show:** a private list, including money-back links, shows "0 records" or "1 record" before
  Show. Should the count be hidden too, across every private list?
- **Future sharing:** before member copies exist, should a link be withheld unless every record it points at is
  shared with that member, and partial totals labelled as partial?

## How hard it is to undo
Easy. Each change is a few lines: the two patterns, the guide's choice of line, and the three money-back checks. No
migration was added and no released migration was changed.

## We should revisit this if
- Households report ordinary descriptions being left out by the joined-label rule.
- A bank posts refunds before purchases often enough that the date rule gets in the way.
