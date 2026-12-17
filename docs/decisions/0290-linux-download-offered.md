# 0290. The portable Linux folder is offered as a preview download

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** User 1
- **Builds on:** 0233 (the portable Linux folder, a test build until now), 0243 (Linux menu entry), 0096 (the Mac
  preview), 0291 (beta releases)

## In plain words
Linux users can now download Dashboard Plus from the Releases page, beside Windows and the Mac preview, instead
of building it themselves. It is marked as a preview until a person has tried it on a real Linux computer.

## What we chose
**Decision (User 1):** ship the Linux folder now, marked as a preview; the app is in beta and nobody depends on
it yet, so get as much up as possible.
- Every release attaches `Dashboard-Plus-<version>-linux-x86_64.tar.gz`, built, unpacked, started and closed by
  the release workflow (0291) the same way CI does.
- README has an *On Linux (preview)* section beside Windows and Mac: which computers it is for, how to check the
  download against `SHA256SUMS.txt`, start, stop, the menu entry and updating.
- The read-me inside the folder says it is a beta and a Linux preview.

## Why we chose it
- Linux is one of the five systems Dashboard Plus is meant for, and the build already passes the same automatic
  start-and-close check as Windows on every change.
- The app is in beta with no outside users yet, so a preview label sets the right expectation at low risk.

## What else we considered
- **Keep it a test build** (only on the Actions page, signed-in GitHub users, gone after 14 days): hides a
  working build for no gain.
- **Hold until after household sync and the phone apps:** delays a desktop system that is ready now.

## What this costs us (the downsides)
- No person has run it yet on a real Linux computer; a desktop or file manager we did not expect may behave
  differently (the read-me says to use a terminal if `.sh` files open as text).
- 64-bit Intel and AMD only; ARM still runs from source.
- Not signed: the checksum list is the only way to check a download.

## How hard it is to undo
Easy. Drop the `linux` job from `.github/workflows/release.yml` and the README section; delete the file from any
published release.

## We should revisit this if
- Someone reports it failing to start on a mainstream distribution, or a person has tried it and the preview
  label can come off.
