# Decisions taken for User 1 to review

**Decision (User 1), 24 December 2026:** "Implement recommend decisions based on previous answer and I'll review what's published on the 27th and we can push a 2.1 with any changes that might be needed."

So where a choice would have waited for User 1, the recommended option that fits his earlier answers was taken. This is the one list of those choices. Each says what was taken, what was not, and where it lives. Anything he changes goes into 2.1. Releases are his to publish; nothing here publishes one.

## Look and wording (decision 0374)

| Taken | Not taken | Where |
|---|---|---|
| Purple marks the one action expected on a screen (for example Save). Risky actions (Delete, Erase for good, Turn off access) are red. | All buttons the same grey; or purple everywhere. | 0374 |
| New households and updated ones start at the Standard detail level; tools marked Advanced (Noticed on Home, scatter plots) leave Home and the menus until a person chooses Advanced. | Start everyone at Advanced so nothing disappears on update. | 0379 |
| The sharing Save button is not purple, so nothing nudges anyone to share more. | Purple like other Save buttons. | 0378 |

## Privacy and sharing (0375, 0378)

| Taken | Not taken | Where |
|---|---|---|
| A list has one owner as a whole. Two members cannot each keep their own private list of the same kind. | Owners per record (needed for the scout-leader case: one medical list, each family owns its own records). Needs its own decision and work. | 0378 |
| Sharing covers every record in the list, not chosen records. | Share chosen records only. | 0378 |
| A reader cannot export or search what is shared with them; they can print the page. | Let readers export shared details. | 0378 |
| A connection can never read details shared with a person; no tick to allow it. | An owner tick that lets a reader's connection read shared details. | 0378 |
| Money's categories and files kept with a record are not offered for sharing. | Offer them. | 0378 |

## Encryption and other devices (0376, 0377)

| Taken | Not taken | Where |
|---|---|---|
| One password for the records, separate from each person's sign-in password. | Use each person's sign-in password. | 0376 |
| Encrypting records is off by default; "Remember the Secret Key" starts unticked. | On by default; remembering ticked. | 0376 |
| The encryption recipe (AES-256-GCM, PBKDF2-HMAC-SHA256, Secret Key, Emergency Kit) is not 1Password's exact recipe, so the formats are not compatible. | Copy their exact format. | 0376 |
| Other devices need Sign-in on first, so a one-person household cannot pair a device until a second person has a password. | Allow a one-person household to pair with a single device passcode. | 0377 |
| TLS keys and pairing PIN hashes live in plain files under `data/secrets/` for now. | Wrap them with the records key. | 0377 |

## Lists and stock (0380)

| Taken | Not taken | Where |
|---|---|---|
| Saved sort views use their own small table, not My views storage. | Reuse My views (tiles with history and Undo). | 0380 |
| A saved view holds only a sort for now; lists have no filter yet. | Add filters first. | 0380 |
| A receipt's price is taken as the line total in the household's usual currency, and is kept as the private Stock in price. This reverses the earlier rule (0097, 0133) that a receipt price is never copied in, for this one path only. | Never copy a receipt price. | 0380 |

## Still to be added by later pieces

Decisions taken inside sync (0381), the Read/Edit toggle, wide pages and the integrity view (0382), and unit conversions, printing and the reworked held pull requests (0383) are added here when those pieces are merged.
