# 0405. No daily limit on suggestions, and change an amount while it waits

- **Status:** Accepted
- **Date:** 2026-12-27
- **Decided by:** User 1 ("200 item limit on the connection needs to go, and we need to implement a edit amount before its accepted. so they can be sent and then revised while pending to be accepted", 27 December 2026); Claude for how it is done (delegated)
- **Builds on:** 0101 (its daily limit is removed), 0085 (500 waiting), 0333 (Change then accept), 0404 (never replace a change unseen)

## In plain words
A connection may send as many suggestions in a day as it needs. While one waits on Review, you can correct its amount and
leave it waiting, or correct it and accept it at once.

## Decision
- **The limit of 200 a day is gone,** with its "Allow 200 more today" buttons. Settings shows how many were sent today.
  `/me` and the guide no longer report `suggestions_per_day` or `suggestions_left_today`, and `daily_limit` is no longer
  a refusal.
- **Three brakes stay,** because they protect Review and not a quota: 50 in one send, 500 waiting on Review at once, and
  120 requests a minute.
- **Change the amount** is on every waiting suggestion that sent a number: a Stock in or out, a new item's starting
  amount or Keep at least, and a suggested change to a record. A Stock in or out's day can be changed too, as before.
- **Two buttons:** Save and keep waiting, or Change then accept.
- The row says what it was first sent with. Each change is in the history with the amount before and after.
- If two people change one suggestion, the second is shown the new amount and asked again.
- **Only a person can do this.** A connection still cannot change what it sent; it may send another suggestion.
- The same `request_key` sent again still returns the first suggestion, with the person's amount kept.

## Limits
- Words, choices, links and private details cannot be changed on Review: reject the suggestion, or accept it and edit the
  record.
- While a receipt is held as a possible repeat, that is decided first.
- The old table of extra allowances stays in the data file, unused, so older copies still open.

## How hard it is to undo
The limit: easy to add back in `proposals._check_limits`. The amounts: remove the button. There is no migration.
