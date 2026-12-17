# 0246. Check the Windows build as a clean PC meets it, from a virtual USB stick

- **Status:** Accepted
- **Date:** 2026-12-16
- **Decided by:** Claude, at User 1's request ("set up those tests"), technical choices delegated
- **Builds on:** 0003 (bundled Python), 0011 (this computer only), 0211 (CI jobs)

## In plain words
Two of the three first-version checks that waited for a person at a clean Windows PC (M1 checks 1 and 7) are now
done by GitHub's Windows computers on every change to what ships in the zip. A brand-new Windows account that is not
an administrator and cannot reach any Python opens the program from a virtual USB stick, answers the first questions,
adds 20 pantry items, presses *Save and exit*, the stick is unplugged and plugged in again at another drive letter,
and all 20 items are still there. What a machine cannot judge (the Windows warning box, a real stick, a real person
new to it) still needs User 1.

## What we chose
- **`tools/smoke_test_usb.py`**, standard library only, in three stages that are three CI steps:
  1. `prepare` makes a standard account (`dpclean`, random password, Users only; the tool stops if it is an
     administrator) and gives it the one right a scheduled task needs to run as it ("log on as a batch job"). It hides
     Python from that account: Python folders are taken off the machine PATH, the PEP 514 registry entries are deleted,
     and the account is refused read and run on every Python install folder, on `py.exe` and `pyw.exe`, and on the
     computer's own Microsoft C++ runtime files (`vcruntime140.dll`, `msvcp140.dll` and the rest), which a clean PC may
     not have. Then it makes a 1 GB virtual disk (VHDX) with diskpart, formats it FAT32 or exFAT like a stick, and
     unzips the built zip onto it, as *Extract All* would.
  2. `first-start`, as the clean account: proves it cannot run `python` or `py`, cannot read the C++ runtime, is not in
     Administrators, and that the bundled Python runs from the stick. Then it runs *Open Dashboard* (the real `.bat`
     file), checks the program runs as that account, signs in with the launch link, sees *Welcome to Dashboard Plus*,
     answers the first questions with one made-up person, adds the 20 items through the real *Add to Stock items*
     form with *Save and add another*, checks each row's name, amount and unit, and presses *Save and exit* on its page.
     The window must say "Saved and closed. You can unplug the drive now.", end with code 0, leave no run file or
     unfinished database file, and nothing may still hold the stick (renaming its folder must work).
  3. `unplug` detaches the virtual disk, attaches it again at a different drive letter, opens it again as the clean
     account, checks Home is no longer the first-run questions, all 20 rows are intact and a backup exists, then
     closes with the other launcher, *Save and exit Dashboard*, and detaches again.
- **`.github/workflows/usb-check.yml`**: one Windows job per file system (FAT32, exFAT), separate from `ci.yml` so it
  starts at once and runs beside the other checks. On pull requests it runs only when something that ships in the zip
  changes (`src/`, `modules/`, `requirements.lock`, the build tool and its settings, this tool, this workflow); always
  on `main` and by hand.
- **`tests/test_server_usb_stick.py`** runs everywhere: the form reader, and the same questions, 20 items, list check and
  *Save and exit* against a real server in the test process, so a change to those forms fails on Linux first.
- **Once only, not kept:** the same 20 items typed in headless Chromium as a newcomer would, using only what the screens
  show, to find where a person would slow down. The result and friction list are in `docs/releases/M1.md`; a script
  cannot stand in for M1 check 3, so it stays with User 1.

## Why we chose it
- User 1 asked whether a VM could take these checks over. A GitHub Windows runner is a fresh virtual machine each time,
  so the account, the hidden Python and the virtual disk cost nothing to throw away.
- A separate account through Task Scheduler is the only way on a runner to start the real `.bat` file as someone who is
  not an administrator; `runas` needs a person to type the password.
- Hiding rather than uninstalling: removing the runner's Python would break the step that drives the check.
- Filling the program's real forms (not writing to the database directly) checks the same path a person takes.

## What else we considered
- A Windows 11 desktop VM inside the runner: GitHub's runners do not offer nested virtualisation reliably, and an image
  would need a licence.
- Windows Sandbox: not available on the server image the runners use.
- Clicking through in a real browser on Windows: the Linux browser check already does that; here the stand-in browser
  keeps the job simple and Playwright off the Windows runner.

## What this costs us (the downsides)
- It is not a clean PC. It is Windows Server (not 10 or 11), with many other programs installed that a home PC lacks;
  only Python and the C++ runtime are hidden.
- The "Windows protected your PC" box and the Mark of the Web never appear: the zip is built on the runner, not
  downloaded, and no person double-clicks anything.
- The program cannot open a browser window the account could see (the task runs without a desktop), so whether the
  browser opens on its own is not checked.
- A virtual disk is not a USB stick: Windows treats it as a fixed disk, and detaching it is an orderly dismount, much
  like *Eject*, not a stick pulled out mid-write. The check shows the records were fully saved and nothing held the
  stick after *Save and exit*; it does not show what happens if a stick is pulled out without it.
- About 5 extra minutes of Windows runner time per job on each matching change (free for this public repository).
- The clean account's password exists only on the throwaway runner and is never printed.

## How hard it is to undo
Easy: delete the workflow, the tool and its test, and the rows that name them.

## We should revisit this if
- It passes but User 1's hands-on first start on a real clean PC fails for a reason a clean account would have caught.
- GitHub changes the Windows image so Task Scheduler, diskpart or VHDX disks no longer work there.
- The program gains a first-run step that only a desktop session shows.
