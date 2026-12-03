# Promotion checks for layered site planning

Checked 2 December 2026. Use only `example.toml` or other invented records. **Draft** checks can be run with existing generic module screens; **core** checks specify work Lane A would need before making a calculated capability claim. A passing draft load is not a safety assessment.

| # | Gate | Check and expected result |
|---|---|---|
| 1 | Draft | Load beside all shipped modules and separately with People and Stock switched off; `load_module` reports no problems and `next_migration_sql` returns `None`. A name-only capability saves in both cases. |
| 2 | Draft | Load the complete invented `example.toml` without a missing link or duplicate Stock item; the four printed table counts match `SCENARIOS.md`. |
| 3 | Draft | A capability saves with only its name. Blank state, check date and scenario remain blank, not “available” or “ready.” |
| 4 | Draft | A scenario saves with only its name; duration, demand, owner and follow-up are optional. An empty scenario does not say it covers a period. |
| 5 | Draft | A support row links one existing Stock item to one capability; opening the link shows the same item and does not copy or change its Stock count. |
| 6 | Draft | An invalid Stock/People link is refused without creating a partial plan. With either optional module switched off, its picker is unavailable, its saved link is not silently replaced and a name-only capability still works. Deleting a linked record follows the declared `on_delete` rule visibly. |
| 7 | Draft | A demand rate is entered with its unit and scenario/capability links. The form refuses a missing amount, unit or link. Helper suggestions are disabled; an import path must apply the same rule or be unavailable. |
| 8 | Draft | The basic capability stays useful if the household never adds demand, resupply, verification or dependencies. First-use screens do not show mandatory professional fields. |
| 9 | Core | With two supporting items in the same unit and one reserve, a scenario calculation uses eligible quantities once, shows the arithmetic and source records, and keeps a missing or incompatible unit as **unknown**, not zero. |
| 10 | Core | A change to Stock amount, drinking-water flag, batch use-by date or place invalidates any earlier confirmed capability answer that used it. Show what changed and let the person review it again. |
| 11 | Core | A backdated Stock out cannot make a future-purchased batch look available earlier. Reuse the Stock chronology correction from the module review before using old balances for a scenario. |
| 12 | Core | A demand rate or reserve larger than the available amount does not produce negative days or a green result. Empty duration and missing rate show **not calculated**. |
| 13 | Core | A capability dependency chain shows the affected records and an alternative in words; a self-link or cycle is refused or called out, never hidden by a traversal. A broken link is visible after module-off or deletion. |
| 14 | Core | A resupply lead time and order state do not assert that an order was placed or arrived. A proposed reorder point names the chosen rate, lead time and buffer, with unit and date. |
| 15 | Core | One person can record a verification event and its source, choose a new current state, then Undo. A changed supporting record or elapsed review date marks that state for review; it does not silently switch to safe/unsafe. |
| 16 | Core | A practice finding can become a follow-up with one owner, due date, completion event and retest. Marking it done cannot omit its done day, and a backdated correction keeps history. |
| 17 | Core | Names and status choices are ordinary fields in this draft; the default sheet may print them. All eight lists start Only on this computer, subject to a later explicit household sharing choice. The `sensitive` notes stay closed in ordinary lists, Home, search, helper API, ordinary export and print. A future private status or custom field must also protect its title, count, row membership and sort; Show closes on reload and printing such detail needs separate consent. |
| 18 | Core | A4 and Letter offline sheets show the chosen scenario, current record date, key resource paths, roles, unknowns, exclusions and a printed-on date. They never print access codes or imply qualified approval. |
| 19 | Core | A household can add or retire one typed custom field without losing earlier rows; field IDs, units, privacy, history, export, import and migrations remain stable. A formula cannot read a private field without the same Show/consent boundary. |
| 20 | Core | At 320px and by keyboard/screen reader, the simple path is short; deeper sections open only by choice and the text answer comes before any chart or diagram. |

Before promotion, rerun the module and example tests plus a live first-use walk. Check one printed sheet and one disconnected reopen on the intended computer. The draft has a Mark done action on a follow-up; it has no calculated cover, dependency traversal, custom-field builder or action that creates a follow-up from a practice run. Those remain core gates, not purported draft passes.

`python -m unittest discover -s workbench/drafts/site_capabilities -p 'test_reference.py' -v` checks a separate proposed water/dependency calculation. Those 15 tests are evidence for a possible Lane A implementation, **not** proof that the current module or app calculates cover or traverses dependencies.
