# Collections promotion checks

Checked 3 December 2026. Use `DEMO.toml` in a disposable data folder and only invented records. The current draft is a private-by-default **list of items**; a summed value and safe reversal of a sale remain separate core decisions in `NOTES.md`.

| # | Gate | Expected result |
|---|---|---|
| 1 | Load the draft beside shipped Stock | No module problems; its migration matches `tables.toml`; `DEMO.toml` loads three items in one collection. |
| 2 | Start with only a collection name | It saves without a value, place, sale or catalogue number. No total or appraisal claim appears. |
| 3 | Add an owned item with no value | It remains findable by name/place; the missing value is unknown, never zero in any future total. |
| 4 | Sell an invented item with no Sold on date | Form, direct POST and any import/Review path refuse the saved `sold` state and name the missing date without echoing private money. Sold for may remain blank if the amount is unknown. |
| 5 | Correct a sale | Sold on and Sold for stay visible in the form even when status changes back to Owned, so old details are not silently hidden. The person must review them; a future core rule can clear them deliberately while preserving history. |
| 6 | Current estimated value, if added later | Sum only nondeleted Owned items' private `value_now` in one currency; count missing estimates separately. A Sold or Given away row, `bought_for` and `sold_for` never contribute. No value or value-derived sort/count appears before Show. |
| 7 | Privacy before and after Show | Bought for, Your value now, Sold for and notes are closed on lists, record pages, search, Home and helper output; ordinary export omits them. The whole table starts Only on this computer until a household chooses sharing. Reload/Back closes Show. |
| 8 | Printed list | The existing sheet prints name, condition, full place path and status, without values or notes. A4/Letter and a long list need a physical/PDF check; the household chooses whether to leave this location-bearing paper out. |
| 9 | Place and deletion | An Owned item with no place asks where it is; Sold and Given away do not. Removing a place clears the optional link visibly. Deleting the collection while linked items exist is refused. |
| 10 | Way back | Editing, deletion, restore and Undo preserve the original item history. Any future aggregate is recalculated from current rows; no estimated number is stored as a second source. |

For the next step, run `PYTHONPATH=src:tests python -m unittest test_workbench_drafts -q`, then load `DEMO.toml` through `tools/load_example.py` with a temporary copy of `modules/` plus this draft. The demo amounts are invented illustrations, not appraisals or price advice.
