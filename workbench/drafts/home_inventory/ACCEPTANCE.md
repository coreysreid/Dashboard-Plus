# Claim-list checks

Rechecked **2026-12-03**. Test only with invented households and serials. Checks 6, 9 and 10 require core work before a **complete claim inventory** is promised; the current draft offers a limited extract.

1. A new household sees **“Add one belonging, starting with a room you know well.”** No value or coverage is inferred.
2. A belonging can link to a nested Stock place. Its opened record and claim list show the full path, not only the last shelf name.
3. Leaving the room blank shows the specific Worth filling in question, not an insurance warning. Deleting a room that still holds a belonging is refused or requires a safe reassignment.
4. Two laptops with different serial numbers remain separate rows even if they are in the same room. A blank serial is allowed.
5. The declared default list omits serial, paid amount, evidence locations and private notes. The opened record limits display of sensitive fields to the household's chosen view; a helper read and ordinary export omit those private fields. Name and room are ordinary and must be described honestly in the module-grant words.
6. The current extract shows a place path column and sorts by belonging name. A complete future claim sheet groups or sorts by full room path, includes serial, paid amount and evidence locations only after the private-sheet POST warning, and shows all rows. With 201 invented belongings today, an explicit **Not complete** count appears; no one may mistake the first 200 for the whole inventory.
7. An item with no paid amount shows blank, not zero. The sheet never labels a paid amount as current value, replacement cost or insurer payment.
8. A changed room or corrected cost appears in a fresh sheet; ordinary export includes the changed room but omits the sensitive cost. Printing does not modify the inventory.
9. The sheet works locally and prints legibly on paper; page breaks do not orphan an item name from its serial or room. A generated PDF is treated as sensitive data.
10. Ordinary export omits private fields; a backup includes them but is not a portable claim spreadsheet. A future full private export needs explicit consent, copy-handling words and an acceptance check. An ordinary emergency or helper sheet does not silently include the inventory.
