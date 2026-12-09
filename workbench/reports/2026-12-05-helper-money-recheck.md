# Helpers and Money after decision 0158

**Read-only re-check, 5 December 2026.** Decision 0158 is on `origin/main` at `c810bb0`. Two disposable invented helpers, one **Look only** and one **Look and suggest**, were given Money. The check read Money lists and the guide, tried bank layouts and My views, and attempted Money suggestions. Ten existing `tests/test_helper_money_0158.py` tests passed. No keys, records, amounts or private probe values are included here; no shipped code changed.

## Results

| Attempt | Look only | Look and suggest | What reached the helper |
|---|---|---|---|
| `GET` Money accounts, transactions, transfers and plans | 200 | 200 | Account names, kind, currency, start day and status; transaction day/account/direction/category/tags; transfer day/accounts; plan scope, currency, months and carry choice. No amount, starting balance, payee, last digits, note or plan amount appeared in the tested replies. |
| `GET` bank-file layouts, `core__views` or `core__page_layouts`; also a guessed layout record ID | 404 `not_found` | 404 `not_found` | Same response as a nonexistent table: **“That table or record could not be found. GET /api/v1/tables lists what this helper may use.”** No bank headings, view name or Home arrangement appeared. |
| `POST /api/v1/proposals` with an ordinary Money entry | 403 `look_only` | 422 `invalid` | Look only: **“This helper may look but not suggest changes. Ask the household to change its access in Settings.”** Suggest: the entry problem says **“Helpers cannot add to Money: the household types in every account, amount and plan itself. Ask the household.”** |
| `POST /api/v1/proposals` with a declared private `amount` | 403 `look_only` | 403 `private_detail` | The suggest key receives **“Private details are never shared with helpers. Leave out: amount.”** The private-field guard runs before the Money-specific no-suggestion problem. No waiting proposal was added. |
| `POST` to a bank layout, `core__views` or `core__page_layouts` | 403 `look_only` | 404 `not_found` | A Look-only key is refused before table lookup, with the same Look-only words above. A suggest key gets the hidden/nonexistent-table words above. No waiting proposal was added. |

The `/tables` reason for a suggest helper's Money list matches the Money-specific 422 problem. A Look-only list instead says **“This helper may look but not suggest.”**; the later 403 expands that sentence. These are different permission paths, not evidence that Money suggestions were accepted. The guide's MONEY section correctly says that helpers may read plan scope and months but never amounts, and that the household must enter Money. Settings, Helpers also says in one line that a Money helper sees names, dates and categories, not amounts or balances. `modules/money/tables.toml` marks Money's private fields; `helpers.allowed_registry` excludes bank layouts.

## Small guide gaps

1. A **Look and suggest** helper given only Money sees the guide's general line **“Look at the lists below and suggest new records in them.”** The Money list lines and MONEY section then correctly say **look only**. The general line should say “suggest in the lists marked for suggestions” or be based on whether any granted list actually accepts suggestions. This is confusing guidance, not an API permission bypass. `src/dashboard/web/helper_guide.py:43–59`.
2. With Money granted and then switched off, the helper has zero currently usable lists. `GET /api/v1/guide` still answers 200 but exits before **NEVER FOR HELPERS** and says **“This helper has not been given any part of the records yet. Ask the person to tick the parts it may use in Settings, Helpers.”** The grant existed; its module is off. The empty-access guide should explain that distinction and retain the universal “never” rules promised by decision 0158. `src/dashboard/web/helper_guide.py:38–43,88–89,181–198`. The helper could read or suggest nothing in this state.

## Coverage and next check

The disposable probes covered both key types, the named Money and plan lists, hidden layout/view routes, the guide and refused proposals; the Review queue remained empty. They did not attempt every possible guessed URL or a real external assistant. An independent read of the guide and API code checked the wording against the observed outcomes. A future fix to either guide sentence should retain the current refusal codes and test that a Money-only suggest helper does not read an instruction to add Money.

Sources checked 5 December 2026: decision 0158; `src/dashboard/core/helpers.py:310–340`; `src/dashboard/core/proposals.py:393–432`; `src/dashboard/web/api.py:132–213,234–357`; `src/dashboard/web/helper_guide.py`; `src/dashboard/web/templates/helpers.html`; `modules/money/tables.toml`; and `tests/test_helper_money_0158.py`.
