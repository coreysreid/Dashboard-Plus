# 0383. Unit conversions, Show all, printing private details, and a yes before a list is handed over

- **Status:** Accepted, built; the choices under "Decisions taken for User 1 to review (2.1)" wait for User 1 on 27 December
- **Date:** 2026-12-24
- **Decided by:** User 1 for what; Claude for how, by the recommended choice where one was open
- **Builds on:** 0371 (the answers this carries out), 0163 and 0182 (units), 0140 (consent), 0155 (My views), 0360 and
  0361 (redacted or detailed), 0307 (health lists in the export), 0367 and 0368 (passwords), 0375 and 0378 (owners, sharing)

## In plain words
Dashboard Plus converts the usual units by itself, and you can add your own, such as 1 scoop = 25 g for the dog food. The
sharing page is short until you press Show all. You can print private details when you mean to, and it asks each time.
Nobody is given a list without saying yes to it first.

## User 1's words
**Decision (User 1), 24 December 2026:** "Unit conversion should default to standards, but the house hold can add a custom
ratio. Dog food scoop = 25g or tsp = 5mm3 etc". "Add 'Show all' to the sharing page". Printing: all three of a detailed
print of My views, private Notes with a plain warning, and a detailed health export with its own tick and the password. The
held pull requests 416 to 418: "Rework on top of accounts". And: "Implement recommend decisions based on previous answer
and I'll review ... on the 27th and we can push a 2.1".

## What we chose
**Units.** `core/units_custom.py` is the one place that says whether two units convert. Standard units need no setting up.
Settings, **My own conversions** adds a ratio for one Stock item or for everything: type it, see what it means, save. Each
one added or removed is a line under Changes. They are used when food comes off Stock, in food totals and bars, in the
stock-used bars and Analysis, in the days of drinking water, and in Change unit. A page that converted something says so.
Nothing already saved is ever rewritten.

**Show all.** Each part of What your other computers get is one closed line that says how many lists are shared or not
answered. Show all opens every part and every list's details. It is a plain link, so it works without scripts.

**Printing.** Print detailed on a view, private Notes on a sheet, and the Detailed health download each name what they add
by its label, read nothing until the person says yes, and ask again every time. Each uses only the lists this person may see.

**Consent between people.** Giving a list to another person asks them first. It stays where it is until they say yes, and the
offer can be refused or taken back. **Stop seeing** puts away what somebody shares with you.

## The held pull requests
| Pull request | Kept, on today's code | Dropped, and why |
|---|---|---|
| 416, sign in with a PIN | Nothing to add: password, optional PIN, waits, recovery, idle sign-out and names in history are here since 0367 and 0369 | PIN as the only secret, the marker file, its own key file: replaced by those decisions |
| 417, whose records are whose | Nothing to add: hiding everywhere, for lists, is 0375 | An owner for each record, carers of a child, and giving every old record to the first owner: User 1 chose an owner for each list |
| 418, sharing by consent | The yes before a hand-over, taking an offer back, and Stop seeing, written fresh | Sharing single records or everything about a person, a yes from several owners, and changing a child's carer: they need an owner for each record |

## Decisions taken for User 1 to review (2.1)
1. **"5mm3" is read as 5 ml.** A teaspoon is 5 ml; 5 cubic millimetres would be a thousandth of that.
2. **Cups and spoons follow the household's country.** Metric (5, 15 and 250 ml) by default; a 20 ml tablespoon in Australia;
   US sizes in the United States. Fluid ounces, pints and gallons convert only where the country says which one is meant.
3. **A household may change what its cup, teaspoon or tablespoon holds,** but not exact ones such as kg to g.
4. **Weight to volume needs an item.** A cup of flour and a cup of sugar differ, so "1 cup = 120 g" is refused for everything.
5. **Medicine and health amounts are never converted,** nor money, nor a pet's weigh-ins (they stay in the unit written).
6. **On order, the Shopping list and receipts keep the unit typed.** They are what was bought, not a total.
7. **Removing a conversion leaves saved Stock outs alone.** An old one is history.
8. **Anyone who can see an item can add or remove its conversion.** There is no password: it holds nothing private.
9. **Show all also opens each list's details,** and the page starts short each visit; it does not remember.
10. **Print detailed leaves private charts and calendars closed.** They keep their own Show; tables, running costs and due dates
    are what a view prints in full.
11. **Notes of an ordinary list count as private on sheets,** since sheets have always left them out.
12. **An ordinary export never has a health list's private details,** also not the detailed download. Before, ticking both gave them.
13. **The health download is by list,** each unticked, and needs the password of someone who looks after every ticked list.
    With no password set there is no such download.
14. **Medicine doses and doctor visits stay out of every download** (0120), the health one too.
15. **Only a hand-over to another person asks first.** Giving a list to the household or a group you are in holds at once, as before.
16. **Stop seeing does not tell the owner.** Nothing changes for them.
17. **A restore drops offers that were waiting** and keeps what was put away today.

## Why we chose it
- One place for conversions means a total, a Stock out and a preview can never disagree.
- Asking each time is what keeps a private detail from being printed by habit.
- A password of its own keeps the one file that holds everybody's health details from being made by whoever is at the keyboard.

## What else we considered
- **Conversions between any two units with no item:** quietly wrong for food, so refused.
- **Rewriting old records in the new unit:** what was written down would be lost.
- **Merging the old pull requests:** they were built on an owner for each record, and three later decisions replaced parts of them.

## What this costs us (the downsides)
- A wrong ratio makes wrong totals until it is removed. The preview and "2 scoops converted" are the guard.
- An amount converted by the household's own ratio is rounded to 6 decimal places when it comes off Stock.
- Paper and downloaded files cannot be taken back.
- Core migration 0036. Number 0035 is an empty file kept so the numbers have no gap; a real 0035 replaces it.

## How hard it is to undo
Easy. Each part stands alone. The tables can stay empty.

## We should revisit this if
- Households add the same conversion again and again: it should be a standard one.
- Somebody needs a private chart on paper.
- Sharing one record, not a list, is asked for again.
