# Secure by default, and creating or joining a space

Status: **for review by User 1**, 27 December 2026, from their first look at 2.0. Nothing here is built. What User 1
said is a decision; how to do it is Claude's proposal. Questions are at the end.

## What User 1 decided

**Decision (User 1), 27 December 2026:**

- "I want to opt in for full security as default. I should start by making an account, username, password, recovery
  codes and app based 2fA as an option."
- "All files should be encrypted at rest by default." "Our app is secure, so the users will have to adapt to our
  encryption standards."
- "Users can allow access to data through the api but the api can never access" the consent settings, so it can never
  change the access a person has given. (Read as "never"; to confirm.)
- Step two is where it runs: "Are you starting a new database? or are you connecting to an existing home or
  organisation?" "When you create the database you are in control of the data; when you join a database you are
  connecting to someone else's."
- It is for homes and community groups: scout halls, potentially schools, and others, who drop the modules that do not
  fit.

This replaces "off until the household turns it on" in decisions 0367, 0369 and 0376.

## In plain words

Opening Dashboard Plus for the first time makes an account, then asks whether you are starting something new or joining
something that exists. Records are always encrypted; there is no switch to turn that off. A program you connect can
read or suggest what you ticked, and can never touch who has access. The app opens in its own window, because an
ordinary browser's extensions can read the page.

## Where 2.0 is today

| Wanted | In 2.0 | Gap |
|---|---|---|
| Account first | Setup asks about the home first; passwords are optional | Order, and required |
| Password | Built, one per person | Required from the start |
| Recovery codes | One code per person | A set, and it cannot open encrypted records |
| Sign-in app codes (2FA) | Not built | All of it |
| Encrypted records and backups | Built, off by default | On always; move existing households across |
| Everything in the data folder encrypted | `data/secrets/` holds the home certificate's key and other keys as plain files | Encrypt it |
| Create or join | Create only; a phone or second computer is added from Settings | The question, and joining as a person |
| API cannot touch access | True: see below | A test that keeps it true |
| Several people editing | Works, with one real fault: see below | The fault |

## Rules that never bend

1. **Encryption has no off switch.** Records and backups are encrypted from the first save. Exports and prints a person
   makes are readable by design, and the page says so each time.
2. **A connection never reaches consent.** No API address changes accounts, passwords, sign-in, sharing, groups,
   owners, connections or encryption, and none is ever added. A connection can read only what it was itself given.
3. **Changing access takes a person's password,** typed then, even while signed in.
4. **Nobody can be locked out by one lost item, or let in by one stolen item.**

**Rule 2 today:** the API has eleven addresses. Nine only read. Two accept something: a suggestion, which waits for a
person on Review, and a greeting. No address changes access, and the API's key does not open the program's own pages.
The build adds a test that fails if an address is added outside a fixed list.
**Its limit:** a harmful program running on the computer as the same person could copy what that person can do. No app
can fully prevent that, and rule 3 is what limits it.

## Is the browser a weak point? Yes

Extensions such as shopping helpers usually ask to "read and change all your data on all websites". That includes pages
on this computer. **Tested on 27 December 2026** in Chromium with a made-up extension holding that permission: with the
records encrypted, it read a stock item's name from the page and could reach the forms on the connections page. So it
could also press buttons. Encryption, TLS and our page rules do not stop this, because the browser has already
unlocked the page for the person looking at it. Nothing here says any particular extension does this.

| Way to open the app | Extensions kept out | Cost |
|---|---|---|
| Today: a tab in the usual browser | No | None |
| **A. Edge or Chrome in its own window with its own empty profile** | Yes, unless a workplace forces one on every profile | Small. No new library. Needs a fallback where neither is installed |
| **B. The program's own window**, using the web view built into Windows and Mac | Yes | Medium. A new library, and more to test on each system |
| C. A full desktop app that brings its own browser | Yes | Large downloads, and constant security updates to ship |

**Recommended: A first, then B.** Turning extensions off with a browser setting is not enough: in the same test the
extension still read the page. The separate empty profile is what matters. A joined phone or laptop still uses its own
browser, so the same warning belongs on its connect page.

**Until then:** in Chrome or Edge, open the extension's details and set **Site access** to "On click", or use a separate
browser profile with no extensions as the default browser.

## How many people at once?

**Tested on 27 December 2026** on a 4-core Linux machine, with simulated people pressing something about every five
seconds, one press in five a save. All on one machine, so home Wi-Fi and its encryption are not included.

| Household | People | Typical page | Slowest 1 in 20 | Typical save | Saves lost |
|---|---|---|---|---|---|
| Small (2 MB), encrypted | 50 | 0.01 s | 0.05 s | 0.02 s | none of 40 |
| Large (14 MB), encrypted | 25 | 0.02 s | 0.08 s | 0.06 s | none of 20 |

