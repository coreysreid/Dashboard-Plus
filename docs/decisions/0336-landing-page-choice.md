# 0336. Choose the page the program opens on

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 (request of 22 Dec 2026), built by Claude

## In plain words
Settings has a new choice, **The page Dashboard Plus opens on**. Home stays the default. When you open the program (a bookmark, the launcher or a typed address) it can go straight to Things to do, Needs attention, Stock, My views or What your records did instead.

## What we chose
- Decision (User 1): "the user needs to be able to choose the landing page when they load the app".
- The choice is one household setting, `household.landing_page`, saved with the other Settings choices (`core.settings.put`). The allowed choices are `core.settings.LANDING_PAGES`; `landing_choice` returns Home for anything missing, unknown or not text, so a removed choice is harmless.
- Only the root address `/` uses it, and only for a plain visit: no query (so Arrange Home still works) and not reached from a link inside the program (the browser's Referer, kept on our own site by the `same-origin` policy). So the **Dashboard Plus** name and every Home link inside a page still show Home. The launch link, a bookmark and a typed address go to the chosen page.
- Stock needs its list; with Stock switched off the choice shows Home.
- Project decision: this is **for the whole household**. A choice for each person is not built, because accounts come later (decision 0309 covers who uses the program today). When people have their own settings, this key becomes the household default.

## Why we chose it
- It uses the same storing as Review's one-letter keys (0325), so there is nothing new to back up or restore.
- A redirect on `/` needs no script, and a wrong value can never lock anyone out.

## What else we considered
- Making the name and Home links go to the chosen page: then Home would be unreachable. A separate `/home` address was left out to keep one Home address.
- Remembering the last page: surprising, and it hides Home.

## What this costs us (the downsides)
- A browser that sends no Referer (set by a privacy add-on) always opens the chosen page when "Home" is pressed. The All modules page still lists Home, but it too goes through `/`; the Settings choice can be put back to Home.
- Not per person yet.

## How hard it is to undo
Easy: delete `web/landing.py`, its call in `home()` and the Settings field; the saved key is ignored.

## We should revisit this if
- People each get their own settings (accounts), or a household wants a page not in the list.
