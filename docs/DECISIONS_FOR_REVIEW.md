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
| After an old data folder is put back by hand, the next sync asks about every difference. | The old values win, or the other computer's do. | 0390 |
| A wrong date on either computer stops the sync and says so. | Ignore the date, since the computers know each other. | 0390 |
| One sync carries at most 16 MB packed, in both directions. | A larger limit, or sending in parts. | 0390 |
| The buttons on Review say Keep this computer's and Keep the other computer's, with each name beside its value. | The computer's name on the button. | 0390 |
| A renamed Mac is still the same computer; a renamed Windows or Linux computer joins again. | All three go by their name, or none does. | 0390 |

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

## The check before desktop 2.0 (0387)

| Taken | Not taken | Where |
|---|---|---|
| Read lets you look at private details: Show, printing and the health export work in Read because they change nothing. Read is not a privacy lock. | Hide Show in Read. | 0387 |
| Somebody who cannot see every list gets no sync numbers, only "synced with" and the computer's name. | Count only their lists (needs numbers kept per list). | 0387 |
| An area stays in the menu when one of its lists is hidden, unless the hidden list has the area's own name. | Hide the whole area. | 0387 |
| A paired device has the Read and Edit switch, the one thing under Settings it can change. | No switch on a paired device. | 0387 |
| A blocked delete says "something else that is kept" when a hidden list links to the record. | Say nothing about why. | 0387 |
| Sign-in asks for a real name while somebody is still called "Me"; it is a note and stops nothing. | Block until renamed. | 0387 |

## The second check before desktop 2.0 (0393)

| Taken | Not taken | Where |
|---|---|---|
| The days of cover kept each day are hidden whole from somebody who cannot see People or Pets. | Show the days without the numbers of people and pets (the days and litres give them away). | 0393 |
| After a restore, sync still brings back what only the other computer has, and the restore page says so. | Stop syncing at a restore until somebody answers. | 0393 |
| Copies of another data folder on this computer are pointed to, not listed. | List them and restore with one press. | 0393 |

## Help text and first run (0388)

| Taken | Not taken | Where |
|---|---|---|
| Short help pages are added beside the long ones, which point to them. | Replace the long sections. | 0388 |
| The first run asks two optional questions with the suggested answer ticked: Standard, and "just one way". | Ask nothing new, or each on its own screen. | 0388 |
| "Several of us" shows a pointer on Home and does not turn Sign-in on. | Turn Sign-in on from the first run. | 0388 |
| Encryption and Other devices at home are named in one line, not asked. | Ask about them in the first run. | 0388 |
| What's new is linked from Home once after an update, and from Help; dismissing it is remembered for 2.0 only. | Show it on every start, or remember it for every version. | 0388 |
| The Help index has a sixth heading, "People, pets and vehicles". | Fit them under "Every day". | 0388 |

## Settings as tiles (0389)

| Taken | Not taken | Where |
|---|---|---|
| Settings opens on tiles; the household form moved to "About my home" at `/settings/home`. | Tiles and form on one page. | 0389 |
| Seven headings: The household, Privacy and sharing, Devices and sync, Data, Look and feel, Modules and lists, Updates and about; a light only for a failed second backup copy, a data check problem, a computer that needs you, and lists waiting for the share-or-keep answer. | Other groupings, or "Needs attention" as its own group. | 0389 |
| While Sign-in is on, a member does not see tiles for Sign-in, Encryption, Other devices, Sync, Backups and restore, Erase for good and Connections (they can still open the pages by address). | Show every tile to everyone. | 0389 |
| Detail levels hide only Connections and the Usefulness report; Read mode shows every tile. | Hide more at Simple; hide change-only tiles in Read. | 0389 |
| Search matches every typed word in the title, sentence, heading or hidden words, and stores nothing. | Match any word; remember searches. | 0389 |
| "Updates and about" holds Help and the version only; there is no update checker. | An update checker. | 0389 |

## Accessibility and Text size (0391)

| Taken | Not taken | Where |
|---|---|---|
| Three named sizes: Normal, Larger (125%) and Largest (150%), in Settings, Look and feel. | A slider or typed percentage; asking on the first run. | 0391 |
| Kept per person with sign-in and per household without; Read mode allows it. | Kept only in the browser. | 0391 |
| The menu folds behind Menu sooner at bigger text; printed sheets stay at normal size. | A squeezed menu; printing at the chosen size. | 0391 |
| Sign-in and unlock pages stay at Normal. | Reading a saved choice before sign-in. | 0391 |

## Speed and robustness (0392)

| Taken | Not taken | Where |
|---|---|---|
| Backups are left as they are for 2.0: at most 79 full copies in each of two folders (about 1.1 GB for a 14 MB file), and "before restore" and "before undo" copies are never cleared. Proposed for 2.1: keep the newest 5 of those, and lower "before a tidy" from 30 to 10. | Pruning now. | 0392 |
| Folder paths over 260 letters on Windows are not handled specially. Proposed for 2.1: ask for a shorter folder when the path is over 200 letters. | Handling now. | 0392 |
| The speed tests keep a loose 4 second backstop per page, because Windows CI is slow. | A tight time limit. | 0392 |

