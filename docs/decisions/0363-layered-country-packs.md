# 0363. Layered country packs: state and council layers, picked by the household and kept on this computer

- **Status:** Accepted
- **Date:** 2026-12-23
- **Decided by:** Decision (User 1): 20 Dec 2026, "Seems like it would be something to offer both?" and "Yes, optional, kept on this computer"; the data model is a project decision.
- **Builds on:** 0193 (national packs), 0025, the BACKLOG row of 20 Dec 2026 ("Answers on older open items").

## In plain words
The country pack page can now carry a **state or territory** layer and a **local council** layer under the national
one. A household may pick its state and council from a list on the pack page (**Your state and council
(optional)**). Until it picks, the page shows the national numbers and bodies only, exactly as before. The pick is
kept on this computer only: it is never sent and never put in a file the household shares. **No real state or
council layer ships yet** (see 0365), so today no household sees the new question; the mechanism is built and
tested with invented places.

## What was already built (checked in the code and INDEX before starting)
| Answer of 20 Dec 2026 | State |
|---|---|
| Fuel economy as a household setting, L per 100 km to start, miles per US gallon for a US household | **Built** by 0322 (`household.fuel_economy`, `settings.household_choice`); nothing to do (0364) |
| Help index grouped under five headings | **Built** by 0195 and pinned by 0328 |
| Nguyen example household | **Built** by 0332 |
| Country packs in layers | **Not built until now**: this decision |
| 000 from a national page, and dropping the state-sourced copy | **Not built**: no national page could be checked (0365) |

## What we chose
1. **Each layer is its own plain data file** in `src/dashboard/packs/states/` or `src/dashboard/packs/councils/`
   (`schema = 1`): `country`, `layer` (`"state"` or `"council"`, which must match the folder), `area` (its name),
   `within` (a council's state; a state layer has none), `review_by`, `reuse`, then the same `[[number]]` and
   `[[body]]` entries as a national pack, each with `source = { url, checked }`. `core/country_packs.read_items`
   checks them for both, so one set of rules. A layer with any mistake is left out whole; a layer needs at least one
   number or body; a repeated state or council is refused. The national files are untouched.
2. **`core/pack_layers.py`** loads them once (`load_all`), lists the states and councils for a country (`states`,
   `councils`) and gives the layers to show (`layers_for`): none without a pick, a state layer for the picked state,
   a council layer only inside its own state. A council picked under another state is ignored, so changing the state
   never shows a stranger's council.
3. **The pick** is two Settings values on this computer, `household.region` (the state, which Set up my home already
   keeps) and `household.council`. Nothing reads them but `pack_layers` and the pack page: not export, helper
   reads, sharing or sync (a test scans the core code). It makes no history line. It is asked on the pack page
   (`POST /country-pack/area`, a plain form, no script), and appears only when the country has at least one state
   or council layer.
4. **The page** shows the national sections as before, then one card per picked layer ("Northvale (state or
   territory)", "Riverton Council (local council)") with each item link-first, its source site and check date, and
   "Due for a re-check" after the layer's own review date. The emergency sheet, drills and Needs attention keep using
   the national layer only.
5. **A small synthetic example** lives in `tests/test_sheets_country_packs_layers_0363.py`: the invented country
   Exampleland, states Northvale and Southmere, councils Riverton, Hillford and Marsh End, on example.com only. No real
   place is named in any shipped file.

## Why we chose it
- It is what User 1 answered, with the smallest page change and no new store: layers are data like the packs.
- Showing nothing extra until a pick keeps the national page exactly as 0193 shipped it.
- Reusing `household.region` avoids asking the same state twice.

## What else we considered
- **Ship a first real state and council layer.** Not possible: every number and body needs an official page that
  has been checked, and the network in this session reaches none (0365).
- **Add the question to Set up my home's form.** Left for now (0365): the page's own form keeps the change small
  and away from the setup form's many checks.
- **Put state and council lines on the printed emergency sheet.** Not decided; the sheet adds at most one short line
  (0193), so it stays national.

## What this costs us (the downsides)
- Until real layers exist the new question never appears.
- Layer files add yearly upkeep (review dates, source checks) per state and per council.
- `household.region` is shared with Set up my home, so a state typed there must match a layer's name to count.

## How hard it is to undo
Easy. Remove `core/pack_layers.py`, the layer cards and form in `country_pack.html`, the `save_area` route and
`read_items`' second caller. Saved picks are two Settings values nobody else reads.

## We should revisit this if
- Households with real layers find the list too long or want the council asked at setup.