- **A fair promise is about 25 people active at once,** viewing or editing, on an ordinary computer. It handled about 50
  presses a second when small and 25 when large, whoever made them.
- Saves take turns; there is no separate limit for editors.
- **Set limits today:** 50 paired devices, 60 open connections from other devices, 16 for each device.
- A slow USB stick or an old computer will manage fewer. Encrypted saves rewrite the whole file, so they slow as it
  grows; 0376 says to look again at 50 MB.

**Fixed on 27 December 2026 (decision 0404).** The fault: the second save won silently. Two people open the same record; the first saves a note; the second, whose
page still shows the old version, saves too. The first person's note is gone from the record with no warning. It can be
found in History, but nobody is told. This was reproduced on 27 December 2026 and affects the ordinary edit page. Mark
done and similar buttons already refuse in this case. Now the page remembers what it
opened, and a save on an older version shows both and asks.

## First run

**Step 1, your account.** Username, password (the existing rules), then the recovery sheet to print or save, with a check
that it was kept. Then: "Add an authenticator app?", which can be skipped. The account exists only on this computer; nobody signs up anywhere.

**Step 2, where your records are.**

> **Start something new.** You are in control of the records, who can see them, and the backups.
>
> **Join a home or group.** You are connecting to somebody else's records. They decide what you can see, and can see and
> keep what you add.

- **Start:** a home, or a group (scouts, school, club, other). The answer only chooses which modules begin on. A group
  does not see Pets, Wine or Medicine unless it looks for them.
- **Join:** type or scan a one-use invitation from an owner, who approves it and chooses the role. The person makes their
  own password; the owner never knows it.
- **One person can be in several,** such as their home and the scout hall. Each is its own encrypted file, with a clear
  name at the top of every page and nothing shared between them.

**Roles:** Owner (access, backups, modules), Editor, and Viewer. Viewer is new. A group is asked to have two owners.

## Keys, recovery codes and 2FA

These do different jobs, and the pages must not blur them:

| | Protects against | Does not |
|---|---|---|
| Encryption | A stolen computer, stick or backup | Somebody using the open program |
| Password | Somebody else at the keyboard, or opening the file | |
| App code (2FA) | A stolen password used from another device | A stolen file: the code is checked by the program, not built into the encryption |

- **Today, one password opens the file for everyone.** That does not suit a group. Each person gets their own way to
  unlock the same data key, so a password can change, or a person leave, without touching the others.
- **The recovery sheet** holds one long recovery key that can open the records, and ten one-use codes for a lost phone.
  It replaces the Secret Key page, where losing both items loses everything.
- **The trade-off:** whoever finds the sheet and has the file can open the records. That is the price of not losing them.
- **When somebody leaves,** their access stops at once and the data key is changed. A copy they already had stays
  readable to them, and no program can change that.
- App codes follow the common standard (RFC 6238), which needs no new library. They need the computer's clock to be right.
- Reviewed by somebody independent before it is called finished. This is the part that must not rely on us alone.

## Limits to be honest about

1. **Joining works only on the same home network today.** A scout hall's leaders at home in the evening could not
   connect. That needs an always-on computer they can all reach safely, which is a separate, larger decision.
2. **Schools and scouts hold children's details,** often medical. Laws on that differ by place and are stricter than for
   a home. Before this is offered to schools, somebody qualified should review it. Start with groups' equipment, halls
   and stock, not children's records.
3. **Existing 2.0 households** need a careful one-time move to encryption: a backup first, the recovery sheet, then the
   change, with the plain copies dealt with openly.

## Stages

| Stage | What changes | Size |
|---|---|---|
| 1. Fix the silent overwrite: **done** (0404) | Two editors are warned and nothing is lost | Small |
| 2. Its own window | Extensions kept out (option A) | Small to medium |
| 3. Account first, always encrypted | New first run, own key per person, recovery sheet, moving 2.0 households | Large |
| 4. App codes | Optional 2FA | Small, after 3 |
| 5. Start or join, roles, group starting sets | Invitations, Viewer, several spaces | Large |
| 6. Joining from outside the building | Its own plan first | Large |

**Before `v2.0.0`:** stages 1 to 3 at least. It is far easier to start households encrypted than to change them later, so
2.0 should stay a beta until then.

## Questions for User 1

1. **The API rule:** is "a connection can never change anybody's access" right?
2. **Losing everything:** may one recovery sheet open the records (recommended), or must a lost password and Secret Key
   mean they are gone, as today?
3. **`v2.0.0`:** wait for stages 1 to 3 (recommended), or publish now and make this 2.1?
4. **2FA:** optional for everyone (as asked), or required for owners of a group?
5. **A password at every opening:** always (recommended), or may a home choose "remember on this computer"?
6. **First groups:** is equipment and halls first, children's details later, acceptable?
