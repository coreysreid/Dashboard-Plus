# 0389. Settings as a tidy overview of tiles

- **Status:** Accepted; the choices under "Decisions taken for User 1 to review (2.1)" are for User 1 to look at on the 27th.
- **Date:** 2026-12-24
- **Decided by:** User 1 (24 Dec 2026: "a polished 2.0", a design "like google apps or m365 apps", "Needs attention" style clarity, "not too much information too fast", and "Implement recommend decisions based on previous answer and I'll review ... on the 27th"); Claude (how it is built, delegated by User 1)

## In plain words
Settings is no longer one long page. It opens on a calm overview: small tiles under plain headings (The household, Privacy and sharing, Devices and sync, Data, Look and feel, Modules and lists, Updates and about). Each tile has a title and one plain sentence and opens the page it names. A small light and a word appear on a tile only when something needs you, such as a failed second backup. A search box at the top finds a tile by its words. Nothing was taken away: every Settings page is where it was.

## What we chose
- **`/settings` is the overview** (`settings_tiles_page.py`, `setup_tiles.html`), drawn on the shared `.cards` grid, so it is one column on a phone and several on a wide screen with no new style rules.
- **The questions that used to be the whole page now live at `/settings/home`**, called "About my home" (people, place, units, backups, what to track, erase for good, and the rest, unchanged and saved the same way). `POST /settings` still saves it, so nothing that posted there breaks. The two links that pointed at `/settings#...` (Home's failed-copy line and Things to do's week start) now point at `/settings/home#...`; an old bookmark or link with an anchor that the overview does not have is sent on to `/settings/home` with the same anchor by a few lines of script. Three anchors were added (`modules`, `backups`) for tiles to open.
- **A tile is a title, one sentence and, only when needed, a status dot and word** from the shared status component (decision 0374); a fine tile shows nothing. Lights today: a failed second backup copy (Backups), a data check that found a problem or something to look at (Is my data healthy?), a connected computer that needs you (Sync), and lists still waiting for "Share them or keep them here?" (What my other computers get). They read what is already kept; opening Settings runs no new check.
- **Search is a plain GET form** (`/settings?q=words`): every typed word must appear in the title, sentence, heading or hidden search words, in any case; it works with no script. With scripts the same box also filters as you type and hides headings that have nothing left. Nothing typed is stored.
- **Detail levels (0379):** Connections follows the `connections` feature (and stays when a connection exists, as before); the Usefulness report follows `usefulness`. Safety pages (backups, export, sharing, sensitive, health, encryption, sync, import, password) are never hidden at any level.
- **Read/Edit (0382):** looking is always allowed, so every tile shows in Read; the page says "You are reading only", and the existing Read rule turns Import into plain words. A "Read or Edit" tile explains the switch at the top of every page.
- **Who sees which tile:** a page someone may not open has no tile (see the choices below). A paired device still has no Settings (`/settings` is main-computer only, unchanged).

## Why we chose it
- User 1 asked for a calmer, less crowded Settings in the style of other familiar apps' settings pages.
- The old page mixed forms and links in nine numbered sections; a newcomer could not see where backups or privacy were.
- Keeping every address, and the posting address, means no test, bookmark or help page breaks.

## What else we considered
- **Rewriting every settings page into tiles:** much larger, and risks the safety pages; not needed for a clear overview.
- **Keeping the form at `/settings` and putting tiles above it:** still one long page.
- **A script-only search:** fails for a household that turns scripts off.

## What this costs us (the downsides)
- One more click to reach a unit or the second backup copy (overview, then "About my home").
- The tiles' own sentences repeat the wording of the pages they open, so changing a page's words may mean changing its tile.
- A status light shows what was last checked, so "Is my data healthy?" can lag until that page is opened or Home runs its daily check.

## How hard it is to undo
Easy. Point `GET /settings` back at the household form (decorator on `settings_page`), remove `settings_tiles_page.py` and its template.

## We should revisit this if
- Households say they cannot find a setting, or the lights are not noticed.
- A new Settings page is added without a tile (add it to `TILES`; a test lists every tile address).

## Decisions taken for User 1 to review (2.1)

| Taken | Not taken |
|---|---|
| Settings opens on tiles; the household form moved to "About my home" at `/settings/home`. | Putting the tiles on the same page as the form. |
| Seven headings: The household, Privacy and sharing, Devices and sync, Data, Look and feel, Modules and lists, Updates and about. | Different groupings, or "Needs attention" as its own group at the top. |
| A light only for a failed second backup, a data check that found something, a computer that needs you in Sync, and lists waiting on a sharing answer. Fine tiles show nothing. | Lights for every module or for "off" things such as Encryption being off. |
| A member (while sign-in is on) does not see tiles for pages only an owner changes: Sign-in, Encryption, Other devices, Sync, Backups and restore, Erase for good, Connections. They can still open those by address. | Showing every tile to everyone; or refusing members the pages. |
| What I share has a tile only for a person who is signed in (it is about their own lists). | Always showing it. |
| Detail levels hide only the Connections and Usefulness report tiles, as the old page did. | Hiding more tiles at Simple. |
| Read/Edit: tiles show in Read; the page says it is reading only. | Hiding change-only tiles in Read. |
| Search matches every typed word in title, sentence, heading or hidden words; no stored history. | Fuzzy matching; remembering searches. |
| "Updates and about" holds Help and the version; there is no update checker. | An "Check for updates" tile. |
