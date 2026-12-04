# Grab-list acceptance checks

Use the three fictional example blocks and the screen/sheet text in [FLOW.md](FLOW.md) and [SHEET.md](SHEET.md). No example data is a prescribed emergency kit.

1. **Links resolve.** Smith's Rex link opens Pets, Garcia's Apartment first aid kit opens Medical, and Taylor's Tenancy agreement opens the shipped Documents module. Each carrier opens the named People record. With any source module off, show a custom-row path instead of a broken picker.
2. **Example mapping.** Resolve every invented row in [example.toml](example.toml) against the shipped examples. The illustrative `place` values are reviewed row locations, not seed records or new place IDs.

   | Household row | Shipped source | Reviewed full path |
   |---|---|---|
   | Smith: Rex and lead | `pets.pets`: Rex | `Car › Car boot` (household-chosen row place) |
   | Smith: Family passports | `documents.documents`: Family passports | `Study` |
   | Garcia: Apartment first aid kit | `medical.kits`: Apartment first aid kit | `Hallway › Hall closet` |
   | Garcia: Luna and carrier | `pets.pets`: Luna | `Main bedroom › Under the bed` (household-chosen row place) |
   | Garcia: Apartment insurance policy | `documents.documents`: Apartment insurance policy | `Hallway › Hall closet` |
   | Taylor: Tenancy agreement | `documents.documents`: Tenancy agreement | `Hall › Hall cupboard` |
   | Taylor: Small first aid kit | `medical.kits`: Small first aid kit | `Kitchen › Kitchen cupboard` |
3. **Full places.** Garcia's `Hall closet` prints `Hallway › Hall closet` from `stock.places`. `Under the bed` prints `Main bedroom › Under the bed`. A same-named spot under another room is never chosen by leaf text alone. Moving an ancestor changes the suggested full path and flags the row for review.
4. **Original versus copies.** A linked document suggests `documents.documents.place` as the original-paper location. `documents.documents.copies` names copy locations; adding or changing a copy never silently changes the grab-row location. A missing original place prints “Check location” when private locations are enabled.
5. **Person owns the plan.** Adding or ticking a row does not change People, Pets, Medical, Documents or Stock records. A source record is a suggestion, not an automatically required item. A household can choose no pets, no car or no document row.
6. **Who carries it.** A row with no carrier shows “Not assigned yet”; the print preview counts it. Assigning a carrier records a People link, not a copied phone or private detail. Luna's `pets.pets.owner` does not automatically become her carrier. A pet cannot be selected as a carrier.
7. **Review after change.** Move the kit, change Luna's owner or move a document's place. The linked row asks for review and shows old/new values. It does not silently replace a household-edited place or carrier. Only person confirmation updates the plan's review date.
8. **Stock with several places.** If an item has batches in different places, ask the person to select the intended batch/place or enter a manual location. Do not infer a single place from the item name or arbitrarily pick one batch.
9. **Deleted target.** Delete a linked document or pet. Keep the grab row with “Linked record missing — choose another or keep as text”; never drop it from the printout without a person's choice.
10. **Print privacy.** The default preview hides document locations and all sensitive People/Medical details and private row notes. The optional private-location choice shows exactly which places will print, applies only to this print job, and never reveals document numbers or secrets. The printed page matches preview; private content stays out of its page title and URL.
11. **Legible overflow.** Fit a short plan on A4 and US Letter. For a longer plan, continue to page 2 with a clear marker; do not omit rows or shrink to unreadable text. Each page carries household name and printed date.
12. **Offline use and limits.** A printed list is usable without the app or internet, with item, place or “Check location”, carrier and checkboxes. It does not present a saved source link as an active warning service, recommend a route or declare the household safe to leave.
