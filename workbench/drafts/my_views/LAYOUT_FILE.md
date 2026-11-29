# Saved page layout contract (proposed)

Batch 25 item 147, drafted 29 November 2026. This describes the **configuration** a household would save for one of its own dashboard pages. It is not a shipped file format. Decision 0149 already stores order, hidden state and width for an existing kind of record page in `core__page_layouts`; it does not store the cards a household chose, a table's columns, or a new page. Decision 0153's proposed Home arrangement was not on `main` when this contract was drafted. A custom page must use a distinct page kind and leave those existing layouts alone.

## One bounded example

This is an illustrative, invented snapshot. Source keys and `source_version` require a checked registry in the core before they can be accepted. The invented UUID identifies a pet record, never its displayed name. A saved file contains choices, **not** the chart points, table rows, a rendered page, or a cached private value.

```json
{
  "schema_version": 1,
  "page_id": "page-demo-001",
  "page_kind": "custom:page-demo-001",
  "title_key": "my_page_1",
  "home_link": true,
  "cards": [
    {
      "card_id": "card-demo-001",
      "kind": "chart",
      "source_key": "chart:pets__weigh_ins",
      "source_version": 1,
      "subject": {
        "table": "pets__pets",
        "global_id": "00000000-0000-4000-8000-000000000042"
      },
      "options": {"range_key": "3m", "unit_key": "kg"},
      "width": 2,
      "hidden": false
    },
    {
      "card_id": "card-demo-002",
      "kind": "table",
      "source_key": "table:pets__weigh_ins",
      "source_version": 1,
      "subject": {
        "table": "pets__pets",
        "global_id": "00000000-0000-4000-8000-000000000042"
      },
      "options": {
        "columns": ["day", "weight"],
        "filter": {"column": "day", "operator": "on_or_after", "date": "2026-08-01"},
        "sort": {"column": "day", "direction": "descending"},
        "page_size": 25
      },
      "width": 1,
      "hidden": false
    }
  ]
}
```

`page_id` and `card_id` are random opaque IDs assigned on creation; their human-readable demo values above are only examples. The app chooses a neutral `title_key` such as **My page 1**. Version 1 has no free title, caption, formula, URL, SQL, HTML, file path, saved result or name-shaped subject label. A future rename field needs decision 0141's refusal-without-echo check and a private-name review on every input path. The array order is the screen, keyboard and print order. A hidden card stays in the array so **Show this card** can restore it in place.

## What each field means

| Field | Rule |
|---|---|
| `schema_version` | Required integer; version 1 only until a tested migrator is added. An unknown future version is kept unread, never guessed into a current page. |
| `page_id`, `page_kind` | One generated page identity; `page_kind` is derived as `custom:<page_id>`, not accepted independently from an import. IDs are never reused after delete. |
| `title_key`, `home_link` | Program-generated neutral title and whether Home offers a link. Neither changes source records. A removed Home link leaves the saved page available under My pages. |
| `cards[]` | Ordered, page-local card IDs; checked kind, registered `source_key` and declaration version; optional subject's permanent `global_id`; source-permitted options; width 1–3; hidden flag. No card can name a source from another installed household by a local row number. |
| `options` | A closed, kind-specific set of registry values. The table example's columns, filter and sort are validated against the one selected list; details belong in `TABLES.md`. Unknown keys are refused rather than becoming a query or label. |

The first build should cap a household at **five** custom pages and **three** cards per page, matching [PLAN.md](PLAN.md)'s existing one-to-three-panel limit. A table card has at most six columns, one source list, one filter and one sort key, as in [TABLES.md](TABLES.md). These are product limits to test at the boundary, not a claim that the core enforces them today. Ask the household to remove or reuse a page when a cap is reached; do not silently drop a card during save, restore or migration. If a future version changes a cap, its migration must retain over-limit old pages read-only until a person chooses what to remove.

## Save, change, remove and restore

1. **Add a page** creates an opaque ID and a neutral title. Adding a card first previews its live source; **Save page** commits only validated configuration. A new page is not placed on Home without the household choosing that option.
2. **Arrange** changes array order, `hidden` and `width`, with the same plain Move earlier/Move later/Hide/Width controls and audit as decision 0149. An implementation may reuse `core__page_layouts` under `custom:<page_id>` for these three placement facts, but then the saved-page definition and placement rows must commit together. A portable snapshot combines them into the one ordered array above; neither store may silently override the other.
3. **Remove from Home** changes `home_link` only. **Delete page** asks first, removes this configuration and its layout rows atomically, and never deletes the source records. **Undo** restores the same generated IDs and positions while the deletion remains undoable. A later new page gets new IDs.
4. **Restore or migrate** validates the whole object before writing any part. It rejects duplicate IDs, mismatched `page_kind`, unknown kinds, unregistered option/column keys, extra fields, invalid widths, excess counts and malformed IDs with a calm **This saved page needs review** message. It keeps an unreadable original in a local recovery copy; it never executes a filter or renders a private name from it. A version migrator maps old registered source keys explicitly and records what changed. It never binds a renamed source to a different list just because its label matches.
5. A source module switched off or its declaration removed leaves a neutral placeholder and keeps the card's position. A deleted subject leaves **The record this card used is no longer available** and offers **Choose another record**; no same-name replacement occurs. A changed source version without a declared migration pauses that card for Review. A correction, Undo or changed record appears through the source renderer at next view, with no stale data in this file.

The default private location is the app's own local data folder, under the same backup and restore rules as other household configuration. Version 1 creates no separate user-managed JSON export or helper write route. If a later export includes the snapshot, it must label that layouts can reveal which modules, subjects and private lists the household uses, even though values are absent.

## Screen, paper and sharing rules

- At 320px, every card becomes one column and follows array order; `width` is retained for wide screens. The title, source period and caveat precede a chart; the equal table remains reachable without horizontal document scroll. A hidden card is listed by a neutral title under **Hidden on this page**. The phone must not use drag as the only arranging control.
- Print follows the same order on A4 and Letter, one card after another, with source, period, units, caveat and the full equal table. Move/Edit/Show controls do not print. Private cards are neutral or count-only by default, even if the screen was shown earlier. Printing private detail needs a separate explicit preview and confirmation; [PLAN.md](PLAN.md) and [NOTES.md](NOTES.md) leave this as core work.
- The file and page link are **Only on this computer** by default. Decision 0140's choice to share a source record does not also share a page that identifies the subject or source. A future page-sharing choice needs its own consent, a per-card check against current source sharing, and safe behavior when consent is withdrawn. A paired member must never receive a card reference to a list or record withheld from that member. The destination sees a neutral unavailable card if its module is absent, not a copied private title.
- A private card's closed title, chooser option, Home link, hidden-card list, URL, normal HTML, browser history, helper response, default print and error state must not reveal subject or detail. Reveal uses the underlying source's session-checked POST **Show**, with `no-store`; nothing in this file persists a revealed state. A `counts_only` source keeps the same limit when placed on a custom page.

## Core work and acceptance boundary

The core needs a registered, versioned source catalogue; an atomic saved-page definition store; a validator and migrator for this contract; a builder and page route; and, if it reuses decision 0149 placement rows, a single save/undo boundary for definition plus order. It must apply source permissions again at render, print, restore and any future sharing step. The exact table keys and operators are specified in the companion `TABLES.md`; no raw column name from a saved file becomes SQL or a visible private label without validation. [ACCEPTANCE.md](ACCEPTANCE.md) should exercise corrupted files, duplicate IDs, switched-off modules, deleted subjects, changes in sharing, phone reflow and default-closed print before promotion.
