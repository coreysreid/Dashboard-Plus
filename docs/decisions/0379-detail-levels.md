# 0379. Three detail levels: Simple, Standard and Advanced

- **Status:** Accepted
- **Date:** 2026-12-24
- **Decided by:** User 1 (three levels, what each includes, switches under each); Claude (which part goes where, and how it is built, delegated by User 1)

## In plain words
Each person chooses how much Dashboard Plus shows them. Someone who never looks at a chart is not shown one. Someone who likes to dig finds every tool. The records are the same for both, and anything left out is one press away.

## What we chose
**Decision (User 1), 24 December 2026:** "One thing I want is to have a 'difficulty' based user interface. Some people are just never going to want to look at correlation plots, they just don't care. I loved the ability to turn on floating damage points in games. But I know other people find that silly, annoying or un-immersive. I want to see plots and charts and apply filters and investigate and others don't." And: "Three levels as recommended configs, then optional settings under each. Standard includes simple and xyz advanced includes simple + standard + abc".

**Project decision: what each level shows.** One list in `core/detail_levels.py` names every feature, the level it first appears at, and its plain words.

| Level | What it has |
|---|---|
| Simple | Always, with no switch: Home, Things to do, Needs attention, All modules, every list, record and form, the red and yellow lights, printed sheets, practice runs. Can be switched off: the "Have you thought about…?" card and the print links on Home. |
| Standard (the start) | Simple, plus My views, Review in the menu, Connections in Settings, This week at a glance, sorting, charts and bars, calendars on records, History with What happened and Recent activity, Month by month, two things side by side, and days of the week and months of the year. |
| Advanced | Standard, plus scatter plots, the correlation line and numbers, moving averages, When it changed and Going up or down, Noticed in your records, exact dates on charts, tables under charts open, data file details, more export choices and the Usefulness report. |

**Project decision: how it works.**

1. **Whose choice.** With Sign-in on (0369) each person has their own. Until they choose, they follow the household's. With it off, there is one for the household. It starts at Standard.
2. **A switch wins over the level**, both ways, and stays through a change of level. One button puts every switch back. A switch that says the same as the level is not kept.
3. **One question.** Every page asks `shows("charts")` before it draws a part. The same question serves templates and Python, so a menu item, a card, a button and a section follow one rule.
4. **Nothing is a dead end.** A page left out still opens by its address, with a short note such as "Shown at Advanced. You see Standard." and a link to the setting.
5. **No hunting.** Where parts are left out, the end of the page names them, with **Show everything for this page**. It holds for that page, that one time. The menu shows the level and leads to the setting.
6. **Safety is never hidden.** Consent, approvals, private details, Erase for good, backups, restore, sharing, sign-in, encryption, health choices in an export, and a deleted record's history show at every level, with no note. A test holds the list. Connections and Review come back by themselves, whatever the level, once there is a connection or something waits for a yes.
7. **A chart's numbers are never missing.** Below Advanced the table under a chart is folded to one line, not removed: it is what a screen reader reads, and it opens when a dot is pressed and on paper.
8. **Leaving out a chart keeps what it was for.** The latest weight stays in the record's summary, and the chart's Add button moves beside Edit.
9. **Storage.** One setting for the household and one for each person, in the settings table. No migration: a data file from before this has none, which means Standard.

**Different from what was suggested, because of what exists.** Lists have sorting but no saved views of their own, so My views stands for both. There are no raw table pages, so that switch opens the tables under charts. There is no page about data checks, so "data file details" is the file's version and the permanent ID words. "Smoothed over N days" is the moving average.

## Why we chose it
- It is what User 1 asked for: a recommended start, then single choices.
- One list and one question mean a new screen is placed by adding a line.
- Leaving out is not taking away, so nobody can lose something by choosing Simple.

## What else we considered
- A setting on each page: many small choices nobody would find.
- Removing pages at Simple: a bookmark or a link from somebody else would fail.
- Saving "show everything" once pressed: the page would drift from the level without anyone deciding it.
- A larger text switch, as in the mock-up: the browser's own zoom does it better, so it is left out.

## What this costs us (the downsides)
- A household that updates starts at Standard, so what is now Advanced leaves Home and the menus until someone chooses it. The end of each page says so.
- Each page asks the data file one more question, so five limits in the speed tests went up by one.
- Every new screen has to be given a level.
- Help describes every feature at every level, so a help page can name something a person does not see. The charts page says where to look.
- A paired phone or tablet cannot open Settings (0377), so it shows the level but cannot change it. Show everything for this page works there.
- Most tests now run at Advanced, so they still check every part. The real start is tested on its own.

## How hard it is to undo
Easy. Setting the start to Advanced shows everything to everyone who has not chosen. Moving a feature to another level is one word.

## We should revisit this if
- People at Standard press Show everything often: something is at the wrong level.
- Somebody at Simple misses something that mattered.
- The switches grow past a screen or two.
