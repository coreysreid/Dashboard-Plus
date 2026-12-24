# 0381. Sync between a household's computers, directly over the home network

- **Status:** Accepted, first version; the choices below are for User 1 to review for 2.1
- **Date:** 2026-12-24
- **Decided by:** User 1 (that it is built now, and that recommended choices are taken); Claude (how it is built)

## In plain words
Two or more computers in one home can each keep a full copy of the household's lists. Press **Sync now**, and they swap changes directly over the home network, encrypted, with no internet and nobody's server. If both changed the same thing, the household chooses; nothing is overwritten silently.

## What we chose
**Decision (User 1), 24 December 2026:** "Logins, then sync, then phones".
**Decision (User 1), 24 December 2026:** "Implement recommend decisions based on previous answer and I'll review what's published on the 27th and we can push a 2.1 with any changes that might be needed."
**Decision (User 1), earlier:** changes work "similar to Anki's sync or maybe even like git" (0089); "the data should be consent based" (0140).

The rest is **Project decision**.

- **Off until asked.** Settings, Sync. It needs Sign-in on at both computers, and Other devices at home (0377) on at the main one. An owner types their own password to turn it on, make a code, join, or say yes to more. Turning it off or taking a computer off asks nobody.
- **One main computer.** Every other computer joins it and starts each sync. A joined computer opens no door of its own.
- **Joining.** The main computer makes a code of six groups of four. The first eight characters are a one-use secret (ten minutes, five tries, in memory only). The other sixteen are a mark of the main computer's home certificate. The joining computer fetches that certificate, checks the mark before it sends anything, and from then on trusts that certificate alone. It gets a random key; the main one keeps only its SHA-256. Keys are in `data/secrets/tls/computers.json`, marked with the computer they belong to, never in the data file, a backup, an export or a log.
- **What may cross.** For each list: does the person that computer belongs to see it on this computer (0375), does the household share it (0140, 0306), and was it agreed when the computers were joined (0302)? The strictest answer holds, and **both** computers must say yes. A detail or list either side keeps is not sent. Less sharing holds from the next sync; more waits for a fresh yes. A list that is one person's goes only to that person's own computer, only when it is only theirs on both, and only after they said yes themselves with their own password. Another person's private list is not sent and not named.
- **What changed.** For each joined computer, the main one keeps one-way marks of what both last agreed on, per record and detail. If only one side differs from that, that side is the newer one and its value is taken. If both differ, it is a conflict. This is how git compares two versions with the last one they shared. **No clock is compared**, so a computer with the wrong date cannot win. The task suggested a change log with a logical clock. The change log of 0100 was not used for this, because it writes nothing for a list kept here or not answered yet and does not say what the other computer has seen. Its permanent IDs and its epochs are used.
- **Deletions** are the marks 0100 already keeps: a deleted record stays as deleted, crosses as deleted, and can be restored on either computer. A missing record is never read as deleted.
- **Needs a choice**, on Review on both computers: the same detail changed on both; a record deleted on one and changed on the other; a record deleted on one that something on the other still needs. Each computer keeps what it has until somebody chooses, on either one. A private detail waits behind Show. Only people who see the list see the choice.
- **Stock amounts.** Two people each taking some from the same batch is not a conflict: both changes are added up. Different units, or a result below nothing, is a choice.
- **Safe to stop anywhere.** Each computer saves its part in one transaction. What the joined one saved but could not report is kept and told next time. A repeat changes nothing.
- **After a backup is put back** on either computer, what was agreed is forgotten. Every difference is asked about, and nothing is deleted.
- **Encrypted records (0376).** Both computers encrypted, or neither. Otherwise nothing is sent, so a sync cannot leave a plain copy of encrypted records.
- **Every value is checked** by the receiving computer as if it had been typed there. A record that does not fit its rules is not saved, and Review says so on both.
- **History** has one line per sync (counts and the computer's name), and each changed record says it came in a sync.
- **Before the first sync** each computer makes a backup.

Core migration **0035** adds four tables: the computers' last sync, the marks last agreed on, those not yet confirmed, and what needs a choice.

## Decisions taken for User 1 to review (2.1)
Each is the recommended choice, with the one not taken.

1. **A change made on only one computer is taken automatically.** Not taken: the main computer approves every row on Review, as 0089 first described. Two people's daily changes would be a lot of pressing.
2. **One main computer that the others join.** Not taken: any computer with any other. With one, there is one place that settles differences.
3. **A real conflict is asked about.** Not taken: the newest change wins by the clock, which silently loses the other one.
4. **Sync happens when somebody presses Sync now**, on the joined computer. Not taken: by itself every few minutes.
5. **Sign-in must be on at both computers.** Not taken: only at the main one. Without it, a computer cannot know whose it is.
6. **Both computers have encrypted records, or neither.** Not taken: a warning only.
7. **A person's own list goes only to their own computer, by their own yes, and only if it is only theirs there too.** Not taken: it arrives as only theirs by itself.
8. **A group's lists and details shared by What I share stay where they are.** Not taken: sending them to members' computers, which needs the same people and groups on each.
9. **Money, prices, and files kept with a record stay.** Not taken: sending them too. Money entries balance each other and need their own rules.
10. **After a backup is put back, every difference is asked about.** Not taken: the backup wins, or the other computer wins.
11. **Stock amounts changed on both are added up.** Not taken: asking each time.
12. **Every list that may cross is answered first** (shared or kept here), before a computer is joined, as 0306 says. Not taken: unanswered lists simply stay.
13. **Only on the home network.** Not taken: a private network such as Tailscale, for a computer away from home.
14. **Nothing is matched by name.** Two computers that both had "Rice" have it twice after the first sync. Not taken: guessing that they are the same.
15. **A record already shared cannot be erased for good** (0335 stays as it is). Not taken: a way to erase it on every computer.
16. **A detail the household marked sensitive (0351) still follows the list's sharing answer**, as 0351 decided; What crosses names it as private. Not taken: a mark also keeps the detail on this computer.

## Why we chose it
- It keeps every promise already made: the records are at home, consent is per list, and a person's private list is theirs.
- A question costs a press. A silently lost change is noticed months later, if ever.
- It adds no dependency and no new open port.

## What else we considered
- **Copying the whole data file** (a shared folder, a cloud drive): one side always loses its changes, and private lists go along.
- **A ready-made sync database:** a large dependency that does not know our sharing rules.
- **The stage 1 full copy** (0100, `sync.snapshot`): it has no answer for a second change in the opposite direction.

## What this costs us (the downsides)
- The main computer must be on, with Dashboard Plus open.
- Every sync sends every record that may cross, packed. This is simple and safe, and fine for a household. The limit is 16 MB packed; above it, the sync stops and says so.
- The marks of short values could be guessed by somebody who has the data file, but that file holds the values themselves anyway.
- What a computer has received cannot be taken back from it.
- Reminders moved between lists (0117), page arrangements, views, settings, the Shopping list and the people who use the program are each computer's own.
- Both computers need the same version of a part of the program for its lists to sync.

What was tried: the tests run two households in one process, over a real encrypted connection on this computer. They cover both directions, deletions, every kind of choice, private, group and kept lists, one encrypted computer and one not, then both encrypted, a stop at every step with a lost question or a lost answer, a restored backup, an older data file and a repeat. A separate run of random changes with random stops ended with the same records on both. **Not tried:** two real computers, real Wi-Fi, or Windows and macOS.

## How hard it is to undo
Easy for a household: turn it off, and each computer keeps its records. In the code: three `core/sync_*` files, one page, two templates and the lines that call them. The tables of migration 0035 can stay unused.

## Open items
- Sync by itself, at start, on closing and now and then.
- Money, files, group lists and limited shares.
- Phones (0089), which can use the same three steps.
- Sending only what changed since the last sync, for very large households.
- Showing on a joined computer which lists the main one keeps back.

## We should revisit this if
- Households press Sync now rarely and drift far apart, or meet many choices.
- Somebody's list appears on a computer where they did not expect it.
- A sync takes more than a few seconds.
