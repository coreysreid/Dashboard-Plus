# 0395. A dry run of the desktop 2.0 release on Windows, Mac and Linux

- **Status:** Accepted; publishing waits for User 1
- **Date:** 2026-12-25
- **Decided by:** User 1 (a polished 2.0 for all three, reviewed on the 27th); Claude (how, delegated)
- **Builds on:** 0291 (releases), 0386 (2.0 made ready), 0233, 0243 and 0290 (Linux), 0096 (Mac), 0253 (USB check)

## In plain words
Every step of the 2.0 release was done once, as far as a Linux computer can, without publishing, tagging or pushing anything. The Linux download was built, unpacked into a new folder, and run with no internet. The Windows and Mac builds were read line by line and built as far as Linux allows. A few real problems were found and fixed, the three install guides were made kinder to a beginner, and the checklist now says exactly what was checked and what only a real PC or Mac can confirm.

## What we chose
**Decision (User 1), 24 December 2026:** "Aim for a polished 2.0 release across all three platforms ... I'll review what's published on the 27th and we can push a 2.1 with any changes that might be needed." Where a choice was open, the recommended one was taken and is listed below.

What the dry run found, and what was done (**Project decision**):

- **The Linux download was too big: 71.6 MB.** 204 MB of the bundled Python's 239 MB is debugging notes in `libpython3.12.so`. The build now cuts them out with `strip --strip-debug` (only that library, skipped with a note where `strip` is missing). The download is **26.8 MB**, about 100 MB unpacked. The smoke test, the real run below and the update checks pass on the result.
- **A stop from the system was not a *Save and exit*.** `kill` (also logout and shutdown) ended the program with no closing backup, and a closed terminal window the same. The program now treats SIGTERM, SIGHUP and, on Windows, Ctrl+Break (SIGBREAK, which the C library may also raise for a closed console window) as *Save and exit*. A forced kill was already harmless: the next start replaces the stale run file (checked).
- **The release builds the Windows zip with `--release`**, which refuses to build without a pinned checksum. The Mac and Linux builds always did.
- **The guides** (README top, Windows, Mac, Linux, the read-me inside each download, and the release notes) now:
  - give each system one line at the top of the README;
  - say why the warnings appear and that nothing is wrong: Windows' blue "Windows protected your PC" **or** the smaller "Open File - Security Warning"; macOS 15's "Move to Trash" as well as "Move to Bin", and that *Open Anyway* only shows after one try;
  - say what to do if an antivirus removes a file, and that the firewall question, if it comes, names "Python" (the program uses its own copy);
  - say that closing the black window or restarting loses nothing;
  - have an *Uninstalling* section for each system that keeps the records, and say where backups and the second copies are.
- **Nothing else needed changing.** Read against the Linux run and the system facts, these were already right: every path in the batch files is quoted and ASCII-only with Windows line endings; `cd /d` also copes with another drive; the bundled Windows Python ignores everything outside its folder (`._pth`, no `site`); the Mac launcher is POSIX shell with absolute paths for the system programs; the zip keeps the launcher runnable and links as links; the longest shipped path is 91 letters (Windows stops at 260) and no two names differ only by capitals; the port is chosen free by the system, so "port already in use" cannot happen, and a refusal altogether is said in plain words; an update over the top keeps `data` and Application Support because they are never part of the program.

**Checked for real on this computer** (full list in `docs/RELEASE_2_0_CHECKLIST.md`, part A):
- the Linux download, unpacked into `Fam ílía Ünï 家/`, run with an empty home folder and no network: first page, first run, *Save and exit*, restart, opening twice, signals, the three older data files updated with their copy and passing *Is my data healthy?*, the menu entry;
- the whole archive scanned: no tests of ours, `.git`, scratch, data, config or key files; no path from this computer; no address or token of ours (only library authors' own);
- every pinned library downloaded for Windows, Apple silicon and Linux with its checksum matching;
- the Mac app built whole and the Windows zip built with real libraries.

## Decisions taken for User 1 to review (2.1)
Recommended choices, taken so the 27th has a finished 2.0 to look at:

| Taken | Not taken |
|---|---|
| **Tag `v2.0.0-beta` first** (marked a pre-release) until a person has run the Windows and Mac downloads (checklist sections 3 and 4); then `v2.0.0` from the same build. | Publishing `v2.0.0` straight away; or waiting for real machines before publishing anything. |
| **Stay unsigned** on Windows and macOS; explain the warnings instead. | Paid certificates (Windows) and an Apple Developer ID with notarisation, which need User 1's accounts and a yearly fee. |
| **Cut the debugging notes out of the Linux Python** (26.8 MB, not 71.6 MB). | Shipping the Python build as it is; or also cutting `tkinter`, `idlelib`, `ensurepip` and the terminal tables (about 15 MB unpacked) in 2.1. |
| **A system stop is a *Save and exit*.** | Leaving it to the next start to tidy up. |
| **Windows' closed black window is not specially handled** beyond SIGBREAK; the guide says nothing is lost. | A small window or tray icon to close from (a different program on each system). |
| **Linux stays a plain tar.gz** for 64-bit Intel and AMD, with menu scripts, and says it is not for Alpine or ARM. | An AppImage, `.deb` or Flatpak (more to build and check); an ARM download. |
| **No Terminal command to strip the Mac's "quarantine"** is offered; *Open Anyway* is the way. | `xattr -dr com.apple.quarantine`, quick but it teaches a household to switch checks off. |
| **Intel Macs: no download**, as 0386 decided. | An old `cryptography` for them. |
| **The release still shows for about half an hour with no files** after it is published on the website (0291). | A draft first, which needs a computer with git to push the tag. |

## Why we chose it
- A household judges 2.0 by the first ten minutes: the warning it meets, whether the page appears, whether it can get its records back. Those are the parts rewritten.
- A 27 MB download is easier to fetch on a slow line than a 72 MB one, with nothing lost.
- Stopping with `kill` is how most systems end a program at logout. It should be as safe as the button.

## What else we considered
- **A reproducible tar (fixed times).** The files carry the build time; nobody needs identical bytes. Left alone.
- **Dropping the Python `test` and docs folders:** the install-only build has none.
- **Testing on the GitHub runners only.** They already run on every change; what they cannot see is what a person sees.

## What this costs us (the downsides)
- The stripped library cannot be used with a debugger. No household will.
- `strip` must exist on the building computer. GitHub's Ubuntu has it; without it the download is only bigger.
- A SIGBREAK handler for Windows could not be tried here. If it does nothing, the old behaviour (a safe stop at the database, no closing backup) remains.
- The Windows zip could not be built here with the real Python (python.org is not reachable from this computer), only with a stand-in. The real build runs in CI.

## Not checked
Everything under part B of `docs/RELEASE_2_0_CHECKLIST.md`: a real Windows or Mac, what each system says about a real download, the firewall's and antivirus's words, a Mac refusing an unsigned library, Windows long paths on a real disk, and a desktop Linux used by hand.

## How hard it is to undo
Easy. The strip is one function call in `tools/build_linux.py`, the signal handlers one function in `server.py`, the `--release` flag one word in `release.yml`. The rest is words and a test file.

## We should revisit this if
- The checklist finds a warning that reads differently from the guides.
- A household asks for an installer, a signed download or an Intel Mac version.
- The Python build's size changes with a new pin (the stripped size is in the checklist).
