# My own views, built from records already shown

Batch 24 item 133, extended for batch 25 item 147 on **29 November 2026** against decisions 0109, 0119, 0124, 0126, 0123, 0134, 0140, 0148, 0149 and the shipped declarations. This is a screen and data contract, not a built feature. A household chooses *which existing picture or list* it wants near the top of Home or on a saved dashboard page; it does not write a formula or decide how a source column is measured. Every picture has the same words and data table as its source page. The new [layout file](LAYOUT_FILE.md), [simple table](TABLES.md), [screen flows](SCREENS.md) and [acceptance checks](ACCEPTANCE.md) make the extension concrete.

Decision 0148 now ships read-first record cards. Decision 0149 now ships **Arrange this page** for all records of one list, stored in `core__page_layouts`. It changes placement, hiding and width of those existing cards; it does not create a saved dashboard page, a new renderer or a table. This draft gives those new concepts their own checked contract. Here a **view** is one source card; a **page** holds one to three such cards, including a table card. [SCREENS.md](SCREENS.md) owns the proposed navigation and save words. Home arrangement under decision 0153 was still an open Lane A pull request when this extension was drafted, so promotion must compare against its merged behavior and reuse its card controls where they fit.

## What the household does

1. From Home, choose **My pages**, then **Make a page** and **Add a card**. The first question is **What would you like to see?** with source-owned choices such as **Rex's recorded weights**, **Food put out for Rex**, **Garden jobs done**, or **This month's feeding calendar**. The chooser lists only switched-on sources the household may open. Before a session-checked POST **Show choices**, a private source appears as one neutral **Private view** choice, with no subject list or count unless that source expressly allows `counts_only`. It never identifies who takes medicine.
2. Choose the subject if the source has one, then **How to show it?**. Offer only shapes the source declaration already supports. For Rex's weigh-ins, that is **Dots**, **Dots with a line between nearby readings**, or **Latest weight and change**. For feeding, it is **Bars by day, week or month** or the declared calendar. A line, measure, unit or calendar state cannot be supplied by typing it. Periods are the declared ranges or a checked date/month selection; a bar's unit is one of its recorded units, never a mixture. A fixed date range stays fixed; **Last 3 months** moves with the household's day and is labelled as such.
3. **Preview this page** shows each card's plain heading, subject, time span, units, coverage and caveat above the picture. **See the same values as a table** is available without the graphic, including each empty or incomplete period. A missing record reads **Nothing recorded in this period**, not zero or missed. Choose **Add another card** for up to three separately labelled source cards; each keeps its own unit, scale and table. Then choose **Yes, show on Home** or **Keep under My pages** and **Save page**. Rearranging changes order only; it never changes records or an existing source chart.
4. Home shows one saved-page card with a short text answer and **Open page**. It has **Arrange this page** and **Remove from Home**; removing the card does not delete its configuration or any household record. **Print this page** opens a preview that includes each source card's date span, source, caveat and equal table. Print uses the same values as the screen; a private card stays closed unless the household deliberately follows the private-print flow below.

Exact empty source choice: **No views to add yet. Turn on a part of Dashboard Plus and record something, then come back.** A switched-off source card says **This part is switched off. Its records are kept; turn it on to see this page again.** A deleted subject says **The record this card used is no longer available. Choose another record or remove the card.** Never substitute a record with the same name.

## The bounded choices

A simple table is a separate bounded card type, specified in [TABLES.md](TABLES.md). It chooses one checked source list, visible columns, one typed filter and one allowed sort. Its filter and sort cannot use a private value that the household could not already read before Show. Saved pages and layouts are versioned configuration, specified in [LAYOUT_FILE.md](LAYOUT_FILE.md); they contain no copied record values.

| Source declaration | Safe household choice | Refused or unavailable choice |
|---|---|---|
| `chart.kind = "dots"` (0109) | The declared subject and x/y, allowed range and unit. Pet weights may also show the declared gap-broken line and recorded change words (0119). | A line where not declared, a fitted scale not declared, a health target, moving average, or a second pet on the same axis. Vehicle readings remain observations; no distance travelled is inferred. |
| `[[tables.*.bars]]` (0124) | The declared bar key, measure, allowed day/week/month, subject, optional single unit and source caveat. | A sum for a count declaration; adding pouches to grams; summing dose amounts; showing a money amount before Show; comparing a partial month with a full one as if equal. |
| `[tables.*.calendar]` (0119 and later) | One declared month, subject choice and fixed looks/legend; the same day list in words. A due date remains due, never done. | New colour meaning, a red missed day, an invented repeat or arbitrary state mapping. A blank day says only that no entry was recorded. |
| `[[tables.*.timeline]]` (0126 and later) | A **What happened** list panel for one declared subject, with the existing newest-first paging and day summaries. | A cross-subject feed, guessed cause, private detail before Show, or a future due date presented as an event that happened. |
| Number with change | A small **Latest recorded weight** card only where the dots declaration already has `change = true`, using its exact previous-reading words and unit. | A general arithmetic builder, percentage claim, speed or value inferred between readings, or a number from a source that has no change rule. |

Only accepted, undeleted records count, under the original source's local-day and correction rules. A saved source card is a reference to a declared renderer, not a copy of its calculations. When a declaration disappears, changes version or fails its checker, that card stops with the neutral explanation above. Do not silently repurpose its key. The water composition page is useful, but it is a special calculation rather than a declared `chart`; adding it to this builder needs its own reviewed source contract. Item 132's two-measure comparison also needs its own evidence gate, not an unguarded choice here.

