# A simple table the household builds

Batch 25 item 147, planned 29 November 2026. This is a contract for a future
builder, not a shipped screen. It adds a table card to a household-built page
using **one existing list**. The source list still owns which records, columns,
words and permissions are valid. No cross-list join, formula or SQL is offered.

## The household's steps and exact words

1. **Add a table** → **Which list would you like to use?** Offer switched-on
   lists that the household may open. Each choice says the ordinary list name
   and part of the app. A whole private list is called **Private list** until a
   session-checked **Show choices** press. Never put a private subject, row
   name, field value or filter value in the chooser, URL or browser title.
2. **Which columns?** Start with that list's declared public `labels.list`
   columns in its declared order. Offer only keys the source renderer can
   already show, at most six; require one. The household can put them in order
   with **Move earlier** and **Move later** buttons. The preview uses the source
   labels, units, dates, link words and Show buttons, never a copied value.
3. **Narrow the rows?** Offer **All rows** or one typed, declared filter. The
   first release permits one `equals` filter on a non-private choice or
   boolean field, or one `on_or_after` or `on_or_before` comparison on a
   non-private date field. A fixed date must be a real day in the app's
   supported date range and any narrower bounds declared by that source.
   Give only the source's choice keys and household-facing labels; accept a
   real date in the household's date order and store its normalized date.
   No free-text expression, substring query, regex, arbitrary comparator,
   second condition or filter on a private/withheld field is saved.
4. **Put in order** offers one of the selected, readable column keys and
   **A to Z / Z to A** or **earliest first / latest first** as appropriate.
   Ties use permanent record ID for a stable page order. No sort on an
   unselected private field, an inferred value or a hidden column. Choose
   **Rows per page: 10, 25 or 50**; default 25. Every page keeps its column
   headings, filter words, sort words and **Page n of m** only if the source
   permits the total count. A private source that permits only a count shows
   its allowed count and no row previews before Show.
5. **Preview table** shows the list, source, chosen columns, filter, order and
   one page of current accepted records. **Save table** adds the card to this
   dashboard page. **Edit table** changes configuration only; **Remove table**
   removes the card, never source records. The builder never offers a free
   title, caption or note field. A generated neutral title is used for a
   private table while closed.

Empty states are distinct: **No records in this list yet.** when the source is
empty, and **No records match this filter. Try All rows or another choice.**
when records exist but the filter selects none. A blank cell says **Not filled
in** where the source permits it; a recorded numeric zero remains `0` with
its unit. A missing date never becomes today, overdue or missed. Dates display
in the household's order and are sorted by stored date, not display text.
Amounts with different units stay in separate rows; this builder does not
total them. A Stock amount is the source's current batch-backed amount, not
an old saved snapshot.

## Saved configuration, with an invented example

Store configuration, never rows, rendered HTML or a private value. This
example is illustrative and uses the shipped Stock item keys; the core needs
to validate the source and field eligibility before it may save it:

```json
{
  "schema_version": 1,
  "card_id": "example-table-1",
  "kind": "table",
  "source": {"module": "stock", "list": "stock__items", "declaration_version": 1},
  "columns": ["name", "category", "quantity", "unit", "expires"],
  "filter": {"column": "category", "operator": "equals", "choice": "pantry"},
  "sort": {"column": "name", "direction": "ascending"},
  "page_size": 25
}
```

The real card ID is random. Column, filter and sort values are stable keys,
never household text, SQL fragments or list labels. A declaration version
stops an incompatible saved table until a checked migration maps each key;
matching a replacement field by its displayed name is forbidden. The
layout/page record may refer to this card ID and arrange it with decision
0149's ordinary Move, Hide, Width and Reset controls. Hiding a card changes
only the page, not the saved table or source records. A new module field does
not appear without the household choosing it.

## Privacy and sharing boundary

- Revalidate list enablement, the source's current permissions, every column,
  predicate and sort key **on every preview, save, page, print and export**.
  A filter or sort on a private field can reveal it through row membership or
  order even when the field itself is hidden. Refuse persistent private or
  withheld filter and sort keys even after a screen Show; a momentary reveal
  cannot authorize a lasting layout choice. Refuse that saved configuration;
  do not silently drop the predicate and show a broader table.
