# Accounts, devices and connections (a design, not built)

Status: **proposed**, 22 December 2026. The record is
[0334](../decisions/0334-accounts-devices-connections.md); nothing here is built or agreed until User 1
answers section 11. If accepted, it replaces the build plan in
[accounts-and-consent.md](accounts-and-consent.md) (its answers from User 1 still hold unless noted here).

**Decision (User 1), 22 December 2026:** "Consent work needs to be redone. It's a foundational component.
Account tied to user. Data storage tied to a device. Connections allow for inter device syncs, sharing between
users and external connections through the api. So I can run a Linux home hub as the family super user. My partner
can sync her laptop, I can sync my phone or tablet. All through connections."

## 0. The short version

Three ideas, and everything else follows from them:

| Idea | What it is | Example |
|---|---|---|
| **Account** | A person who uses Dashboard Plus. It says who you are and which records are yours. | User 1, User 2 |
| **Device** | A computer, phone or tablet with its own store of records. It works on its own. | the hub, User 2's laptop, User 1's phone |
| **Connection** | The only way information leaves a device or passes between people. It starts with nothing. | the hub and User 2's laptop; User 1 and User 2; an AI program |

```mermaid
flowchart LR
  subgraph Hub["Linux home hub (its own store)"]
    H[(Household records)]
  end
  L[("User 2's laptop")] <-->|device connection| H
  P[("User 1's phone")] <-->|device connection| H
  T[("Kitchen tablet")] <-->|device connection| H
  A["AI or other program"] <-->|program connection, API| H
  U1((User 1)) -.->|person connection| U2((User 2))
```

Four rules hold everywhere:

1. **Everything starts with nothing.** A new connection sees no list until somebody ticks it.
2. **A connection never gets more than the person behind it may see.**
3. **Sensitive content needs a second approval**, with the person's password, on a second screen.
4. **Taking access back is one press, by either side, and needs nobody's yes.**

One person on one computer notices none of this: no login, no password, no hub.

## 1. Accounts

### What an account is
- One account per person who *uses* the program. The list exists today as Who uses Dashboard Plus (decision
  0309); its permanent IDs become the account IDs. Children and the vet stay People records, not accounts.
- An account is not an online account. Nobody signs up anywhere, and no company knows it exists.
- An account is not a connection either. It is who you are; a connection is what you let something else see.
- The same account can be on several devices. Its permanent ID, name and role are copied; its password is not.

### Password, and what becomes of the PIN
| | Password | PIN (from decision 0310) |
|---|---|---|
| What it is | The account's real key | An optional shortcut on one device |
| Used for | Signing in on a device the first time, second approvals, adding a device, changing the password | Getting back in after the 30 minute time-out |
| Shape | At least 12 characters; the page suggests four ordinary words; no symbol rules | 6 to 12 digits, 0310's rules |
| Works where | Every device of that account | Only the device it was set on; never sent anywhere |
| Kept as | A salted slow hash (scrypt), one per device | The same |

- A PIN is never accepted for a second approval. Six digits are fine for a screen in your kitchen, and too few
  to guard medical details leaving the house.
- **A password is asked for only when it is first needed:** the first sensitive approval, the first extra device,
  or a second account using the same device. Until then a household has none.
- **On a second device** the person types their password once, *after* the two devices have proved who they are
  (section 3). The hub checks it, and the new device makes its own hash, so it can sign them in while offline.
  The hash itself never travels. After a password change, the other devices ask for the new one at the next sync;
  a device that has been offline accepts the old one until then.
- **This is a narrow exception to "no passwords are stored"** (0141), the one 0310 already argued: it is
  Dashboard's own sign-in, kept only as a scrambled check, in tables no list, export, sync or API can read.
  Household records still never hold a password, PIN or code.
- **Forgotten password**, in this order: a recovery code shown once; a reset by the super user on the hub, which
  is shown to that person at their next sign-in; then the reset file in the data folder, as in 0310.

