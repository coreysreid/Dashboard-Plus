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

## Sync between computers (0381)

| Taken | Not taken | Where |
|---|---|---|
| A change made on only one computer is taken automatically. | The main computer approves every row on Review, as 0089 first described. | 0381 |
| One main computer that the others join. | Any computer syncs with any other. | 0381 |
| The same detail changed on both waits on Review as Needs a choice. | The newest change wins by the clock. | 0381 |
| Somebody presses Sync now, on the joined computer. | It syncs by itself every few minutes. | 0381 |
| Sign-in must be on at both computers. | Only at the main one. | 0381 |
| Both computers have encrypted records, or neither. | A warning only. | 0381 |
| A person's own list goes only to their own computer, by their own yes, and only if it is only theirs there too. | It arrives as only theirs by itself. | 0381 |
| A group's lists, and details shared by What I share, stay where they are. | Send them to members' computers. | 0381 |
| Money, prices and files kept with a record stay. | Send them too. | 0381 |
| After a backup is put back, the next sync asks about every difference. | The backup wins, or the other computer wins. | 0381 |
| Stock amounts changed on both computers are added up. | Ask each time. | 0381 |
| Every list that may cross is answered before a computer is joined. | Unanswered lists simply stay. | 0381 |
| Only on the home network. | A private network such as Tailscale, for a computer away from home. | 0381 |
| Nothing is matched by name, so an item typed on both is there twice after the first sync. | Guess that they are the same. | 0381 |
| A record already shared cannot be erased for good. | A way to erase it on every computer. | 0381 |
| A detail the household marked sensitive follows the list's sharing answer, as 0351 decided. | A mark also keeps it on this computer. | 0381 |

## Read/Edit, wide pages and Is my data healthy (0382)

| Taken | Not taken | Where |
|---|---|---|
| Read stays on until switched back, per person (per household with no sign-in). | Read ends when the person signs out or closes the window. | 0382 |
| Read never follows the household's choice; a person who has not chosen starts in Edit. | The household's choice sets everyone's start. | 0382 |
| Paired devices use the household's choice. | Each device chooses for itself. | 0382 |
| Everything not on a short safe list is refused in Read, including Arrange Home and backup Keep and Undo. | Allow more things, such as arranging Home. | 0382 |
| Add and change links show as grey words in Read, not hidden. | Hide them. | 0382 |
| Wide pages stop at 160rem. | No limit. | 0382 |
| A backup older than 3 days is a yellow Check, not red. | Red after 1 day. | 0382 |
| "No backup yet" shows on the page but not on Home, because a new household has none until its first day ends. | Show it on Home at once. | 0382 |
| The Home check runs once a day; the page itself checks every time it is opened. | Check on every Home view. | 0382 |
| Two safe fix-it buttons only (rebuild the quick-find lists, make a backup now); link and History problems say to restore a backup. | Offer repairs for links and History. | 0382 |

## Conversions, Show all, printing and consent (0383)

| Taken | Not taken | Where |
|---|---|---|
| "5mm3" is read as 5 ml. | Refuse it. | 0383 |
| Cups and spoons follow the country; fluid ounces, pints and plain "gallon" convert only for the US and UK. | One set for everyone. | 0383 |
| A household may change its own cup, teaspoon or tablespoon, but not exact pairs like kg to g. | Allow changing any pair. | 0383 |
| Weight to volume needs an item to be chosen. | Guess a density. | 0383 |
| Medicine, health amounts, money and pet weigh-ins are never converted. | Convert them. | 0383 |
| On order, the Shopping list and receipts keep the unit typed. | Convert them. | 0383 |
| Removing a conversion leaves saved Stock outs alone. | Recalculate old Stock outs. | 0383 |
| Anyone who can see an item can add or remove its conversion, with no password. | Ask for a password. | 0383 |
| Show all also opens each list's details, and is not remembered. | Remember it. | 0383 |
| Print detailed leaves private charts and calendars closed. | Open them too. | 0383 |
| Every list's Notes count as private on sheets. | Only some lists' Notes. | 0383 |
| The ordinary export never has a health list's private details; a separate detailed health download is ticked list by list and needs the password every time; with no password set there is no such download. | Keep them in the ordinary export behind a tick. | 0383 |
| Medicine doses and doctor visits stay out of every download. | Allow them in the detailed download. | 0383 |
| Only a hand-over to another person asks first; giving a list to the household or a group is immediate. | Ask for every change of owner. | 0383 |
| Stop seeing, on Shared with me, does not tell the owner. | Tell the owner. | 0383 |
| A restore drops waiting offers and keeps what a person put away today. | Restore everything as it was. | 0383 |

