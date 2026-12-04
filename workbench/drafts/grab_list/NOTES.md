# Core work for a household grab list

Shipped schemas and fictional examples checked 3 December 2026. This draft is an integration specification, not a loadable module: the core has no ordered cross-module grab-list rows, source-change review or consent-based print preview yet. Home layout, Documents, Medical and Stock already share `stock.places` (decision 0054). **No place migration is needed for this list.**

| Proposed row source | Exact shipped field or link | What the list may show |
|---|---|---|
| Person | `people.people` | Chosen person's name. Never copy a private detail. |
| Pet | `pets.pets`; optional `owner` → `people.people` | Pet name. Owner is context, not an automatically assigned carrier; there is no pet place field. |
| Kit | `medical.kits.place` → `stock.places` | Kit name and reviewed full place path. Do not copy check notes. |
| Document | `documents.documents.place` → `stock.places` | Document title and reviewed original-paper path, hidden on the default printout. `documents.documents.copies` → `documents.copy_places` names copy locations and must never replace the original path. Do not copy identifiers or notes. |
| Stock item | `stock.items`; optional `place` → `stock.places` | Name and a reviewed place suggestion. Batches in `stock.batches` can have their own places, so an item name alone cannot determine which batch to take or where to find it. |
| Recorded way out | `home_layout.exits.place` → `stock.places` | Optional plan reminder chosen by the household. It is not a route recommendation. |
| Carrier | Row link → `people.people` | Person selected by the household, or “Not assigned yet”. |
| Manual location | Row text or selected `stock.places` | Household-reviewed wording; linked paths use every ancestor, and a manual override remains intact when a source moves. |

Lane A needs a plan and ordered-row model with a typed optional source link, household-authored row name, optional carrier People link, reviewed place link or text, group/order, `take_first`, per-row private notes and `last_reviewed`. The picker must offer only available modules, preserve a custom-row path, and retain a row when its source is deleted or disabled. Record the source value last reviewed, distinguish a suggested value from a household override, and flag a changed source for review without silently changing what the household wrote. A Stock row linking an item with batches at multiple places must ask which batch/place or accept a manual location; it cannot silently pick the first batch.

The print formatter needs full place paths, missing-value text, source-change flags, A4 and Letter pagination, and a preview that matches the output. Default printing hides document locations, private row notes and all People, Medical or Documents private fields. Showing a private location requires an explicit choice for that print job and a preview of exactly what will appear. Do not put private details in page titles or print URLs. A manual printable list remains possible with optional modules off. The “Ready?” tick is a household planning mark, not a safety assessment.

This draft gives no instruction to leave or stay. Its external content sources are [NZ Get Ready's household-plan page](https://getready.govt.nz/prepared/household/make-a-plan) and [US CDC personal needs](https://www.cdc.gov/prepare-your-health/take-action/personal-needs.html), last checked 17 November 2026. They explain why household plans and personal needs are worth considering, not the completeness of these synthetic rows. Get Ready Crown material is generally CC BY 4.0 with exclusions per [its terms](https://getready.govt.nz/about-this-site/), last checked 17 November 2026; CDC federal material is generally public domain with third-party exceptions. Only short paraphrases and links appear here.
