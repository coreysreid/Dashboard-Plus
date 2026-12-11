# 0191. The helper API audited again: limits held to the code, clearer refusals, and what happened to each suggestion

- **Status:** Accepted
- **Date:** 2026-12-11
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0066-0069 and DESIGN section 9 (the helper API), 0074 (one answer for "not given" and "not
  there"), 0084 (the published description and its contract test), 0158 (the last audit, 4 December), 0164 (Undo on
  Review), 0173 (suggested changes)

## In plain words
We checked every promise made for helpers (the assistants you give a key) against what is really built. Almost
everything is there and tested. We tidied four small things, and none of them lets a helper see or do anything
more. A helper can now read one plain sentence for each thing it suggested, such as "Accepted: added as record 8."
or "Rejected by the household. Nothing was added.", and can ask for only the sends that are still waiting for you.
A helper that may only look is told so in the same words everywhere. A wrong address or wrong kind of request now
says what to do instead of "That table or record could not be found". And a test now checks that every limit we
tell a helper (50 at a time, 200 a day, and so on) is the limit the program really applies. The things that are
still missing would all give helpers more reach, so they wait for your decision (below).

## The audit: every promise and where it stands

"Shipped" names the code and a test that proves it. Rows marked **tidied** were changed by this decision.

| Promise (where it was made) | Status | Proof |
|---|---|---|
| A key is made in Settings, Helpers with a name, level and parts, none ticked by default (0066) | Shipped | `web/helper_settings.py`; `tests/test_helper_review.py` `test_a_key_needs_a_name_and_a_part` |
| The key is `dph_` plus 32 random bytes, shown once, never in the database, a link, a cookie or a log (0066) | Shipped | `core/helpers.py` `issue`; `tests/test_helper_keys.py` `test_a_key_is_made_once_and_never_stored_in_the_database`, `test_helper_review.py` `test_making_a_key_shows_it_once_and_never_again` |
| Only a SHA-256 fingerprint is kept, in `data/secrets/helper_keys.json`, readable by this account only, written then swapped (0066) | Shipped | `tests/test_helper_keys.py` `test_the_file_holds_only_a_fingerprint_and_is_private` |
| Checked in constant time and against a live row (0066) | Shipped | `helpers.verify`; `test_the_right_key_is_accepted_and_wrong_ones_are_refused` |
| Turning off removes the fingerprint first and keeps the history; a restore cannot bring an old key back (0066) | Shipped | `test_turning_off_stops_the_key_and_keeps_the_history`, `test_restoring_an_old_copy_cannot_bring_back_a_turned_off_key`, `test_a_key_made_after_a_copy_does_not_work_once_that_copy_is_restored` |
| A new key for the same helper, failing closed (0093) | Shipped | `tests/test_helper_key_rotation.py` (16 tests) |
| Only `/api/v1/` takes a key; pages never read it and a key opens no page (0067) | Shipped | `tests/test_helper_api.py` `test_a_helper_key_does_not_open_a_page`, `test_a_page_cookie_does_not_open_the_helper_api`; `test_api_contract.py` `test_no_route_outside_the_documented_ones_answers_a_key_alone` |
| Bearer only: cookies, the address and form fields are never read for a key (0067) | Shipped | `test_the_key_in_a_cookie_or_form_field_is_never_read` |
| A request with an `Origin` header is refused; the Host check applies first (0067) | Shipped | `test_a_request_with_an_origin_is_from_a_web_page_and_is_refused`, `test_a_request_from_another_address_is_refused` |
| Writes are JSON only, bodies over 64 KB refused (0067) | Shipped | `test_the_body_must_be_json`, `test_a_big_request_is_refused` |
| Module scope at the level chosen: look only, or look and suggest (0067) | Shipped; **tidied** | `test_tables_lists_only_the_granted_parts_and_leaves_private_columns_out`, `test_a_look_only_helper_cannot_suggest`. The refusal said "may look but not suggest changes" while `/tables` said "may look but not suggest": now one sentence, `helpers.LOOK_ONLY` |
| Private columns never returned or accepted; no grant in v1 (0067) | Shipped | `test_a_record_never_includes_private_details_or_bookkeeping`, `test_a_private_detail_is_refused_without_repeating_it`; `tests/test_helper_money_0158.py` |
| New records only, 50 a call, 200 a day, a `request_key`, a reason, all or nothing (0067) | Shipped, and widened by User 1's later choices: "Allow 200 more today" (0101) and suggested changes (0173) | `tests/test_helper_proposals.py` `test_fifty_one_entries_in_a_call_are_refused`, `test_the_two_hundred_and_first_suggestion_of_a_day_is_refused_without_a_partial_batch`, `test_one_bad_entry_means_nothing_is_stored`, `test_a_retry_with_the_same_key_and_body_returns_the_first_answer` |
| No routes to decide, change, delete, read history, see other helpers, settings, backups, files or keys (0067) | Shipped | `test_helpers_have_no_way_to_decide_or_change_anything_else`, `test_no_route_outside_the_documented_ones_answers_a_key_alone` |
| Replies are JSON in one error shape and never repeat what was sent (0067) | Shipped; **tidied** | `test_errors_never_repeat_what_was_sent`, `test_api_contract.py` `test_every_refusal_has_the_documented_shape_and_a_documented_status`. The 404 for an address no route answers said "That table or record could not be found", and the 405 said "That is not a way to use this address": both now say what to do |
| Suggestions wait in their own tables and change nothing until Accept (0068) | Shipped | `test_a_suggestion_changes_nothing_until_it_is_accepted`, `test_accepting_adds_the_record_in_the_persons_name_and_the_stock_changes_only_now` |
| Every suggestion is tried by a dry run first (0068) | Shipped | `test_the_dry_run_counts_earlier_entries_for_later_ones` |
| A suggestion that can no longer be added stays waiting with the reason (0068) | Shipped; **tidied** | `test_a_stale_stock_out_stays_waiting_with_the_reason_and_writes_nothing`. The helper saw `pending` plus a bare reason; it now also reads an `outcome` sentence |
| Modules may not be called `core` or use `__` (0069) | Shipped | `tests/test_module_confinement.py` `test_double_underscore_and_trailing_underscore_names_are_refused` |
| The routes table in DESIGN 9: `/me`, `/guide`, `/tables`, records, one record, `/attention`, `/proposals`, `/batches`, one batch, `/openapi.json`, `/hello` | Shipped | `tests/test_api_contract.py` `test_every_route_under_api_v1_is_described_with_the_same_methods_and_no_others`, `test_every_documented_operation_is_really_there` |
| The connector's ten tools reach every route but the description and the hello (0083, 0173) | Shipped | `tests/test_mcp_connector.py` `test_the_ten_tools_reach_every_helper_api_route` |
| Proving the address is really Dashboard before a key is sent (0086) | Shipped | `tests/test_helper_api.py` hello tests; `tests/test_mcp_connector.py` `test_a_program_that_accepts_anything_never_receives_the_key` |
| A steady helper address file (0092) | Shipped | `tests/test_helper_address.py` (16 tests) |
| Receipt lines, refs and grouped suggestions (0097, 0105) | Shipped | `tests/test_grouped_suggestions.py`, `tests/test_receipt_review.py` |
| A link into a part not given is invisible; a table not given answers like a missing one (0074) | Shipped, unchanged here | `test_other_parts_look_exactly_like_tables_that_do_not_exist`, `test_a_hidden_link_is_refused_the_same_way_whether_or_not_the_record_exists`; new `test_a_table_not_given_still_answers_like_one_that_does_not_exist` |
| Key-shaped text and hidden characters refused (0074) | Shipped | `test_a_key_pasted_into_a_suggestion_is_refused_and_never_repeated`, `test_a_text_reversing_mark_is_refused_over_the_api` |
| 120 requests a minute, 500 waiting, both checked again inside the write lock; other API versions a JSON 404 (0074, 0085, 0088) | Shipped | `test_the_usual_limit_is_one_hundred_and_twenty_a_minute`, `test_queue_cap_defaults_to_five_hundred_and_reaching_it_exactly_is_allowed`, `test_limits_are_checked_again_inside_the_write_lock`, `test_an_unsupported_api_version_is_a_plain_refusal_not_a_page` |
| Money read without amounts, never suggested into; bank file layouts never a helper's (0158) | Shipped | `tests/test_helper_money_0158.py` |
| Suggested changes with a revision check, Was and Suggested on Review, and Undo (0173, 0164) | Shipped | `tests/test_helper_change_suggestions.py`, `tests/test_review_undo_0164.py` |
| One published description held to the real routes, errors and replies (0084) | Shipped; **tidied** | `tests/test_api_contract.py`. Missing until now: a check that the numbers it states (and the connector's tool schemas state) are the code's, that every query value a route reads is described and no other, and descriptions for `max_body_bytes` and `requests_per_minute` in `/me` |
| The helper reads its own batches and their state (DESIGN 9) | Shipped; **tidied** | `test_batches_are_listed_newest_first_with_totals_and_only_for_their_owner`. Added: `state=waiting` or `decided`, and `outcome` per suggestion |
| Deferred in DESIGN 9: a helper amending or withdrawing its own waiting suggestion | Missing | Needs User 1: a new write power (below) |
| Deferred: a private-details grant | Missing | Needs User 1: widens what a helper sees, and could touch health or money (below) |
| Deferred: per-table scope | Missing | A narrowing, but a new choice on Settings, Helpers; asked below rather than built |
| Deferred: refs across requests | Missing | Needs User 1: lets a helper build on suggestions it sent earlier (below) |
| Deferred: "Change then accept" on Review | Missing | A person's screen, not a helper's power; asked below |
| Deferred: forgetting old request keys | Missing | Not needed yet: a request key is small and only its own helper can reuse it |
| Deferred: a command-line tool for keys | Not planned any more | Replaced by Settings, Helpers (0066) |
| Suggested deletions | Never planned | A helper never deletes (DESIGN 9, 0173) |

## What we chose
1. **One look-only sentence.** `helpers.LOOK_ONLY`: "This helper may only look: it cannot suggest new records or
   changes. Ask the household to change its access in Settings." It is `/tables`' `reason` for every list of a
   look-only helper (so the guide says it too) and the message of the 403 `look_only` refusal. The code is unchanged.
2. **Refusals for addresses and methods no route takes.** An address under `/api/v1/` that no route answers now says
   "There is nothing at this helper address. GET /api/v1/openapi.json lists every helper address and what each
   takes." (still 404 `not_found`). A wrong method says "This address takes only GET." (or POST) with the same
   pointer, read from our own route table, never from the method that was sent, so nothing is repeated. Without a
   key both are still 401 `no_key`. A table in a part not given still gets `api.NOT_FOUND`, the same as a missing
   table, so 0074 holds.
3. **What happened to each suggestion.** `GET /api/v1/batches/<id>` adds `outcome` to every suggestion: one sentence
   built only from the same row's status, kind, record id and reason (`proposals.outcome`), for example "Waiting on
   Review. Nothing has been added yet.", "Accepted: added as record 8.", "Accepted: record 6 was changed as
   suggested.", "Rejected by the household. Nothing was added." or, after a failed Accept, "Waiting on Review.
   Nothing has been added yet. When it was last tried: <the reason the helper already sees>". The reason a person
   was given about a typed price is still never shown (0134). The send's own answer is unchanged.
4. **Only what is still waiting.** `GET /api/v1/batches?state=waiting` (or `decided`) lists only the helper's own
   batches with something waiting (or with everything decided), paged as before. Any other value is 400
   `bad_request` without repeating it. The connector's `dashboard_list_suggestion_batches` takes the same `state`.
5. **Limits written down once and held to the code.** DESIGN 9 has a "Limits and refusals in one place" table. The
   batches page size became named constants (`api.DEFAULT_BATCHES`, `MAX_BATCHES`). `/me`'s `max_body_bytes` and
   `requests_per_minute` are now described in `openapi-v1.json`.
6. **Tests** in `tests/test_helper_api_audit_0191.py`: every number the description and the connector tools state
   (entries, `why`, `request_key` and its pattern, receipt line, price, hints, shop label, both page sizes, body,
   daily limit) equals the code's constant; every `/me` limit is described and matches; every query value each GET
   reads is described and no other; the look-only words match on `/tables`, a refused send and the description; an
   unknown address and a wrong method get the new words, never repeat the method, and say nothing without a key; a
   table not given still answers like a missing one; outcomes for waiting, accepted, rejected, a failed Accept, a
   change and a receipt line, each holding no number but the row's own; `state` narrows, pages and refuses
   anything else without repeating it; and the connector passes `state` on. One older connector test gained a
   sample value for `state`.

## Why we chose it
- Each change makes what a helper already may know easier to read or harder to get wrong. None adds a route, a
  write, a table, a column or a part, and none touches private, money or health details.
- An assistant that reads "rejected" with no reason, or "pending" with a reason, tends to report the wrong thing
  to the household. A sentence written by the program is safer than one the assistant guesses.
- Limits that live in three places (the code, the description, the connector) drift unless a test holds them.
- "That table or record could not be found" for a mistyped address sent assistants looking for a missing table.

## What else we considered
- **A new route listing every suggestion across batches:** more to keep correct; `state=waiting` plus the batch
  detail answers the same question.
- **Telling a helper when a person pressed Undo:** the status already goes back to waiting, which is what 0164 built;
  saying more is asked below instead.
- **Building per-table scope now:** it only narrows access, but it is a new choice on a household screen, and the
  guide, `/me`, Review and the connector would all need to explain it. Asked below.

## What this costs us (the downsides)
- Two more places with words to keep in step (`outcome` sentences and the 404 and 405 words); the tests hold them.
- `outcome` is English only, like every other reply.
- A client that compared the old refusal sentences word for word would see new ones; the error codes are unchanged.
- The query-value test reads each route's source for `_int_arg` and `request.args.get`; a route that reads a query
  value another way would slip past it.

## How hard it is to undo
Easy. Drop `outcome`, the `state` filter and its tool argument, put the old sentences back, and delete the test file
and the DESIGN table. No data, table or migration changed.

## We should revisit this if
- A helper's assistant still misreports what happened to a suggestion: the `outcome` words need changing.
- A new route or limit is added without the description: the tests should already fail; if not, widen them.
- User 1 answers one of the questions below.

## Needs User 1
These would each give helpers more reach or change a household screen, so none was built.
- **Amend or withdraw a waiting suggestion.** Should a helper be able to take back, or replace, a suggestion of its
  own that you have not decided yet? It is a new write power, even if only over its own waiting rows.
- **A private-details grant.** Should one helper ever be allowed to read one private detail (for example, a price
  for a shopping helper)? Lane B drafted a narrow, one-read design. It could touch money and health, so it stays
  off until you say otherwise.
- **Choosing single lists instead of whole parts.** Today you tick a part (Stock, Pets). Would you like to tick
  single lists (Stock items but not Stock in and out)? It only narrows what a helper sees, but adds choices to
  Settings, Helpers.
- **Building on its own earlier suggestions.** Should a helper be able to point a new suggestion at one it sent in
  an earlier send that is still waiting? Today it must send them together.
- **Change then accept on Review.** Would you like to change a helper's suggestion before accepting it, rather than
  rejecting it and typing it yourself?
- **Saying "undone".** When you press Undo on Review, the helper only sees the suggestion waiting again. Should its
  `outcome` say you undid it? That tells the helper a little more about what you did.
- **A note when you reject.** Rejecting gives the helper no reason. Would a short optional "why not" box on Review,
  passed to the helper, help, or is it one more thing to fill in?