## Filters on every list (0394)

| Taken | Not taken |
|---|---|
| Up to three conditions, all joined by "and". | More conditions; "or"; groups of conditions. |
| The ways are is, is not, contains, is before, is after, is empty, is not empty, with "less than" and "more than" worded for numbers. | A different set of ways for each kind of column. |
| Values are typed in a box (the list's own words for a choice and a yes or no, the household's way for a date). | A drop-down of the choices, which needs a script. |
| A condition that cannot be used is left out and said in words; the list is not emptied by it. | Show an empty list; or refuse the whole filter. |
| A private column is not offered and an address that names it is ignored; the count and "is empty" never use it. | Offer it behind Show. |
| A saved view keeps its sort and its filters together; a view may only filter. | Save filters apart from sorts. |
| Back to the original order clears the sort only; Clear filters clears the filters only. | One button to clear both; the "Original order" button does that. |
| Print follows what is shown, with the conditions and the count; Export my records always has everything. | Export only the filtered rows. |
| On Shared with me, only shown, shared details are filtered; links are not. | Filter on every shared column. |
| The box sits with Sorting in detail levels (Standard and above). | A feature of its own in the detail levels page. |
| Filtering in the program after the rows are read. | SQL on the visible columns. |

## Release dry run (0395)

| Taken | Not taken |
|---|---|
| **Tag `v2.0.0-beta` first** (marked a pre-release) until a person has run the Windows and Mac downloads (checklist sections 3 and 4); then `v2.0.0` from the same build. | Publishing `v2.0.0` straight away; or waiting for real machines before publishing anything. |
| **Stay unsigned** on Windows and macOS; explain the warnings instead. | Paid certificates (Windows) and an Apple Developer ID with notarisation, which need User 1's accounts and a yearly fee. |
| **Cut the debugging notes out of the Linux Python** (26.8 MB, not 71.6 MB). | Shipping the Python build as it is; or also cutting `tkinter`, `idlelib`, `ensurepip` and the terminal tables (about 15 MB unpacked) in 2.1. |
| **A system stop is a *Save and exit*.** | Leaving it to the next start to tidy up. |
| **Windows' closed black window is not specially handled** beyond SIGBREAK; the guide says nothing is lost. | A small window or tray icon to close from (a different program on each system). |
| **Linux stays a plain tar.gz** for 64-bit Intel and AMD, with menu scripts, and says it is not for Alpine or ARM. | An AppImage, `.deb` or Flatpak (more to build and check); an ARM download. |
| **No Terminal command to strip the Mac's "quarantine"** is offered; *Open Anyway* is the way. | `xattr -dr com.apple.quarantine`, quick but it teaches a household to switch checks off. |
| **Intel Macs: no download**, as 0386 decided. | An old `cryptography` for them. |
| **The release still shows for about half an hour with no files** after it is published on the website (0291). | A draft first, which needs a computer with git to push the tag. |

## The third check, in a real browser (0396)

| Taken | Not taken |
|---|---|
| A filter's boxes fold once it is in use, so the rows come first. | Keep them open, as 0394 had it. |
| At Larger and Largest, a chart's table turns into cards on a wider window than at Normal (800 and 960 px, not 640). | Keep the table and let it scroll sideways in a frame. |
| In Read, the buttons that lead to a form for a change are grey words. | Leave them live and explain on the next page. |
| With scripts off, Print and Copy are left out; the browser's own Print still works. | Show them, though they do nothing. |

## Accessibility pass 2 and paper copies (0397)

| Taken | Not taken |
|---|---|
| Darker outlines on buttons, chips and fields (3 to 1) for everyone, in both colours. | Keeping the lighter grey outlines of 0374's first look. |
| Hidden captions that name every table. | A visible caption on every table. |
| Paper is always black on white, with no buttons, whatever the screen's colours. | Printing the screen's colours; or a Print "in colour" choice. |
| The area pictures and the yellow dot keep their colours (the words carry the meaning). | Darkening the yellow and green, or ringing the dot. |
| No screen reader run for 2.0; a short session with one is the next step. | Holding 2.0 for one. |

## Data safety and scale (0398)

