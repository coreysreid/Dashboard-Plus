# 0382. One Read/Edit switch, wide pages and "Is my data healthy?"

- **Status:** Accepted; the open choices below are taken as recommended, for User 1 to review for 2.1
- **Date:** 2026-12-24
- **Decided by:** User 1 (the three items, on 24 December 2026); Claude (how they are built, delegated by User 1)

## In plain words
There is one switch at the top of every page, Read or Edit. In Read nothing can be changed. Lists, Analysis pages and calendars now use the whole width of the window. A new page, **Is my data healthy?**, says in one line whether all is well, shows what was checked, offers a safe fix where one exists, and puts a small yellow or red alert on Home only when something is wrong.

## What we chose
**Decision (User 1), 24 December 2026, in the walk-through (0371):** "Read/Edit: one toggle for the whole app", "Wide pages: yes, all three" and "Data-integrity view: all four", with: "Implement recommend decisions based on previous answer and I'll review ... on the 27th and we can push a 2.1".

**1. One Read/Edit switch.**
- A button in the top bar (inside the Menu on a phone, so the top line stays short) says what you are in (Editing, or Read only) and offers the other. It is remembered for each person; with no sign-in it is the household's. It starts in Edit, as the program always worked.
- In Read, a page is sent without its forms that change something (Add, Change, Delete, Save, Mark done, Undo, Erase, Restore, Arrange) and the links that open an add or change page become plain grey words ("Switch to Edit to do this"). A short line at the top of every page says you are in Read.
- The real lock is on the server: every POST from a page is refused with a plain message ("You are in Read, so nothing was changed. Switch to Edit at the top of the page, then try again.") unless it is on a short list of things that change no record: Show for a private detail, the print sheets, Recent, the display choices on How much you see, signing in, locking, an export, the usefulness file and looking at a backup. Anything not on the list is refused, so a new button is locked by default.
- Print and Review still open. Erase for good, Restore and the repairs are not available in Read.
- A connection (helper) is not a person at the screen, so Read does not stop what a connection suggests: its suggestions still wait on Review for a yes, and that yes is a change, so it needs Edit.

**2. Wide pages.** List pages, every Analysis and Compare page, and the calendar pages ask for the full width (the `wide` class Home and a record's page already use, limited to 160rem so a very large screen is not stretched across). Narrow forms keep their own limits, and the page can shrink, so there is no sideways scrolling at 360px.

**3. Is my data healthy?** (Settings, `/settings/health`.)
- (a) One line: "All is well. No problems found. Last checked 24 Dec 2026 11:59." or "2 things to look at. Last checked ...", at every detail level.
- (b) **What was checked**, in plain words: the data file opens and passes its own check; the quick-find lists (indexes) match; every link between lists points at a record that is there; every list can be opened and counted; a backup was made in the last 3 days; History can be read and each line says when and who.
- (c) A fix-it button only where a safe fix exists: **Rebuild the quick-find lists** and **Make a backup now**. Each opens a page that says what it will do and what undoing means, before anything happens; each makes a backup first where it can and writes a History line. Links and History that cannot be read have no button: the page says to restore a recent backup.
- (d) Home shows a red **Problem** or a yellow **Check** with a link, only when something is wrong; nothing when all is well. The check runs again once a day when Home is drawn (and every time the page is opened) and the day and result are kept as a setting, so there is no migration.
- The reused checks: SQLite's own integrity check (as the restore page does), the backup list and its time, and the restore page's list counts. The checks in `tools/` are about the program's files, not a household's data, so they are not reused.
- At **Advanced** (new switch "Data health details") each check also shows its technical lines. The one line and the plain list show at every level.

## Decisions taken for User 1 to review (2.1)
Where a choice was open, the recommended one was taken:
1. **Read stays on until switched back**, even after closing the program, and is kept for each person (and for the household with no sign-in). The other choice was to open in Read each time.
2. **A person who has not chosen starts in Edit**, even if the household chose Read, so Read is always a person's own choice. (Detail levels follow the household; Read does not.)
3. **A paired phone or tablet has the same switch**, kept as the household's choice while nobody signs in.
4. **Looking, printing, exporting and Show work in Read; anything else is refused**, including Backups' "Keep" and Undo buttons, Arrange Home, and the repairs on the health page.
5. **Links to add or change pages are shown grey, not hidden**, so a person sees the control exists and why it is off. The add or change page still opens by its address, with its forms left out.
6. **Wide means 160rem at most**, not the whole of any screen.
7. **A backup older than 3 days is a yellow "Check", not red.** Red is for a data file, link or History problem.
8. **Home's alert is a link with a word**, not a count, and is not shown to a signed-in person who may not see every list (the check is of the whole file; the page itself is in Settings).
9. **No safe fix for broken links or History**: the program never deletes or edits a record to mend one. It says to restore a backup.
10. **The check runs once a day from Home**, not on every Home page.

## Why we chose it
- It is what User 1 asked for, with the recommended answer wherever it was open.
- Refusing on the server by default means Read cannot be got round by a form, a bookmark or an old tab.
- Leaving a page's forms out, rather than only greying them, means a screen reader and a keyboard are never offered something that will be refused.
- Two repairs that change no record keep "fix it" safe to press.

## What else we considered
- A switch on each page: many small choices, and easy to forget one.
- Only hiding buttons with a style: a form from another page or tab would still work.
- Opening in Read each time: safer on a shared computer but annoying alone; User 1 can choose it on review.
- A check on every Home page: slower for a large file, and nothing new to tell most days.

## What this costs us (the downsides)
- The forms are taken out of a page's text after it is drawn, by pattern. A new kind of button that does not use a form or a link with an add or change address would still be shown, but its press is refused with the plain message.
- A button that is a plain link to a page that makes a change on opening would not be locked. The server's own pages change things by a POST, which is refused; the helper API is separate.
- Read does not stop a connection's suggestions from arriving on Review, only a yes to them.
- The health check reads the whole data file, so it takes a moment on a very large one.

## How hard it is to undo
Easy. Read is one setting per person (`read_edit.*`); remove the call in `web/app.py` and the switch and nothing else is touched. The wide class is one line per template. The health page is one blueprint, one core module and one Home line; no migration, so no data file changes.

## We should revisit this if
- Somebody is stuck in Read and cannot find Edit: the switch needs to be bigger or say more.
- A change gets through in Read: add its address to nothing, it must be refused by default; fix the cause.
- The health line says "problem" and a household cannot tell what to do.
