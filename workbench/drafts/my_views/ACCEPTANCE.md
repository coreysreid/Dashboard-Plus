# Custom layouts and tables: acceptance checks

Planned 29 November 2026 for batch 25 item 147. These checks describe a
future build, not behavior claimed for the shipped app. Use only invented
records. Run each private case once with Show closed, once after its own
session-checked POST Show, then again on a fresh request and after browser Back.

| # | Set up and action | Expected household result |
|---|---|---|
| 1 | Arrange one shipped pet page with decision 0149, then create a custom dashboard page. | The per-list pet layout and new saved page have separate IDs and storage; neither rearranges the other. |
| 2 | Save a page with one declared pet-weight panel, then add two more allowed panels. Try a fourth. | One to three ordered panels save; the fourth is refused with the stated limit and no partial change. |
| 3 | Move, widen, hide, show and reset cards with keyboard buttons and scripts off. | Each change saves once, DOM/tab/print order matches the visible order, and reset restores defaults without changing records. |
| 4 | Save a fixed date range, then a relative last-three-months range. Advance the household day. | The fixed dates stay fixed; the relative range moves and is labelled as moving. Dates display in the household's order. |
| 5 | Correct a pet weight, delete it, Undo, then restore the data folder. | Source chart, saved view, equal table and latest-value words agree after each action; no saved values go stale. |
| 6 | Switch off a source module, then switch it on. Rename or delete the subject; create another with the old name. | The page uses a neutral unavailable card while off, restores the same stable ID when on, and never rebinds a deleted subject by name. |
| 7 | Upgrade or remove a chart declaration or a table column. Open an older saved layout. | Versioned migration maps only reviewed keys; unknown keys are held as unavailable, never interpreted as a new source. |
| 8 | At 320px, open a page with three wide cards, including one table. At 1280/1920px, reorder it. | One phone column, no document overflow; labels, caveats and equal table remain readable; desktop uses width without changing reading order. |
| 9 | Build a table from one allowed list; choose two allowed columns, one typed filter, one allowed sort and page size. | Preview names source, filter, order and as-of time; saved configuration revalidates against current declarations on each open. |
| 10 | Try an arbitrary column key, SQL text, joined list, formula, second filter, huge page size or mismatched filter type. | Each is refused without saving or echoing unsafe text; the builder offers only checked choices. |
| 11 | Filter and sort by a private or withheld column before and after a screen Show, even if that column is not displayed. | The persistent choice is unavailable in both states; row inclusion, count and order reveal nothing the source list would hide. |
| 12 | Build a table from a wholly private list or private subject; visit builder, saved list, Home, URL, search, export and helper read. | Each surface shows only a neutral card or source-permitted count. No title, subject, legend, link, row or error identifies the private record. |
| 13 | Press Show for a private view with a valid session token, then reload, use Back, open a new tab, and try a GET or invalid token. | Only the checked request reveals allowed details. No saved `shown` flag, URL parameter or cache reopens them. |
| 14 | Print a public view and table in A4 and Letter, then print a private view after screen Show. | Public print has source, period, units, caveat and equal table. Private default print stays closed; shown details require a separate explicit preview and **Print these details**. |
| 15 | Change a source list from shared to local, remove consent, or pair another computer. | A saved layout does not travel merely because its records may travel; no private subject ID or config crosses without a new explicit layout-sharing decision and consent. |
| 16 | Include one unknown amount, one empty period and mixed units in chart/table candidates. | Unknown is not zero, empty is not missed, units are not summed together, and source-specific completeness words remain. |
| 17 | Try saving a custom title/caption containing an ID or account number through screen, import and helper proposal. | First version has no free-text title or caption entry point; any later version must apply decision 0141's refusal before storing or echoing. |
| 18 | Edit, remove from Home, delete page and Undo where offered. | Each action names whether it changes the saved layout or deletes it; none edits or deletes a source household record. |

Core implementation must add versioned saved pages, a checked source/table
registry, renderer and print/privacy gates before these can pass. The existing
`core__page_layouts` covers only per-list record-card arrangement on the
29 November main branch; it is not the storage contract for a new custom page.
