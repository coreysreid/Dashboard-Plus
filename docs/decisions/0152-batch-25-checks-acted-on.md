# 0152. Batch 25 checks acted on: one notice beside receipt lines, honest words while health lists wait

- **Status:** Accepted
- **Date:** 2026-11-29
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
Lane B checked the new privacy notice and the "ask first" health lists. Two small gaps are fixed. On Review, a helper's suggestion
that carries only a line read from a receipt now shows the "do not keep ID numbers" line too. On a new household's sharing page,
the words no longer say "Everything is as usual" while the health lists are still waiting for an answer.

## What we chose
- `review.html` shows the 0146 notice once beside a suggestion when it has notes **or** a non-empty source line, and beside an
  unmatched receipt line that has a source line. A suggestion with both still shows it once; one with neither shows none.
- `sharing.html`: when no choice was changed but health lists are unanswered (0145), it says "No sharing choices changed yet.
  These health lists still need an answer and stay only on this computer." "Everything is as usual." is kept for when nothing is
  waiting.
- Tests cover both Review cases and the fresh sharing page; the batch 23 sharing words test now expects the new sentence.

## Why we chose it
- Decision 0146 promised the line beside "notes or other free text"; a receipt line is free text a helper wrote.
- "Everything is as usual" read like setup was finished while five lists were still waiting (workbench report
  2026-11-29-health-sharing-ask-first.md).

## What else we considered
- Showing the notice beside every Review row: too much repetition on long receipts.

## What this costs us (the downsides)
- One more copy of the notice on Review pages with unmatched receipt lines.

## Still open from batch 25
- Item 138: money in that is really a refund has no explanation yet (later, with refunds linked in Money).
- Items 139, 140 and 144 are plans for Money's next stages (bank file profiles, budgets, helpers); not built here.
- Item 143's one-hour Windows test script is ready for User 1.
