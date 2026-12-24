# 0375. Each list belongs to everyone, one person or a group

- **Status:** Accepted, first of three steps built; the other two are 0378
- **Date:** 2026-12-24
- **Decided by:** User 1 for the shape; Claude for how it is built (delegated)
- **Builds on:** 0371 (the answer this carries out), 0115 (links into a part that is off), 0351 to 0353 (what is
  sensitive, connections, what crossed), 0367 to 0369 (passwords, the second approval, sign-in), 0372 (earlier ticks)

## In plain words
With sign-in on, you choose who sees each list: everyone in the household, only one person, or a group you make.
Whoever is not meant to see a list does not find it anywhere. Every list starts with everyone, so nothing changes in
your home until you change it.

## User 1's words
**Decision (User 1), 23 December 2026:** "Accounts are per person. Data can be set up in individual / private or joint /
group. It should be chosen. As a scout leader for example might need the medical information collected for the scouts on
hand for the group rather than just access to all private medical records. I guess private could work with limited shared
access, but I guess then I would need a specific group view to see shared data from others on one screen".

**Confirmed (User 1), 24 December 2026:** an owner for each list, named groups, limited sharing and a group view, built in
that order: owners and groups first, then limited sharing, then the group view.

## What we chose
- **Three kinds of owner:** everyone in the household (where every list starts, also ones a later update brings), one
  person, or a group. Settings, **Who sees each list** shows and changes it, with one line in history each time.
- **Groups** have a name, leaders and members. Whoever makes one is its first leader; leaders add, take out and rename,
  anyone may leave, and one leader always stays. The household is a group too: everyone in Who uses Dashboard Plus, looked
  after by its owners. A group you are not in is never mentioned to you.
- **Who may change it:** whoever looks after the list. An owner for the household's lists, the person for their own, a
  leader for a group's. An owner has no way into a member's own list from here.
- **It needs sign-in,** because the program has to know who is looking. While sign-in is off, nobody in particular is
  looking, so only the household's lists show. A private list waits, unharmed, until sign-in is on again. This is so
  that turning sign-in off, or the file that clears every password, never opens somebody's list.
- **One place decides, everything else repeats it** (`core/users_owners.py`, `hidden`). Each request works out once which
  lists its person may not see and takes them out of the list of lists that every page, sheet, export, count, picker and
  connection is built from. An address with a hidden list's name answers "not found", like one that never existed.
- **A second net.** For that request, the program's own tables that name lists (suggestions, views, What crossed, kept
  counts) are read through temporary views that leave those rows out, and while a page only reads, the hidden lists
  themselves read as empty. A page that forgets to ask shows nothing instead of too much.
- **Lists that work as one have one owner:** an item with its batches and stock in and out, all of Money. A list that
  cannot be read without another (a treatment without its pet) is hidden along with it. The page says so before you save.
- **A link into a list you cannot see** is kept as saved and not shown or changed, as for a part that is switched off.
  Deleting something a hidden list points at says "something else that is kept", never what.
- **Sensitive lists ask for your password,** whoever owns them (0368): to change the owner, and to add somebody to a
  group that has one.
- **A connection belongs to whoever made it** and reads at most what that person sees. One from before, or made while
  sign-in is off, is the household's and reads only the household's lists. Others see that it is there, and can turn it off, but not
  widen it or see what crossed. The yes for something sensitive comes from whoever looks after that list.
  A new owner takes the tick for the list off every connection, since somebody else gave it.
- **A restore keeps today's choice** for every list and group. A list that was private in the copy and is the household's
  today comes back private.
- **Core migration 0032** adds groups, members, owners of lists, and whose each connection is. A list with no row is the
  household's, so an older data file needs nothing filled in.

## Why we chose it
- The owner belongs to a whole list because that is how the household already thinks about sharing (0145, 0308), and a
  rule for each record would be easy to get wrong and hard to check.
- "Not found" rather than "not allowed": a private list that says it is there has already told somebody something.

## What the next two steps add
- **Limited sharing:** let somebody see part of a list you own, such as chosen records or details, for reading. Its place
  is `hidden` and `seen`, which already answer for one person at a time.
- **The group view:** one screen with what others have shared with a group, such as the medical details a scout leader
  needs at hand. It will read through the same place, once for each owner.

## What else we considered
- **Hide lists while showing that something is hidden:** simpler to explain, but it tells people about private lists.
- **Keep a private list open when sign-in is off:** then anyone could turn it off to read it, or clear the passwords.

## Downsides and limits
- The records are one file. Somebody with the computer's own administrator login, or a backup, can read all of it, until
  stored data is encrypted (0371).
- An owner can give a member a new password (0367) and then sign in as them. History shows it.
- A restore puts every list back to that day, also ones the person pressing it cannot see. The page says so.
- Days when a page left something out keep no figures for later months (days of cover, running low, questions looked at).
- A group cannot be deleted yet. One that is empty of lists does nothing.
- When somebody is turned off, lists that are only theirs are shown to nobody until they are turned back on.
- How many people and pets live here, set in Settings, is still for everyone.
- "Only me" on a view in My views is still a mark (0342). A view about a hidden list is hidden with it.

## Checks
`tests/test_owners_groups_0375.py`, with every address that takes a list's name, and a walk through every kind of page of a
full example household that looks for anything from a hidden list.
