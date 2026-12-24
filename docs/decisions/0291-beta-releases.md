# 0291. Beta releases: a draft built from a tag, published by User 1

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** User 1 (say it is a beta, publish downloads); Claude (how the release is built, delegated by
  User 1)
- **Builds on:** 0096 (Mac preview), 0211 (CI jobs), 0233 and 0290 (Linux folder)

## In plain words
Dashboard Plus now says plainly that it is a beta: at the top of the README, in every release's title and notes,
and in the read-me inside each download. Releases are built by GitHub from a version tag, checked, and saved as
a draft; User 1 presses Publish.

## What we chose
**Decision (User 1):** the app is in beta, and the repository should say so; put up as many downloads as
possible.

**Project decision:**
- The version moves from 0.0.0 to **0.1.0**. Tags are `v<version>-beta` (or `-beta.N` for a rebuild); the
  release workflow refuses a tag that does not match `__version__` or has no `docs/releases/<tag>.md`.
- `.github/workflows/release.yml` runs on such a tag: it builds the Windows zip, the unsigned Mac preview and the
  Linux preview, starts and closes each as CI does, writes `SHA256SUMS.txt`, and makes a **draft pre-release**
  titled "Dashboard Plus <version> (beta)" with the notes file and the checksums.
- Publishing the draft stays User 1's step (WORKSTREAMS "Still asks User 1 first": anything published outside
  the repository).
- **Added 18 December 2026:** User 1 can also start a release from GitHub's website, a phone being enough:
  publish a release with a new tag `v<version>-beta` on `main`, and the same workflow (on `release: published`)
  builds and checks the three downloads, adds them with `SHA256SUMS.txt`, replaces the notes with the notes file
  plus checksums, and marks it as a pre-release. Pushing a tag needs a computer with git, and the first tag was
  waiting on one. A draft that a tag already filled is not built again when it is published.
- **Added 24 December 2026:** the first release showed two snags. Publishing on the website also makes the
  tag, which started the pushed-tag way as well and left a second, unpublished draft with the same files; that
  run now checks for a published release for the tag and builds nothing. And a phone typed the tag as
  `V0.1.0-beta`, which the builder refused; a capital V now counts as a small v.
- The README status line reads **Status: beta.** and points to the Releases page; its Windows and Mac steps now
  start from a release, with the Actions page kept for newer test builds.
- **Changed by 0386:** a tag may also be plain `v<version>`, which is not marked as a beta, and one notes file,
  `v<version>.md`, serves both.
- Release files are marked pre-release while the app is in beta. The version number itself stays plain
  (0.1.0) because macOS only accepts digits and dots in an app's version.

## Why we chose it
- A release is a stable place to download from, open to anyone without a GitHub account; Actions artifacts need
  a sign-in and expire after 14 days.
- Building from the tag means the downloads match one commit exactly, and the checksums let anyone check them.
- A draft keeps a person in charge of what goes public.

## What else we considered
- **Upload the latest CI artifacts by hand:** quicker once, but not repeatable and not tied to a tag.
- **Publish automatically on the tag:** skips User 1's check of what goes public.
- **Put "beta" in the version (0.1.0b1):** the Mac app's version must be digits and dots.

## What this costs us (the downsides)
- Each release runs three builds (about 15 to 40 minutes) separate from CI.
- A release published on the website is public for that half hour before its files arrive, and whatever notes
  were typed there are replaced by the notes file.
- Nothing is signed: Windows and macOS still warn, as before.
- Every new release needs its own notes file and a version change in two places.

## How hard it is to undo
Easy. Delete `.github/workflows/release.yml` and the release notes; a published release can be deleted on GitHub.
The version number can stay.

## We should revisit this if
- The hands-on checks of the second major release pass and the beta label can come off.
- Signing becomes available, or releases are wanted on every merge.
