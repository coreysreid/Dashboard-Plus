# 0233. A portable Linux folder, built and started by CI

- **Status:** Accepted (a test build; publishing it as a release is for User 1 to decide)
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0003 (bundling method), 0096 (the Mac app and its pinned python-build-standalone Python),
  0211 (CI jobs)

## In plain words
Linux had no ready-made Dashboard Plus: you had to clone the project and install Python libraries yourself. Now
`python tools/build_linux.py` makes a "Dashboard Plus" folder, packed as
`Dashboard-Plus-<version>-linux-x86_64.tar.gz`, that works like the Windows folder: unpack it anywhere (a USB drive
too), run `open-dashboard.sh`, and the records live in the `data` folder beside it. It needs nothing installed.
GitHub builds it, unpacks it, starts it, checks it answers and closes it safely on every change, and keeps the
tar.gz for 14 days so it can be tried.

## What we chose
1. **The same Python as the Mac app.** python-build-standalone's CPython 3.12.10 from the same release, for
   64-bit Intel and AMD Linux (glibc 2.17 or later), pinned with its published checksum in `tools/linux.toml`. The
   build refuses a download that does not match. No new dependency: the project is already used for the Mac app.
2. **The Windows folder's layout.** `app/python`, `app/lib`, `app/src`, `app/modules`, with two launchers beside a
   read-me and the licence: `open-dashboard.sh` and `save-and-exit.sh`. A `dashboard-plus.pth` file points the
   bundled Python at our code and libraries only, and the launchers run it with `-I`, so nothing from the
   computer's own Python is used.
3. **Libraries for manylinux2014**, installed with every checksum checked from `requirements.lock`, the way the
   Windows and Mac builds do it. pip is removed from the folder: it never installs anything.
4. **A tar.gz, not a zip**, so the launchers and the bundled Python stay runnable after unpacking. Owner names and
   ids from the computer that built it are left out.
5. **The CI job unpacks the tar.gz first** and starts that copy, as a person would, with the same smoke test as the
   Windows folder (it now also recognises the Linux folder).

## Why
Linux is one of the five systems Dashboard Plus is meant to run on, and the only desktop one with no build. The
Mac work had already chosen and pinned a relocatable Python, so a Linux folder was mostly reuse.

## What else we considered
- **AppImage or Flatpak.** One file or a store listing is tidier, but both need extra build tools, and AppImage
  keeps nothing beside itself, which breaks "the records are in the folder next to it".
- **Using the computer's own Python.** Versions differ between Linux systems and many lack `venv` or pip; the
  bundled Python makes every copy the same.
- **A `.desktop` entry for the menu.** It has to be installed into the home folder, which changes the computer;
  left for later.

## Downsides
- About 64 MB packed, mostly the bundled Python.
- 64-bit Intel and AMD only. ARM computers (a Raspberry Pi, some laptops) still run it from source.
- Some file managers open `.sh` files in a text editor; the read-me says to run it from a terminal if so.
- Not signed. The checksum in the release notes would be the way to check a download, once releases include it.

## How hard to undo
Easy. Remove `tools/build_linux.py`, `tools/linux.toml`, its test and the CI job; the program itself is unchanged.

## Revisit if
- People want it from a menu or a single file (AppImage), or on ARM.
- python-build-standalone stops publishing Linux builds, or the Mac pin moves (keep both on one release).
