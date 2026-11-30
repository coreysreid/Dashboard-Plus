# Core needs for My views

Checked **29 November 2026**. [PLAN.md](PLAN.md) designs household-built dashboard pages and tables, not shipped screens. Decision 0148 ships read-first record cards and 0149 ships `core__page_layouts` for arranging existing per-list record pages. Those rows hold page kind and existing card positions, not a new page's chosen sources, filters or columns. Decision 0153's Home arrangement is in an open Lane A pull request at this check; compare its merged form before promotion. The generic dots, bars, calendar and timeline declarations already calculate individual source pages. The core still needs a checked registry of those declared view identities and permitted options; a versioned saved-page table containing configuration only; a bounded, checked one-list table registry; builder, saved-page, Home-card, reorder and print UI; live rendering and equal tables from the source calculation; and neutral handling when a module, declaration or subject goes away. A number with change is available only where a source already declares change words. The water breakdown needs an explicit registry contract before it can be selected.

Private views need a new composite privacy boundary: a closed title, subject, chooser, Home card, URL, ordinary HTML, print and export must reveal no more than the underlying source before a session-checked POST Show. Existing per-source Show cannot simply be replaced by a saved `shown` flag. The first version has neutral page titles, source-generated public card titles and no free text; a later title or caption input would need decision 0141's fraud-grade refusal without echo as well as the private-name guard. A separate private-print confirmation is needed before printing shown detail; default print stays closed. Decision 0140's household sharing choices filter records, while a saved view's layout may itself identify a private subject, so layout sync needs a separate decision and consent. Keep layouts local for the first build. There is no arbitrary formula, SQL, cross-list arithmetic, cause label, mixed-unit sum or automatic health/safety verdict in this proposal.

The proposed [LAYOUT_FILE.md](LAYOUT_FILE.md), [TABLES.md](TABLES.md), [SCREENS.md](SCREENS.md) and [ACCEPTANCE.md](ACCEPTANCE.md) spell out the file, UI and failure gates. In particular, filtering or sorting on an unreadable private column can leak its value through which rows appear or their order; the core must reject that choice before Show and revalidate it on every render. A saved layout must not travel just because the underlying records may travel. This draft has not run a browser or real-device test. Lane A should run the acceptance sequence, then check an actual 320px device, keyboard and screen reader before promotion.

## After the shipped My views check, 30 November 2026

Decision 0155 has now shipped. The item 150 live check is in
[`2026-11-30-my-views.md`](../../reports/2026-11-30-my-views.md). It confirms
the proposed versioned JSON file and neutral generated page titles above are
**draft choices**, not the shipped storage or name rules: the core saves a
typed, fraud-guarded view name in `core__views` and allows three panels.

- **Private name boundary:** A household can type a name that identifies a
  private-dose view. Ordinary Home, My views, page and print then show that
  name before Show, although the private rows stay closed. The core needs a
  neutral closed name wherever a view has a private panel, or an explicit
  reviewed disclosure choice. It must recheck after a panel or sharing choice
  changes, across Home, list, URL/link text, page, print and helper-facing
  descriptions. Fraud-grade-number refusal does not resolve a sensitive
  name.
- **Car running costs:** The household can see odometer readings and service
  estimates, but quotes are not payments and no vehicle-linked paid-cost
  source exists. The core would need a confirmed vehicle-cost record or an
  explicitly linked Money out source, currency and refund treatment, plus
  a permission-safe view declaration, before offering **Running costs**.
  Do not total estimates as though paid.
- **Things due this month:** The table builder filters one source list by
  relative day windows, such as next 30 days or earlier. It cannot select
  the household's exact current calendar month or combine due dates across
  modules. The core would need a local-month boundary filter and a reviewed
  cross-list due source with source-specific privacy, wording and sort rules.
  Keep the present one-list table labelled by its actual filter.
