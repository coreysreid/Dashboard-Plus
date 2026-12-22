# 0323. Money account entries in pages

- **Status:** Accepted
- **Date:** 2026-12-21
- **Decided by:** User 1 (the choice of pages and sizes); Claude (the technical shape)

## In plain words
An account in Money shows its newest 100 entries, with Newer and Older to move between pages. A household can choose 50, 100, 500 or 2000 entries a page, or type its own number.

Decision (User 1, 20 December 2026): "pages and custom amounts. If someone wants 2000 lines let them have it at the cost of a longer load."

## What we chose
- An account's page shows a slice of its entries, newest first. The address carries `page` (1 is the newest) and `per` (entries a page), on a plain visit and on a pressed Show alike. Nothing is stored: the choice lives in the address.
- Sizes: 50, 100 (the usual), 500 and 2000 as links, and "Another number" (a whole number from 10 to 100000). Anything else, or not a whole number, becomes 100 with a plain note and never an error. A page past the end shows the last page; a page that is not a number shows the first.
- The whole account is still walked to work out every running balance, then the page shows its slice, so "Balance after" on page 2 is what a single long page showed.
- The line "Entries 101 to 200 of 1,234", and Newer and Older. Before Show these are plain links; after Show they are small forms with the session check, so the amounts stay on screen as the household moves. Show, Hide amounts, the sizes and the number box all keep the page and size.
- Before Show no amount or payee is on any page (as before). A pressed button without the session check is refused (as before).
- The balance-by-day picture (0260) is still drawn from every entry. A dot whose row is on another page links to that page and the row's anchor. Saving an entry still returns to the account's first page.

## Why we chose it
- A long-lived account with thousands of entries made one very long page that was slow to open and hard to read.
- The household decides how much to load; a large page is slower and that was accepted.
- No setting is stored, so nothing needs a migration, and a link can be shared or bookmarked.

## What else we considered
- A stored page-size setting: more to explain and to undo, and the address is enough.
- Reading only the slice from the database: a running balance needs every earlier entry, so it would need a stored balance column. Not worth it yet.
- Loading more as the person scrolls: needs script and does not suit printing or keyboard use.

## What this costs us (the downsides)
- The whole account is still read each time, so a very large account is no faster to open at 50 than at 2000; only the page is shorter.
- A very large page (2000 and over) loads slower, as User 1 accepted.
- After Show, a dot linking to another page is a link, so that page opens with amounts hidden until Show is pressed again.

## How hard it is to undo
Easy. Remove the slice and the controls from the account page and it lists every entry again; nothing is stored, so no data changes.

## We should revisit this if
- Accounts with tens of thousands of entries open too slowly even on page 1. A stored running balance would then be worth it.
