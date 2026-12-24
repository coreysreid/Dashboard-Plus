# 0386. Desktop 2.0 made ready on Windows, Mac and Linux

- **Status:** Accepted; publishing waits for User 1
- **Date:** 2026-12-24
- **Decided by:** User 1 (a 2.0 for all three, reviewed on the 27th); Claude (how, delegated)
- **Builds on:** 0096 (Mac preview), 0233 and 0290 (Linux folder), 0253 (USB check), 0291 (releases), 0376 and 0377 (`cryptography`)

## In plain words
Everything needed for a 2.0 release is in place: the downloads, notes, install steps and a checklist. Updating an older copy is tested and shown on Home. Nothing has been published; that is User 1's step.

## What we chose
**Decision (User 1), 24 December 2026:** "Aim for a polished 2.0 release across all three platforms... I'll review what's published on the 27th and we can push a 2.1 with any changes that might be needed." Phones are 3.0.

The rest is **Project decision**:

- **Version 2.0.0.** The tag may be `v2.0.0`, or `v2.0.0-beta`, which is titled as a beta and marked as a pre-release. Both use `docs/releases/v2.0.0.md`. Until a person has tried a real Windows PC and a real Mac, `-beta` is recommended, as 0291 set out. The files inside a download no longer say "beta", so the same text is right for both.
- **Every build is checked against the repository.** `tools/smoke_test_portable.py` compares every file of the program and modules with the build, looks for every pinned library, and has the bundled Python make a certificate and encrypt something. It then starts the build twice: with no records, and with a made-up household saved by the 0.1.0 beta. CI and the release run this on all three systems.
- **Macs with Apple silicon only.** `cryptography` has had no ready-made file for Intel Macs since version 49. The build refuses an Intel app and says why. An Intel Mac can use its browser to open Dashboard Plus running on another computer at home.
- **Updates.** `tests/older_data/` holds the text of three data files made by the real earlier programs (core steps 13, 19 and 31, the last from the 0.1.0 beta). A test updates each, finds every record and passes Is my data healthy? After an update Home says a copy was made, until the program is closed, and links to the backups. An update that fails names the copy.
- **An older version** given newer records says so in plain words, says which copy to use, and changes nothing. The 0.1.0 beta already refuses, in its own words.
- **Starting.**
  - The port was always chosen free by the system, so a busy one never stops a start. If this computer refuses altogether, the message says a security program may be the reason.
  - After a crash, another program could be given the old port. The running copy now proves it is this one before it is sent any key.
  - Opening it twice quickly starts one copy. The lock is the system's own, so a crash or a pulled stick never leaves it behind.
  - If no browser opens, the address to copy is shown. A folder that cannot be written to, and a full disk, are said plainly.
  - Windows: opening it inside the zip says to extract it first. Linux: a failed start from the menu shows a window. Each system's page says how to open it again there.
- **Where records are kept** has not changed: beside the program on Windows and Linux, in Application Support on a Mac.

## Why we chose it
- A missing file or library is found by the build, not by a household.
- Real older files catch what a hand-made one would not.
- Not saying "tested" where nobody has is part of being trusted.

## What else we considered
- **An older `cryptography` (48) for Intel Macs only:** the last version with a file for them. It would mean shipping a security library that gets no more fixes there, and a second set of pins.
- **Building `cryptography` ourselves for Intel Macs:** needs a Rust build and an Intel Mac to check it on.
- **Encryption and other devices left out on Intel Macs:** two different programs under one name.
- **A separate table for "updated" notices:** Home's line for that one run is enough, since the copy stays listed.
- **Holding 2.0 back until it is signed:** needs paid certificates and User 1's accounts.

## What this costs us (the downsides)
- Owners of Intel Macs get no download, and the browser way needs sign-in with two people (0377).
- 500 KB of made-up older records in the tests.
- Building and checking takes about a minute longer on each system.
- The address shown when no browser opens carries that run's key. Anyone reading that window could open the page on this computer until Save and exit.
- The beta's own "refuses newer records" words are less plain, and cannot be changed now.

## Not checked
- A real Windows 10 or 11 PC, a real Mac, or a desktop Linux by hand. Windows and Mac builds are only started on GitHub's computers.
- The warnings Windows and macOS show for a real download, and a firewall's question.
- **Nothing is signed or notarised.**
- Windows on ARM, which should run the 64-bit program through its own translation.
- Rosetta, Linux on ARM, and Linux older than Ubuntu 20.04.

## How hard it is to undo
Easy. The version is in two places, the tag rule in one step of `release.yml`. No database change. A published release can be deleted on GitHub.

## We should revisit this if
- `cryptography` makes files for Intel Macs again, or many people ask for one.
- Signing becomes available.
- The hands-on checklist (`docs/RELEASE_2_0_CHECKLIST.md`) finds something.