- A wholly private list (decision 0121) has no ordinary read view. The saved
  card, Home, My pages list, builder, hidden-card list, URL, accessible name,
  page source, search and default print use **Private table · Show details**
  or a count only where the source explicitly allows `counts_only`. Never
  infer a count from a failed filter. Its rows appear only in the response to
  a session-checked POST **Show details**, with `Cache-Control: no-store`.
  `?show=1`, reload, Back and a saved `shown` flag do not open it. A private
  field in an otherwise ordinary list keeps its source Show button; ordinary
  HTML and ordering must not contain the value before that press.
- The saved table is local to this computer by default. The underlying
  records keep decision 0140's sharing choices; a table cannot cause an
  **Only on this computer** list or detail to travel. Its configuration may
  identify a private source even if it holds no values, so moving layouts to
  another computer needs a separate household consent and a filtered sync
  contract. No helper, notification, export or sync copy gains this table's
  rows by default. A paired member lacking a source sees a neutral unavailable
  card, not a local-only subject's name.
- A source switched off, removed or hidden by a tightened sharing choice
  stops rendering its rows at once: **This part is switched off or unavailable
  here. Its records have not been removed.** Keep its configuration so it can
  return if the household later permits it; never substitute a same-name
  list or subject. A deleted source record disappears from the table on the
  next render; Undo restores it according to the source's own rules.
- A screen Show does not carry into print. Default print has the neutral card
  or allowed count. A future **Print these details** needs a separate preview
  naming exactly which private table and fields will appear on paper; until
  that flow exists, private rows do not print, even if shown on screen.

## Pagination, phone and print

Read a consistent snapshot of accepted, undeleted source records, apply the
source's visibility rules, then the one allowed filter, stable sort and page
limit. A correction, deletion, Undo, source switch or changed sharing choice
invalidates the preview and recomputes all pages. A page number beyond the
new last page returns to the last valid page with **The table changed; this is
the last page now.** Never show stale rows from a cached layout.

At 320px, show each row as a labelled stack in the chosen column order with
the same link and Show controls as the wide table. Keep the heading, filter,
sort and page controls ahead of the rows; no sideways document scroll and no
colour-only meaning. Keyboard focus and screen-reader order follow the same
order as the visible cards. A wide screen uses a semantic table with `<th>`
headers and scope; a row stack repeats each header label. Both have the same
values and empty words.

**Print table** first says the list, as-of day, filter, sort and row scope.
For a public table, print every matching row with repeated headings across
pages, source units and the same empty words. If the result exceeds a bounded
print limit (proposed 500 rows), say **More than 500 rows match. Narrow the
table before printing.** and print none; never silently truncate. A4/Letter,
monochrome and 320px equivalents retain labels and links as readable record
names rather than bare IDs. A hidden card remains out of a page print unless
the household opens **Print table** directly; that action still applies the
privacy gate above.

## Refusals and checks before promotion

Refusal words do not repeat a rejected value:

- **That column is not available in this list. Choose one shown by the list.**
- **This filter could reveal a private detail. Choose a field shown without
  Show.**
- **This order could reveal a private detail. Choose a shown column.**
- **This table cannot be shown here now. Check the source list and sharing
  choices.**

Acceptance checks: saved public Stock pantry table and source list agree
after Stock in, Count this batch, Stock out, correction, deletion and Undo;
filter returns no rows without saying zero; blank and numeric zero differ;
an ambiguous typed date asks for the household's order; a long list pages
stably with no repeated or skipped record; the same data and labels appear
at 320px, desktop and A4/Letter. Tamper with saved column/filter/sort keys,
private list identity, private field, page size, source version and module
state: every path refuses or closes without revealing a value, row name,
membership or order. Test Show with and without the session token, GET and
query-string probes, browser Back/reload, default print, export, helper API,
sync change log and a second member with tighter sharing. A filtered table
must not become broader after a permission change.

Sources checked 29 November 2026: `modules/stock/tables.toml` and
`modules/stock/labels.toml` for the example keys; decisions 0121, 0123, 0140,
0148 and 0149 for private Show, sharing, read-first cards and arrangement;
`docs/DESIGN.md` section 5 for typed columns, `counts_only` and `show_when`.
No external household fact is asserted. Core work and promotion gates belong
in `NOTES.md`; this file changes no shipped behaviour.