### Roles
| May | Super user (the family's admin) | Member |
|---|---|---|
| Add, turn off or reset an account; make another super user | yes | no |
| Run the hub: updates, modules, backups, restore | yes | no |
| Turn **Erase for good** on or off for the household (section 5) | yes | no |
| Say yes to a connection getting **household** lists | yes (every super user, if there are several) | may ask |
| Say yes to a connection getting **their own** lists | own only | own only |
| See another person's own records | **no** | **no** |
| Stop a connection that gets household lists | yes | only their own connections |
| Add a program or a device for themselves | yes | yes, within what they may see |

- **Super user** is today's *owner* (0309) with a clearer name. At least one always stays on.
- "Every super user says yes to more; any one of them can say less" is User 1's choice of 18 December.
- Not seeing other people's records follows "Everything is consent based". It is a rule the program keeps, not a
  lock: whoever controls the hub's disk can read its files. That is why a person's own records do not go to the
  hub unless they choose it (section 2).

### Whose records
Kept from decision 0311: health lists, private lists and Money belong to one person (or to a child, seen by the
carer); every other list belongs to the household. The owner travels with a record when it syncs.

## 2. Devices

### What a device is
- Each device has its **own store**: its own database, backups and history. It never opens another's file.
- Each has an **identity**: a random ID and a private key made on that device, in `data/secrets/`, outside the
  database. So a copied or restored database never pretends to be another device, and a backup put on a new
  computer arrives with no live connections (this settles a question 0100 left open).
- Each has a name the household chose and **belongs to** one person, or to the household (a kitchen tablet).

### Hub, laptop, phone, tablet
| | Hub | Laptop or desktop | Phone or tablet |
|---|---|---|---|
| Role | The one others sync with; settles which change came first | Full program, own store | An app with a smaller store of chosen lists |
| Belongs to | The household | A person | A person, or the household |
| On | All the time, ideally | When used | When used |
| Listens for others | Yes, but only for connected devices on the private network | No, it calls the hub | No, it calls the hub |
| Runs programs through the API | Yes | Yes, its own | No |

- **A hub is a role, not a special product.** Any computer running Dashboard Plus can be switched to it. A Linux
  computer that is always on is the best fit, and is what User 1 described.
- **There is one hub per household.** Laptops and phones sync with the hub, not with each other. That keeps one
  place that decides order, as 0089 chose with its "main".
- A household with no second device has no hub, and nothing changes.

### What each device holds
A device holds what its connection was given, plus whatever is typed on it. Nothing else. So:
- User 2's laptop holds the household lists it was given and all of User 2's own records.
- **User 2's own records stay on the laptop** unless User 2 ticks them for the hub. If they do not, the hub never
  has them, and only the laptop's own backups protect them. The page says exactly that beside the tick.
- User 1's phone gets User 1's own records only if they are on the hub, since the phone syncs with the hub.
- A device that belongs to the household gets household lists only, and no sensitive details unless approved.

### Offline
- Every device works with no hub in reach. The badge (0082) says "Last synced yesterday at 6:40 pm · 3 changes
  waiting here".
- A choice to give less takes effect on the hub at once and on the other device when it next connects. The page
  says so: a device that is switched off cannot be told.
- A device not heard from for 90 days is paused, and a person at the hub lets it back in.

## 3. Connections

### One model, three kinds
| | Device | Person | Program (the API) |
|---|---|---|---|
| Other end | A device of this household | Another account | An AI, a script, or later an outside service |
| Proves itself with | Its device key | Being signed in | An API key, shown once, kept as a fingerprint |
| Can be given | Look; send changes | Look (change later, if wanted) | Look; suggest |
| Its changes | Saved or wait on Review (question 5) | None at first | Always wait on Review (0068) |
| Sits behind | The account the device belongs to | The two people | The account that added it |

All three are one list on one page, **Settings, Connections**, with the same card, ticks, second approval, Stop
button and record of what crossed. There is no separate Helpers page, sharing page or pairing page.

A connection has two directions and each is set where the records are. For the hub and User 2's laptop, a super
user ticks what the hub gives the laptop, and User 2 ticks what the laptop gives the hub.

### Making a connection
**A program.** Settings, Connections, **Connect a program**; name it; tick lists; second approval if anything
ticked is sensitive; the key is shown once.

**A person.** Choose the person and tick lists of your own. They are told "User 1 would like to share 3 lists with
you" and say yes or no. Nothing is shared before the yes.

**A device**, which has the most steps because two machines must trust each other:
1. On the hub: **Connect a device**, its name, whose it is. A super user approves with their password.
2. The hub shows a one-use code, good for 10 minutes. The new device types or scans it.
3. Both screens show the same four words. A person says they match. If not, everything stops and is recorded.
4. The device's owner types their password on the device (section 1).
5. The super user ticks what the device gets, and the device's owner ticks what it sends back.
6. Only now does the first copy move. Cancelling before this leaves nothing behind on either side.

**A laptop that already has records** keeps them. The household lists it already had are backed up first, then
offered to the hub as additions on Review; nothing is matched or merged by guesswork. The person's own lists stay
where they are, now under their household account.

### Giving access, list by list
```text
What User 2's laptop gets                         [ Tick all ordinary lists ]
  Tools                    [x] share    sensitive: serial numbers, prices   [ ] include
  Household stock          [x] share    sensitive: prices                   [ ] include
  Pets                     [x] share
  A pet's vet visits       [ ] share    this whole list is sensitive
  Bills and policies       [ ] share    sensitive: amounts                  [ ] include
```
- Two ticks per list at most: **share**, and **include its sensitive details**. The second is always separate.
- A shared list includes records added to it later. The screen says so. A list that arrives with an update or a
  newly switched on module starts unticked.
- One detail can still be left out of a shared list, folded under **Choose details**.

### Sensitivity tags
- Modules already mark private details and health or private lists. Those marks become one tag, **sensitive**, with
  a reason: medical, money, serial or registration number, or personal.
- Sensitive from the start: serial numbers, prices, amounts and balances, medical details, everything that is
  marked private today. A builder's test fails if a new amount, price or serial detail has no tag.
- The household sees every tag on one page and can mark more details sensitive. Doing so hides them at once from
  connections not given sensitive details. A tag the program put there cannot be removed: one wrong press should
  not make medical details ordinary, and they can still be shared with the password.
- **Free text is not checked for meaning.** A diagnosis typed in an ordinary notes box is shared with that list.
  The approval screen says "Notes are shared as written".

### Second approval
Shown before any of these take effect: including sensitive details; sharing a wholly sensitive list; adding a
device; giving a program everything; making someone a super user; turning Erase for good on.
- It opens as its own page (a pop-up where the browser allows) and names the connection and every sensitive thing
  being given, in household words. It asks for the approving person's **password**.
- It covers exactly what was shown, once. If the ticks change meanwhile, it asks again.
- A program can never approve, ask to be approved, or see that an approval is waiting.
- Giving less never needs it.

### "Give it everything" for a local program
A program that really stays on this computer may be given everything the program holds, by one explicit tick and
the second approval. The note reads: "Only do this if the program runs entirely on this computer and sends
nothing over the internet. Dashboard Plus cannot check that for you." It covers what the person behind it may see,
not other people's own records.

### What decides whether something crosses
One function answers for every page, export, sync and API route. The narrowest answer wins:

1. **Never stored:** passwords, ID numbers, full card or account numbers (0141). There is nothing to share.
2. **Never leaves:** details a module fixes to the device (0140).
3. **Kept on this device:** a person marked the list or detail "Only on this device".
4. **The person behind it:** what that account may see (section 1).
5. **This connection's ticks,** and whether sensitive details were included.

### Changes coming back
- The hub gives each accepted change its order. Two people changing *different* details of a record is not a
  clash. The same detail changed on both sides goes to Review, showing both; neither is lost.
- Stock in and out entries from both sides are always kept, and amounts are worked out again, never copied.
- A delete against a change goes to Review. An *erase* is different (section 5).
- Whether a trusted laptop's ordinary changes save straight away or wait on Review is question 5. 0089's default
  is that every row waits.

### Stopping
- **Stop** on either side: the key stops working at once, waiting sends are dropped, the card moves to
  **Stopped** with its history. Starting again is a new connection, from nothing.
- What was already copied cannot be pulled back, and the button says so. A stopped device that later connects is
  told, and offers its owner "Remove the household's records from this device" (with a backup first).
- **Pause** keeps the ticks and sends nothing.

### What crossed
Each connection's page has two lists:
- **Access:** each yes, change and stop: who, when, which lists, whether sensitive, and whether a password was
  used. Kept for good.
- **What crossed:** one line per connection, list and day: "14 records of Stock sent, 2 received; no sensitive
  details". Never a value or a record's name. Kept a year, then a monthly count.

Each person sees the lines about their own lists. A super user sees household lists, plus "User 2's own lists
synced", without saying which. It is an honest record, not a tamper-proof one: someone with the files can edit it.

### How devices reach each other
- Over the private network User 1 already chose in 0089 (Tailscale, or your own WireGuard). No router port is
  opened, and no company holds the records.
- The hub listens on that network's address only, on a separate door that knows only how to connect and sync.
  Pages, settings, backups and the API do not answer there.
- The private network is not trusted by itself. Each side also checks the other's device key and encrypts what is
  sent. Python has no built-in way to make such keys, so this needs one well-known library (question 9).

## 4. What happens to today's parts

| Today | Becomes | Notes |
|---|---|---|
| Settings, Helpers (0066, 0087) | Settings, Connections | The old address forwards. |
| Helper keys and fingerprints (0066, 0093) | Program connection keys | Existing keys keep working; making and changing a key stays as built. |
| Per-helper parts, lists, health tick, access hints tick (0305, 0308) | The connection's ticks | One set of ticks; the separate questions go. |
| "Private details are never returned" (0067) | Returned only when ticked and approved | Needs a new API version, so older programs see exactly what they do now. |
| Suggestions wait on Review (0068, 0085, 0173) | Unchanged | A program never saves by itself. |
| Connector for AI apps (0083, 0086, 0092) | Unchanged | It uses a program connection's key. |
| What your other computers get (0140, 0145, 0306) | Retired | One household-wide answer becomes ticks per connection. "Only on this computer" lives on as "Only on this device". |
| Pairing consent record (0302) | The connection's approvals | Never used; its "is this more than was agreed?" check is reused. |
| Permanent IDs, revisions, epochs (0100) | Kept | This is the base sync needs. |
| Change log with values, filtered as written (0100) | A log with **no values** | It says which record and details changed. Values are read and filtered when sent, once per connection, because one filter can no longer suit everyone. |
| Kept-here links and held details (0303, 0304) | Kept | A link to something not given still says only that it is kept elsewhere. |
| Main and members (0089) | Hub and devices | Same star shape. |
| Export and restore ask first (0307) | Kept | A restore never brings back a stopped connection or a wider tick. |
| Who uses Dashboard Plus (0309) | Accounts | Same IDs; owner reads "super user". |
| "On this computer only" badge (0082) | Kept | It now counts connections. |

### Renaming "helper"
**Decision (User 1), 22 December 2026:** "Rename helper to connections is fine, just make sure it makes sense in
the context". Every place the word is used, with its new wording, is in
[helper-to-connection-wording.md](helper-to-connection-wording.md). The rule it follows:

- A **connection** is the link: what you make, tick, pause and stop. "Connections", "Stop this connection".
- What is at the other end does the reading and suggesting, so it is named for what it is: the **program**, the
  **device** or the **person**, or better, its own name. "Receipt reader suggests adding 6 tins", never "The
  connection suggests".
- A person's own account is never called a connection.

## 5. Erase for good, once accounts and sync exist

**Decision (User 1), 22 December 2026:** "Erase for good is fine to be completed. I think it should be an admin
level choice. As in maybe I want all the house records to never be deleted. Or maybe I don't care or want a
clearer look over data integrity".

Decision 0335 is being built separately as a household switch, **off by default**: ordinary delete stays undoable,
and erasing is not offered until the switch is on. This design changes who holds the switch and how far it reaches.

**Who**
- The switch becomes a super user permission. Turning it on needs the second approval; turning it off never does.
  Either way it is a line in history with who and when. Before accounts have passwords, it stays 0335's switch.
- The hub's switch applies to household records on every connected device. A device cannot turn it on for itself.
- A person's **own** records are their own to erase, whatever the household switch says (question 8). A super user
  cannot erase them, because a super user cannot see them.
- A program can never erase, or suggest erasing.

**Everywhere, not just here.** Erasing on one device while a copy lives on another would be a false promise:
- An erase leaves an **erased marker**: the record's permanent ID, its list, when and by whom. No value, name or
  reason.
- The marker goes to every device that ever received the record, even if its tick for that list has since been
  taken away. Each device scrubs the values from the record, its history, waiting suggestions and changes, and its
  own backups, as far as 0335 does on one computer.
- **An erase always wins.** A change typed on an offline laptop cannot bring an erased record back; the person is
  told it was erased.
- Markers are kept for good, and also beside the database, so restoring an old backup applies them again.
- The page tells the truth: "Erased on 2 of 3 devices. User 2's laptop has not connected since 3 December." A
  stopped or lost device, a printout, and whatever a program already read cannot be reached, and it says that too.
- If the switch is off, a marker for a household record is refused by the hub, so a changed device cannot wipe it.

**Data integrity.** With the switch off, nothing a household recorded is ever truly gone: deleted records and
history stay. A later page could show this at a glance (deleted, erased, and by whom). It is not planned here
until User 1 says what "a clearer look" should show.

## 6. Moving existing households across

**The rule: nothing is lost, and nobody gains access because of an update.** The usual backup is made first.

| A household has | After the update |
|---|---|
| One person, one computer | The same as today: no login, no password, no new question. |
| Somebody in Who uses Dashboard Plus | The same people and IDs. Owners read "super user". Still no sign-in until it is turned on. |
| Helpers with keys | The same keys and the same lists, now as connections of the first super user. |
| A helper with the health or access hints tick | Those two pause until a person confirms them once with a password. Ordinary lists keep working. |
| "Shared" answers for other computers | Not turned into access. No computer was ever connected, so no yes was ever used. They are shown once as a suggestion when the first device is added. |
| "Only on this computer" answers | Kept, as "Only on this device". |
| A waiting change log | Emptied and restarted; it was never sent. Each record's own history is not touched. |
| Records, links, history, backups, Review | Untouched. |

- An older backup can still be restored. It goes through the same steps, and today's stricter answers win.
- **Moving to a hub:** put a backup on the Linux computer, restore it, switch it to hub, then connect the old
  computer as a device. The old computer keeps its own backup throughout.
- If PRs #416 to #418 are never merged, no household has PIN, ownership or sharing tables to convert.

## 7. What could go wrong, in plain words

| Risk | What protects you | What does not |
|---|---|---|
| **A laptop or phone is stolen** | It holds only what it was given. Stop it on the hub and it gets nothing more. The computer's own disk encryption. | Stopping cannot erase it. Dashboard's files are not encrypted, so with no disk encryption the thief can read them. Setup asks "Is this device's disk encrypted?" and links to how. |
| **A curious family member** | Each person's own records are hidden from everyone else, the super user included. Sign-in and the 30 minute time-out. Sensitive details need a password to share. | Someone with an administrator login on the same computer can open the files. |
| **A nosy or malicious program** | It sees only ticked lists and never more than its owner sees. It cannot approve, save, erase or change access. Limits per minute and per day. The What crossed list. | Anything it did read may already have been sent elsewhere. Text in your records could trick an AI, but it can still only suggest. |
| **The hub is broken into** | Records never given to the hub are not there. No bank passwords, ID numbers or full card numbers exist to find. Devices keep their own copies and backups. | Everything the hub holds can be read or changed, and it could send bad changes or erases to devices. Each device makes a backup before a large change, and warns before erasing many records at once. |
| **Someone copies a backup** | Keys and device identities are not in it. Passwords are only slow scrambled checks. | The records in it are readable. |
| **Someone on the home Wi-Fi** | The hub does not listen there, and every device must prove its key. | Nothing more than today. |
| **Someone sneaks in during setup** | One-use code, 10 minutes, four matching words, a password. | A person who presses "They match" without looking. |
| **A family member's password is reset to snoop** | The person is told at next sign-in who reset it and when. | It is noticed afterwards, not prevented. |
| **The hub's disk dies** | Backups to a second place; each device still has its copy. | Anything only the hub held since its last backup. |

Passwords, ID numbers, and full card or account numbers are still never stored in records.

## 8. What to keep from PRs #416 to #418

**Recommendation: do not merge them.** They put everyone on one computer behind a PIN, which is not the shape
asked for. Keep the branches as a parts shelf, take the tests first, and close each PR with a link to the stage
that used its parts.

| PR | Reuse nearly as it is | Redo |
|---|---|---|
| **#416** sign in with a PIN (0310) | scrypt hashing with stored settings and per-secret salt; the growing wait after 5 wrong tries; one-time recovery code; first secret must be changed; session signing, time-out and signing out everywhere; naming the person in history; reset file; "restore keeps today's sign-in"; tests that no export, sync or API can read the tables | The PIN as the account's only credential (password first, PIN optional per device); offering sign-in only at two people; hash strength (review against current guidance); the page words; migration number |
| **#417** whose records are whose (0311) | Which lists are one person's; owners kept beside records; who owns a new record; carers for children; hiding through one view per list, so no page can forget; history filter; speed tests | "API, sync and backups still read everything" (the API and sync use the same one check now; backups still hold all); owners must travel between devices; the Who uses page words |
| **#418** sharing between people (0312) | Offer, yes, no and stop; every owner's yes for more, any one for less; see-only rules; handing a record over; changing a carer; "restore keeps the stricter"; the waiting-for-your-yes line; export tick | Its own tables and page (it becomes a connection); offers fixed to today's records (a shared list now includes later ones); sharing one record or subject returns later as an extra; reaching the other person's device |

Useful drafts in `workbench/drafts/`: the pairing screens and security review brief (`sync/`), the consent ledger
(`accounts_consent/LEDGER.md`), and the first phone plan (`phone/PLAN.md`).

## 9. Delivery, in small pull requests

Each row is one pull request (a few may split), ships by itself, has its own decision record, and leaves
single-person households unchanged. "Q" is the question in section 11 that must be answered first.

| # | Pull request | What a household notices | Proved by | Needs |
|---|---|---|---|---|
| 1 | **Sensitivity tags:** one tag with a reason, one page listing them, mark more | A page, What is sensitive | Every private detail is tagged; what each key and export returns is unchanged | – |
| 2 | **Connections underneath:** new tables and the one deciding function; keys move onto them | Nothing | Every existing API test passes untouched; each example household gives the same answers before and after | – |
| 3 | **Settings, Connections, and the rename** (split: pages and addresses; Help, connector and guide; code names) | One page replaces Helpers; new ones start with nothing ticked | Old addresses forward; old keys and app settings work; a test finds no "helper" in household wording; phone-width and screen reader checks | – |
| 4 | **What crossed:** both lists | Each connection shows its record | No value or record name in any line; bounded size | – |
| 5 | **Account password and second approval** (parts of #416) | Asked only when first needed | Wrong tries, recovery, changed ticks ask again; nothing can read the hash | Q4 |
| 6 | **Sensitive details for programs,** and "give it everything" (new API version) | The second tick works | The old API version still never returns them; stop works on the next request | – |
| 7 | **Sign-in on a shared device,** optional PIN (rest of #416); **Erase for good** becomes a super user permission | Offered when two accounts use a device | #416's tests, reworked; a member cannot turn erasing on | Q4 |
| 8 | **Whose records are whose** (#417) | Own records hidden from others | #417's tests; a program sees only its person's records | Q2, Q7, Q8 |
| 9 | **Device identity and name,** no network | This device has a name | A restored or copied database gets a different identity | – |
| 10 | **Change log without values,** filter per connection, "Only on this device" | The old sharing page becomes a short one | Marked test values never appear in the log; two connections with different ticks get different copies | – |
| 11 | **Independent security review** of this design and a small two-computer trial; add the encryption library | Nothing | Written review; no open critical or high finding | Q9 |
| 12 | **Connect and stop a device:** code, four words, password, key. No records move | Two computers show as connected | Wrong words, reused or late codes, wrong key, stop from each side; the listener answers nothing else | Q1 |
| 13 | **Hub to device:** first copy, then changes, look only, **with erase markers** | The laptop shows household lists, offline too; an erase reaches it | Copy equals what was ticked; cut off mid-way is safe; taking a tick away; an erased value is nowhere on either device | Q3 |
| 14 | **Device to hub:** changes, Review, clashes, erases | Both can add and change | Offline on both sides; same change twice; clashing details; stock totals; a late change cannot revive an erased record | Q3, Q5 |
| 15 | **When things break:** restore, new hub, lost device, long away | Clear words for each | No restore brings back access or an erased record, or deletes others' records | – |
| 16 | **Linux hub package:** starts by itself, updates, backups to a second place | One guided setup on Linux | Clean install, restart, update, restore on a real machine | Q1 |
| 17 | **Sharing between people** as a connection (#418) | Share a list of your own | #418's tests, reworked; reaches the other person's laptop | – |
| 18 | **Phone app** (its own plan; roadmap M3b) | Phones and tablets connect | The same connection tests, on real phones | Q6 |
| 19 | **Programs on other devices, and outside services** (with roadmap M5) | API beyond this computer | A fresh security review | later |

- **Order.** 1 to 6 improve what exists and need no network. 7 to 10 prepare. 11 is a gate: nothing listens
  beyond the computer before it passes, as 0089 requires. After 14, User 1's hub and User 2's laptop work with
  any computer as the hub; 16 makes it a proper Linux hub.
- **0335 can ship at any time** before stage 7. From stage 13 no erase may ship without its marker.
- **Question 10** can change the order, but 8 must come before 13, so that a device never receives another
  person's own records.
- **Once accepted**, stage 2 also updates DESIGN and VISION (its non-goal about other computers).

## 10. Not in this design
- An online account, a company server, or opening a router port.
- Two hubs, or devices syncing directly with each other.
- Sharing with another household, a club or a small business (User 1's wider idea of 4 December). The person
  connection leaves room for it.
- Dashboard encrypting its own files (question 9 covers only what is sent).
- Wiping a lost device from afar.

## 11. Questions for User 1

One line each is enough. "Use your picks" accepts them all.

**Answered 22 December 2026 (Decision (User 1): use the picks):** questions 2, 3, 4, 5 and 8. They are recorded in
decision 0334. Question 1 (the hub has a screen) and question 6 (plan for a real app) were answered the same day.
Questions 7, 9 and 10 are still open.

1. **Will the Linux hub have a screen, or sit in a cupboard?** *Pick: start with a Linux computer you can open a
   browser on; the no-screen version after that.* Why: setting up a box with no screen needs a safe way in from
   another computer, which is extra work.
2. **As super user, should you be able to see User 2's own health, private and Money records?** *Pick: no.* Why:
   you said everything is consent based, and they can always share them with you.
3. **Should each person's own records also be copied to the hub?** *Pick: only if that person ticks it.* Why: what
   is not on the hub cannot be read there. The cost is that only their own device's backups protect those records.
4. **One password per person, with a PIN as an optional shortcut on each device?** *Pick: yes, and sensitive
   approvals always need the password.* Why: a 6 digit PIN is easy to type and also easier to guess.
5. **When User 2 changes something on their laptop, does it save straight away or wait for your OK on Review?**
   *Pick: your own devices save straight away; other people's wait until you tick "save straight away" for that
   connection. Clashes always wait.* Why: safe to begin with, without you approving every tin of beans for ever.
6. **Phones: a real app that works away from home, or first a web page that works only when the phone can reach the
   hub?** *Pick: the app.* Why: it matches "data storage tied to a device" and avoids opening the whole program to
   the network. It will take longer to arrive.
7. **Which lists belong to one person instead of the household?** *Pick: health, private lists and Money.*
   Documents or Wine could be added; say if so.
8. **When Erase for good is off for the household, may a person still erase their own health, private or Money
   records?** *Pick: yes.* Why: your switch protects the house records; those records are theirs. Say no if "never
   deleted" should cover everything.
9. **May we add one well-known, free encryption library, used to connect devices safely?** *Pick: yes.* Why: Python
   has no safe way to do this alone, and we should never write our own.
10. **After the new Connections page, what matters most?** *Pick: hub and laptop, then sharing between people, then
    phones.* Why: phones and sharing across devices both rely on the hub working well.
