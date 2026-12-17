# 0243. A menu entry for the portable Linux folder

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0233 (the portable Linux folder)

## In plain words
The Linux folder could only be started from a terminal, or by a double-click that some file managers turn into
opening the script as text. Now the folder has `add-to-menu.sh`: run it once and Dashboard Plus is listed in the
applications menu like any other program, with **Save and exit** on a right-click. `remove-from-menu.sh` takes it
out again. Nothing happens to the computer unless the household runs the script.

## What we chose
1. **A script the household runs, never the build or the program.** Changing the computer stays their choice,
   which is why 0233 left the entry out.
2. **One file, for one person.** `applications/dashboard-plus.desktop` under `$XDG_DATA_HOME`, or
   `~/.local/share` when that is not set, the freedesktop.org place every common Linux desktop reads. No root
   password, nothing else written.
3. **It points at the folder where it was run.** The entry's Exec is the folder's own `open-dashboard.sh`, in
   quotes because the folder name has a space; a second action runs `save-and-exit.sh`. Running it again after a
   move points it at the new place.
4. **Paths the entry cannot hold are refused.** A path with a quote, a backtick, `$`, a backslash, `%` or a line
   break needs escaping rules desktops apply differently, so the script says to move the folder somewhere with a
   plainer name and writes nothing.
5. **No terminal window** (`Terminal=false`): the page opens in the browser, as from the Windows folder.

## Why
Linux is one of the five systems User 1 expects Dashboard Plus on, and starting from a terminal is a barrier for
most of a household.

## What else we considered
- **Installing the entry on first start.** Changes the computer without asking, and a USB copy would leave a
  broken entry on every computer it was plugged into.
- **A file manager double-click only.** Works on some desktops and opens the text on others.
- **An icon.** The project has no icon yet; menus show their usual one.

## Downsides
- The entry breaks if the folder is moved or the USB drive is not plugged in; the read-me says to run the script
  again after a move and to leave it out for a USB copy.
- Errors at start are not shown, since there is no terminal; `open-dashboard.sh` from a terminal still shows them.

## How hard to undo
Easy. Remove the two scripts from `tools/build_linux.py`; anyone who ran it can run `remove-from-menu.sh` or
delete the one file.

## Revisit if
- The project gets an icon, or an AppImage or Flatpak replaces the folder.