## What is saved, and what stays closed

Save one generated page ID, schema version, neutral title key, Home-link choice
and one to three ordered cards. A card holds a checked source identity, its
permanent subject ID if needed, allowed period and unit choices, and its
placement. A table card instead holds one checked list, selected visible
columns, one typed non-private filter and one non-private sort, as specified in
[TABLES.md](TABLES.md). [LAYOUT_FILE.md](LAYOUT_FILE.md) gives the complete
configuration and migration rules. The first version offers no free title,
note or caption field. A later text field would need decision 0141's refusal
without echo on every entry path. Do not save chart values, rows, pre-rendered
HTML, medicine or person words, formulas, SQL or unchecked column names.
Revalidate source and sharing choices at every render. Pages stay on this
computer; source-record sharing does not authorize layout sharing.

A private source on Home, the builder, My pages, an address, ordinary HTML and
default print has a neutral title such as **Private view · Show details**, or a
count only when its source permits `counts_only`. If any card is private, the
closed page title is neutral too. A private card's title, subject, legend,
links, row membership, order and table must not reveal a value. Show is a
session-checked POST for that response, never a URL flag or saved state;
reload, Back and Home revisit close it. A hidden private card has the same
neutral label. A custom page adds no helper, notification, export or sync
payload in its first version. The underlying records keep their existing
sharing choices and may still be unavailable to another member.

**Print** defaults to closed private cards even after a screen Show. Printing
shown private details would need a separate preview naming exactly what will
be on paper and a **Print these details** confirmation; until built, print
only source-permitted counts or neutral placeholders. Public print includes
source, period, units, caveat, legend and equal table, without controls.

## Sketches in words

**Desktop:** My pages lists saved pages and offers **Make a page** and **Make a
table**. The builder asks for source, subject, picture or columns, period or
filter, then previews the answer, graphic and equal table. On a saved page,
**Arrange this page** offers keyboard Move earlier/later, Hide/Show and widths
1–3. The visible, DOM, focus and print order agree. On Home, one saved page is
one card linking to that page; arranging this Home card does not reorder its
inner cards.

**Phone, 320px:** one column: **My pages → Make a page → Choose source → Choose
picture or columns → Choose period or filter → Preview → Save page**. The text
answer, period, unit and caveat precede a compact graphic. A simple table uses
labelled rows with no document-wide sideways scroll. A private card has one
prominent Show button and no name-shaped teaser. Edit and Move controls wrap
and work without drag.

**Print:** a public page names its generated title and each card's source and
range, then the chart or table and the same values in an equal table. A declared
line keeps its observation caveat. A4/Letter continuation pages repeat table
headings. No Edit, Show, Move or Open links print; monochrome retains labels,
shapes and the equal table.

## Build order and checks

1. Build a source registry from checked declarations only; stable declaration IDs and version/migration handling must be defined before saved pages. List allowed shapes, measures, date ranges, units and filters from each declaration, not user input. Test a switched-off, removed and renamed declaration.
2. Add a local saved-page record and builder with one known public card (Rex's weight) first. Live-render through the source's chart/data-table path, with a single consistent records snapshot. Correct a reading, delete it, Undo and restore: source page and saved card must agree exactly. Test one reading, same-day readings, a gap, no readings, wrong unit, a household date boundary and a fixed versus moving range.
3. Add the declared bars and calendars without changing their meaning. A feeding in pouches stays separate from grams; one unknown amount is counted but not zero; a blank calendar day is not missed; a due Garden job never appears done. Test current-week **so far** words and the equal table at 320 px and desktop.
4. Add private sources only after a route-by-route leak audit: builder, saved list, Home, page, URL, search, print, export, helper API, sync change log, cache and browser Back. Test Show by POST with and without the session token, no-store, no-script fallback, reload and a private title. Confirm there is no free-text title or caption path for a full card/account number, code or ID detail; any future one must refuse such input without echo. A hidden module or subject never leaks through an error or fallback.
5. Add reorder and print with a keyboard and screen reader. Test VoiceOver/TalkBack where a phone app eventually ships, desktop screen readers now, large text, light/dark/high contrast, A4/Letter print and a page with three saved cards. The chart's summary, accessible table and links must name the same periods and values.

## Evidence and limits

Internal sources checked **29 November 2026**: decisions [0109](../../../docs/decisions/0109-first-charts.md), [0119](../../../docs/decisions/0119-calendars-and-trends.md), [0124](../../../docs/decisions/0124-bars-over-time.md), [0126](../../../docs/decisions/0126-one-timeline-on-a-records-page.md), [0123](../../../docs/decisions/0123-private-calendars-record-link-and-show-by-post.md), [0134](../../../docs/decisions/0134-privacy-review-of-0119-to-0133.md), [0140](../../../docs/decisions/0140-sharing-permissions.md), [0148](../../../docs/decisions/0148-record-pages-read-first-on-a-wide-grid.md) and [0149](../../../docs/decisions/0149-arrange-this-page.md), plus `modules/*/tables.toml` and the existing [chart drafts](../charts/INDEX.md). The example names and page choices are illustrative; no custom-page renderer, persistence or print gate exists yet. No external health or safety fact is asserted.
