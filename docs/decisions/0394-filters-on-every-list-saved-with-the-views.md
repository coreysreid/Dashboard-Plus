# 0394. Filters on every list, saved with the views

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decided by:** User 1 ("Lists sort like a sheet with saved views", 0380, which left filters for later; and, on 24 December 2026, "polished 2.0 ... Implement recommend decisions ... I'll review ... on the 27th"); Claude for how it is built (delegated)
- **Builds on:** 0380 (sorting and saved views), 0375 (whose list it is), 0378 (Shared with me), 0121 (private lists), 0141 (what is never kept), 0379 (detail levels), 0391 (Text size), 0392 (speed)

## In plain words
Every list has a **Filter** box above it that reads like a sentence: **Show only rows where** a column is, is not, contains, is before, is after, is empty or is not empty something. Up to three of these can be joined by "and". The list then says **Showing 12 of 40**. It works with sorting, and **Save this view** keeps the filters along with the sort. It works with no scripts at all, the same way the sort links do.

## What we chose
- **A plain GET form.** The conditions are address parameters (`fc1`, `fo1`, `fv1` to `fc3`, `fo3`, `fv3`): column, way and value. A filtered list is a link that can be saved, bookmarked or sent. Every sort link, "Sort by" form, saved-view button, rename and delete keeps the filters in use, and the filter form keeps the sort.
- **The columns it works on** are exactly the columns the list shows that a person may see: text, choice, date and date-and-time, number (whole, decimal, measure, money), yes or no, and a link to another list (by the name it shows). A private column, a column hidden by the list or by a detail level, a link into a list that is switched off or that this person may not see, and the columns of a private list (0121) are never in the box and are ignored in an address, so a filter cannot show, count or hint at them, not even with "is empty". Column names come only from the list's own registry; values are never put into SQL.
- **How it works.** The rows are read the usual way and each is tested in the program, against the stored value (numbers, dates, yes or no, a choice's key) or the words the list shows (text, a choice's label, a link's name). Capitals and accents are ignored (as for file names, 0392). The ids that pass are put in the list's own sort order and paged 50 at a time, so "Next 50 rows" and the count keep the filter. Encrypted records need nothing special: once unlocked, they are read like any others. No SQL is built from what was typed.
- **Ways, by kind.** Words and links: is, is not, contains, is empty, is not empty. Choices: is, is not, is empty, is not empty. Dates and numbers: also is before and is after (for numbers the page says "less than" and "more than"). Yes or no: is, is not. A blank is not equal to anything, is neither before nor after, and is not found by "contains".
- **Typed values are checked in words.** A date is typed the way the household types dates; a number must be a number; a choice must be one of its choices. A value that cannot be used leaves that condition out and says so ("Condition 2 was left out: the value needs a number."), so the list is never silently empty. A value that looks like a card number is refused (0141).
- **Saved views keep filters.** Core migration 0037 adds a `filters` column to `core__list_views`: column names, ways and the values the person typed, never a value read from a record. A view that only filters keeps `-` as its sort, which names no column. A saved filter for a column that can no longer be used is left out when the view is used. Views made before this still work. **Back to the original order** clears the sort and keeps the filters; **Clear filters** clears the filters and keeps the sort; the "Original order" button clears both.
- **Shared with me.** Each list somebody shares on that screen has the same box, using only the shared details that are shown as they are. A detail behind Show, one not shared and a link are not offered (a blank link could say that a link into an unseen list exists). The count says "Showing 3 of 4". A group's list is opened on its own list page, which has the full box.
- **Print and export.** As with sort (0380), print follows what is shown: the boxes are left out, the conditions in use and "Showing 12 of 40" are printed, and the rows are the rows on the page. The ordinary export (Settings, Export my records) is of the whole record, not of a list, and is never filtered; the page says both.
- **Detail levels, Read and Edit, Text size.** The box is part of Sorting (Standard and above); when a filter is in use at a lower level the conditions and **Clear filters** still show. Filtering only reads, so it works in Read. Everything sizes with Text size.
- **Help.** A short "Filtering a list" page, linked from the Filter box, the sorting help and the Help index.

## Why we chose it
- It is the other half of "sort like a sheet", and the saved view was built to hold it.
- Testing in the program against what is shown makes one rule serve every column kind, link names and choice words included, and keeps what a person may not see out of reach by construction (only the shown, visible columns are considered).
- A GET form needs no script and gives a link that can be saved, as the sort does.

## What else we considered
- **Filtering in SQL on the visible columns.** Faster on very long lists, but each kind (accent-blind text, choice labels, link names, dates) would need its own expression, and a mistake there could reach a column it should not. It can replace this later, since the page does not care how the ids were found.
- **Operators that follow the column as it is picked.** Needs a script; one set of ways with a note that "is before" means less than for numbers works everywhere.
- **Filters on private lists.** Their rows are fetched only by a pressed Show (0121), so there is no address to carry a filter.

## What this costs us (the downsides)
- A filtered list reads the whole list to find the rows that pass, on each page of results. That is fine for the lists households have (thousands); the speed gate (0392) did not change, and unfiltered lists read exactly as before.
- Only the ways in the box exist: no "or", no groups, no "starts with", no sums.
- Core migration 0037 is a new column; an older program cannot open a newer data file (the usual rule).
- A person who types a value in a different form than the list shows (for example a date the household does not use) is told the value was left out rather than guessed.

## How hard it is to undo
Easy. Remove the box and the parameters; the `filters` column can stay (a program without filters ignores it) and saved views go on sorting. No record is ever changed by a filter.

## We should revisit this if
- Households want "or", a number range in one box, a filter shared with a group, or filtering on a very long list is slow.

## Decisions taken for User 1 to review (2.1)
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