## The new look on every page (0384)

| Taken | Not taken | Where |
|---|---|---|
| The standalone pages (unlock, other-device pages) keep their own small style sheet, with a test keeping its colours equal to the shared ones. | Load the whole shared sheet there. | 0384 |
| "Open my records", "Pair this device", "Close now", "Download the certificate" and "Open Dashboard Plus" are the one purple expected action on their screen. | Quiet grey buttons there. | 0384 |
| Long lists scroll inside a frame with fixed column names on wide screens only. | Scroll the whole page on every screen. | 0384 |
| Secondary buttons stay quiet grey and no new button kinds were added. | A second accent for secondary actions. | 0384 |
| Print sheets stay plain. | Style them like the screen. | 0384 |
| The tick marks for "fine" were removed, so nothing is shown for a healthy state. | Keep a green tick. | 0384 |
| Both yellows are kept (status yellow and the area-picture yellow); no gold and no logo mark. | One yellow only. | 0384 |
| Settings stays one long page of sections; splitting it into tiles is left for 2.1. | Tiles for Settings in 2.0. | 0384 |

## Pets, Go back by, correlation and region numbers (0385)

| Taken | Not taken | Where |
|---|---|---|
| Earlier doses keep a blank amount. | Fill in today's plan amount, which may be wrong for that day. | 0385 |
| Give again by is a reminder and is still set when a dose is recorded. | Work it out from the doses alone. | 0385 |
| One plan line for each treatment, with earlier versions in its History. For a change that starts later, add it on that day, or use Pet treatment plans. | Keep every version of a plan as its own line. | 0385 |
| The warning also appears when the dose changes but Plan from is still an old day. | Warn only when the date itself is changed. | 0385 |
| Only a pet's plan may start its change in the past. A person's Medicine plan still starts today or later. | Allow it for people's medicine too. | 0385 |
| A dose's own details can still be corrected by a person, with History. | Lock a dose once saved. | 0385 |
| Pet feeding log and Pet treatment plan start off with Pets. | Leave them on, waiting for Pets. | 0385 |
| Go back by lines name nothing, so you open one to see which visit it is. | Show the date or the clinic on the line. | 0385 |
| The reminder itself stays off until chosen, with 3 days suggested. | Turn it on at 3 days for everyone. | 0385 |
| The number shows at every detail level; the straight line and the full table stay at Advanced. | Keep the number at Advanced, as 0379 had it. | 0385 |
| "No clear association" shows its number. | Leave the number out when it could be chance. | 0385 |
| Food and weight still gives no number, because it makes no claim about a link. | Work out a number there too. | 0385 |
| Only numbers print on the sheet; a place's guidance links stay on the pack page. | Print the links too. | 0385 |
| With a region chosen but nothing checked for it, the sheet says nothing extra. | Print a line saying there is nothing yet. | 0385 |

## The 2.0 release (0386)

| Taken | Not taken | Where |
|---|---|---|
| No Mac app for Intel Macs; they can open another computer's Dashboard Plus in a browser. | An Intel app with an older encryption library that gets no more fixes. | 0386 |
| The version is 2.0.0 and either tag works. `v2.0.0-beta` is recommended until somebody has tried a real Windows PC and a real Mac. | Only a beta; or no beta at all. | 0386 |
| The notes say plainly that nobody has tried it by hand on real Windows and Mac computers. Take the line out once somebody has. | Leave it out. | 0386 |
| The downloads are not signed, so Windows and macOS warn. | Wait for paid certificates. | 0386 |
| After an update, Home says a copy was made until the program is closed. | Keep saying so until somebody presses Done. | 0386 |
| The copy made before an update is kept in the data folder only. | Put one in the second backup folder too. | 0386 |
| If no browser opens, the black window shows the address with that run's key in it. | Say only that it failed. | 0386 |

## Held pull requests 416 to 418 (0383)

Reworked on top of accounts, as User 1 chose ("Rework on top of accounts"). Kept: the yes before a hand-over, taking an offer back, and Stop seeing. Dropped, because User 1 chose an owner for each list rather than for each record: a PIN as the only secret, an owner per record, carers of a child, sharing single records or everything about a person, and a yes from several owners. The old pull requests are closed with a note once the rework is merged.