| Taken | Not taken |
|---|---|
| A damaged data file stops the start, is left exactly as it is, and the page names the newest backup and says how to put it back. | Put the newest backup back automatically (a wrong guess would hide a newer change). |
| A zero-byte file with backups beside it stops the start; with none it is a new household. | Always start new; always stop. |
| Save and exit stays open if the encrypted file cannot be written, and offers Close anyway. | Close at once as before; never allow closing. |
| A failed backup in the data folder is said on Home until the next one works. | Only in the log; a pop-up at the moment it fails. |
| A record page, Needs attention and other pages wrap one very long word; table cells still scroll. | Break words in table cells too. |
| The text direction of a name, cell or box follows its first letter. | A setting for right-to-left households; always left to right. |
| Home stays at about 1 s at 20,000 records. | Make "Noticed in your records" check only records changed recently (a different result), or move it off Home. |
| A filter reads the list by id and names links only when asked to; the speed ceilings are not raised. | Filter in SQL (0394 left that open). |
| The computer's day, the household's saved zone and the backup count are left as they are (above). | Pick one clock or a smaller backup count now. |

## Fourth check: the journeys and the words (0399)

| Taken | Not taken |
|---|---|
| **Not yet** comes back in 1 month. | Keep the question's own date, often a year away; or ask for a date each time. |
| Notes are listed under the food bars, not drawn on them, because a one-day note is not a whole week's bar. | Draw a mark on the week's bar. |
| **Save** names what was saved, with a link to it, at the top of the next page. | Stay on the saved record. |
| A private list's entry is not named after Save: "Saved in Visits." | Name it, as the person just typed it. |

## Windows and Mac faults found by reading (0400)

| Taken | Not taken |
|---|---|
| Never use a proxy to ask the running copy on this computer. | Follow the system's proxy settings, with an exception list. |
| Ask the drive to write out fully on a Mac, at a small cost in speed on each save. | The ordinary flush everywhere. |
| Print a `?` for a letter the console cannot show. | Force the console to UTF-8, or stop with an error. |
| Read a settings or module file that starts with a mark, or is UTF-16. | Ask the person to re-save it as plain UTF-8. |
| Refuse module names Windows keeps for itself. | Allow them and fail on unzip. |
| Use `pushd` so a network folder works. | Say the program must be copied to a local drive first. |
| Windows line endings in the export's read-me only. | Change every text download, or leave it. |

## Written material matches the program (0401)

| Taken | Not taken |
|---|---|
| J2 says the last use-by date is shown beside the box. | Fill the box in from last time. |
| The README keeps "Status: beta" until real computers have been tried. | Calling 2.0 stable now. |
| Region layers and the four later modules are listed as waiting, with no dates. | Giving 2.1 or 3.0 dates. |
| EXAMPLES.md is left to the screenshot tool; its pictures show the old look until it is run. | Editing generated text by hand. |

## Clean install, dependencies and licences (0402)

| Taken | Not taken |
|---|---|
| The project's own licence was left exactly as it is (AGPL v3 or later, decision 0065); nothing was added, changed or chosen. | Choosing or changing the licence. |
| Every build writes `THIRD_PARTY_NOTICES.txt` (generated from the installed libraries) at the top of each download, and inside the Mac app. | Relying on the licence files already inside each library's folder; a hand-written notices file. |
| `pyproject.toml` lists the same 13 exact pins as `requirements.txt`, checked by a test. | Leaving it empty; making it the single source of the pins. |
| No library was upgraded in this piece. Flask 3.1.3 and Werkzeug 3.1.9 (fixes), and Click, MarkupSafe and tzdata, are listed for 2.1. | Upgrading Flask and Werkzeug now; upgrading everything. |
| A small guard turns away `/static/` addresses that name a Windows device, as a second wall that stays after the upgrade. | Waiting for the upgrade alone. |
| PyPI's published advisories for each exact version were used as the fault list because pip-audit and OSV could not be reached; said plainly above. | Skipping the check; trusting "latest" alone. |
| `check_privacy.py --package` checks a built package with the repository's rules for our own files and a narrow set for the libraries and Python. | Running the full repository rules on the libraries (false alarms on their own documentation); no package check. |
| The notices name the C libraries inside Python and their licences but do not copy their full texts. | Downloading the full Python archive in every build to copy them. |
| The bundled Python stays at 3.12.10 for 2.0; a newer one is a 2.1 item. | Changing the Python for 2.0. |

## Held pull requests 416 to 418 (0383)

Reworked on top of accounts, as User 1 chose ("Rework on top of accounts"). Kept: the yes before a hand-over, taking an offer back, and Stop seeing. Dropped, because User 1 chose an owner for each list rather than for each record: a PIN as the only secret, an owner per record, carers of a child, sharing single records or everything about a person, and a yes from several owners. The old pull requests are closed with a note once the rework is merged.

## Comms (0403)

**Still User 1's to choose:** whether Comms ships in 2.0 or 2.1. It is built; the release notes and What's new do not claim it.

| Taken | Not taken |
|---|---|
| Call signs are left off the Comms plan sheet. | A call signs section of their own on the sheet. |
| The radio log starts only on this computer, and no connection may add to it. It is in the ordinary export without its private notes. | A private history list, left out of the export and hidden from connections. |
| Log times are your own local time. | UTC, as radio hobbyists often log. |
| "Not in use any more" is its own tick. | A third choice under How it is, which would have stopped reminders for blank ones. |
