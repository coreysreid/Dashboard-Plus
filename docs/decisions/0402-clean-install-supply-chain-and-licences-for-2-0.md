# 0402. Clean install, supply chain and licences checked for 2.0

- **Status:** Accepted
- **Date:** 2026-12-26
- **Decided by:** User 1 ("Aim for a polished 2.0 release across all three platforms", 24 December 2026; "Implement recommend decisions ... I'll review"); Claude for how it is done (delegated)
- **Builds on:** 0386 (desktop 2.0 made ready), 0065 (the licence, which this record does not touch), 0141 (what is never kept), 0233 (the Linux folder), 0400 (Windows and Mac faults)

## In plain words
Before 2.0 goes out, the libraries it is built from were checked the way a stranger would meet them: a clean copy of the project, a clean Python, only the locked and checksummed libraries, then the program started on a household. Every library's licence was read and the licence texts now travel inside every download. The libraries were checked against the published list of known faults. Two of the thirteen (Flask and Werkzeug) are behind fixes for faults that do not reach this program in the way they were reported; one small guard now closes the only way they could be touched, and the upgrades are listed for 2.1. Nothing was tagged or published.

## What was checked (and what came out)
**1. A clean install.** A fresh clone of the merged branch in a new folder, a new Python 3.12 virtual environment, no `PYTHONPATH`, and `pip install --require-hashes -r requirements.lock` only. It installed all 13 libraries at the pinned versions. A Linux package was then built from that clone (the real Python download, checksum checked, the real libraries) and `tools/smoke_test_portable.py` passed on it: every file and library present, first-run wizard, records from the 0.1.0 beta updated, a browser without the launch link turned away, saved and closed. A made-up household (Garcia) was loaded into a new data folder and started from the clone with Python's isolated mode: Home, Settings and Help answered 200. The Windows and Mac packages cannot be run here (see "What was not checked").

**2. The same libraries everywhere.** `requirements.txt`, `requirements.lock`, `pyproject.toml` and the three build scripts name the same 13 libraries and versions. One fault: `pyproject.toml` said `dependencies = []` while the real list lived elsewhere. It now lists the same exact pins, and a test fails if the three ever differ. The three build scripts read only `requirements.lock`, never name a pin of their own, and ask pip for `--require-hashes --only-binary=:all: --no-deps` with the platform and Python version spelled out, so pip itself refuses a missing wheel. All three use Python 3.12.10 (Windows from python.org, Mac and Linux from python-build-standalone 20250409); CI uses 3.12.

**3. Ready-made files exist for every platform.** For Python 3.12 (`cp312`) all 13 pinned libraries were downloaded with their checksums checked against the lock, for `win_amd64`, `macosx_11_0_arm64` and `manylinux2014_x86_64`: 13 files each. (`cryptography` 51.0.1 is a `cp311-abi3` file for each, which serves 3.12; `cffi` and `markupsafe` have their own `cp312` files; the rest are pure Python.) There is no Intel Mac file by design (0386).

**4. Nothing unpinned is imported.** Every import under `src/` and `tools/` (including those inside functions, in `try` blocks and by name through `importlib`) is the standard library, this project's own code, or one of the 13 pinned libraries. There are no optional imports of anything else. A test does this scan (`tests/test_supply_0402.py`) so a new import of an unpinned library fails at once.

**5. Licences.** Read from each installed library's own metadata and licence files:

| Library | Version | Licence |
|---|---|---|
| Flask | 3.1.1 | BSD-3-Clause |
| Werkzeug | 3.1.3 | BSD-3-Clause |
| Jinja2 | 3.1.6 | BSD-3-Clause |
| MarkupSafe | 3.0.2 | BSD-3-Clause |
| ItsDangerous | 2.2.0 | BSD-3-Clause |
| Click | 8.1.8 | BSD-3-Clause |
| Blinker | 1.9.0 | MIT |
| Colorama | 0.4.6 | BSD-3-Clause |
| Waitress | 3.0.2 | Zope Public License 2.1 |
| tzdata | 2025.2 | Apache-2.0 |
| cryptography | 51.0.1 | Apache-2.0 or BSD-3-Clause (our choice) |
| cffi | 2.1.1 | MIT-0 |
| pycparser | 3.12 | BSD-3-Clause |
| Python (bundled) | 3.12.10 | Python Software Foundation License 2; it holds OpenSSL (Apache-2.0), SQLite (public domain), zlib, libffi (MIT), Expat (MIT), xz, bzip2, mpdecimal (BSD-2), and on Mac and Linux libedit (BSD-3), ncurses (MIT-style), Tcl and Tk (BSD-style) |

All of these are permissive and can be shipped inside a program released under the GNU AGPL (0065); Apache-2.0 and the Zope licence are on the Free Software Foundation's list of licences that work with GPL version 3. None is a copyleft or "no commercial use" licence. Their conditions are the same: keep the licence text and notices with the program. The `cryptography` wheel carries a private copy of OpenSSL, which is Apache-2.0, so its notice must travel too.

**The project's own licence, as it is today** (not chosen or changed here): the repository has a `LICENSE` file with the GNU AGPL version 3 text, `pyproject.toml` says `AGPL-3.0-or-later`, the README carries the copyright line "the Dashboard Plus contributors", and decision 0065 records User 1 choosing it. So a licence exists and is consistent. One consequence to know: the AGPL asks that whoever receives the program can get its source; every download ships the program as readable Python under `app/src` and `app/modules`, so it does. The build scripts (`tools/`) are not inside the downloads, only in the public repository.

**What the downloads carried before.** Every package already had `LICENSE.txt` (the project's own) and every library's licence files, because pip keeps them in each `*.dist-info` folder inside `lib`; the Python's own `LICENSE.txt` was there too. That is complete for the libraries but easy to miss, and nothing named the libraries Python carries inside itself. A new `THIRD_PARTY_NOTICES.txt` is now written by each build (`tools/notices.py`): it states the project's own licence, then each library with its version, licence and every licence and notice file it came with, then the Python's licence text and the list above. It sits at the top of the Windows zip, the Linux folder and the Mac folder, and also inside the Mac app. It is generated, so it cannot drift from the libraries actually installed.

**6. Known faults in the libraries (vulnerabilities).** `pip-audit` is not installed here and the OSV service (api.osv.dev) is not reachable from this machine (the network refused it), so neither was used. PyPI's own record for each exact version carries the same published advisories, and that was reachable, so it was read for all 13 pinned versions on 26 December 2026. This is **a different source from pip-audit, not the same check**. Result:

| Library | Pinned | Latest | Pinned released | Known faults against the pinned version |
|---|---|---|---|---|
| Flask | 3.1.1 | 3.1.3 | May 2025 | 1 (CVE-2026-27205): the session may be cached by a shared caching proxy; fixed in 3.1.3 |
| Werkzeug | 3.1.3 | 3.1.9 | Nov 2024 | 4 (CVE-2025-66221, CVE-2026-21860, CVE-2026-27199, CVE-2026-102598): Windows device names such as `NUL` or `CON.txt` let `safe_join` / `send_from_directory` open a device and hang a read; fixed in 3.1.4, 3.1.5, 3.1.6 and 3.1.9 |
| Jinja2 | 3.1.6 | 3.1.6 | Mar 2025 | none, current |
| MarkupSafe | 3.0.2 | 3.0.4 | Oct 2024 | none, 2 patch releases behind |
| ItsDangerous | 2.2.0 | 2.2.0 | Apr 2024 | none, current |
| Click | 8.1.8 | 8.5.1 | Dec 2024 | none, 4 minor releases behind |
| Blinker | 1.9.0 | 1.9.0 | Nov 2024 | none, current |
| Colorama | 0.4.6 | 0.4.6 | Oct 2022 | none, current (no newer release) |
| Waitress | 3.0.2 | 3.0.2 | Nov 2024 | none, current |
| tzdata | 2025.2 | 2026.6 | Mar 2025 | none, but its time-zone rules are 21 months old |
| cryptography | 51.0.1 | 51.0.1 | Dec 2026 | none, current |
| cffi | 2.1.1 | 2.1.1 | Aug 2026 | none, current |
| pycparser | 3.12 | 3.12 | Oct 2026 | none, current |

What reaches this program: the program binds to this computer only, behind a launch key, and answers no other host name (0386 and earlier). The Flask fault needs a caching web proxy in front of the program: there is none. The Werkzeug faults need a read of a file named after a Windows device through Flask's `/static/` route (the program never calls `send_from_directory` or `safe_join` itself). That route is open to the page without a sign-in, so a page or helper on the same computer could ask for `/static/NUL` and tie up one of the web server's few worker threads. It cannot read or change a record. **A guard now answers 404 to any `/static/` address with a Windows device name in it** (`CON`, `PRN`, `AUX`, `NUL`, `COM0-9`, `LPT0-9`, with or without an extension, trailing dots or spaces, or a colon), tested against all four reported forms, and real files are unaffected. The fixed libraries are the 2.1 upgrade; the guard stays as a second wall.

The bundled Python is also behind: 3.12.10 was the last 3.12 with ready-made installers, and its Mac and Linux build holds Expat 2.6.3 and OpenSSL 3.0.16, both older than their current releases. I could not list the Python's own advisories from here, so I say only that it is not current. Refreshing the Python download is a 2.1 item (Windows needs a newer embeddable build from python.org, or a switch to the same builds Mac and Linux use).

**7. Nothing private in the packages.** `tools/check_privacy.py` covers the repository (it passes). Its idea now also covers a built package: `check_privacy.py --package FOLDER` checks the project's own files in the package with every rule the repository gets, and for the libraries and the Python only the checks that cannot be false alarms (database or key files, a SQLite file by its contents, and any folder of the computer that built it, such as the repository path). The libraries and Python are left out of the personal-path and name rules on purpose: they contain example paths such as a Windows user folder in their own documentation. Run on the Linux package built from the clean clone (5,700 files) it found nothing; the built Windows, Mac and Linux folders made in the tests are checked the same way, and a test proves the scan finds a database, a key file, a personal path and a builder's folder when they are planted. One thing the scan showed and the run does not break: starting a copy of the package writes `__pycache__` files that contain that copy's path, so a package folder that has been run should be rebuilt before being zipped. The build itself never ships `__pycache__`, and the archive made before the run was clean.

## What was not checked
- **Windows and macOS were not run.** The Windows zip and the Mac app were built by the tests with stand-ins for the Python download (0386 records that python.org could not be reached from the building computer); only their wheels were downloaded and checksum-checked. Starting them on a real Windows 10 or 11 and a real Apple-silicon Mac is still the one thing only a person with those computers can do (see 0386 and the release checklist).
- **The Windows and Mac Python's own licence files** were not seen, only what the Linux Python carries. The notices file reads whatever `LICENSE.txt` the Python has, and says plainly if it has none; but which C libraries the Windows Python holds is by python.org's published list, not by opening it.
- **The full licence text of each small library inside Python** (zlib, Expat, libffi, bzip2, xz, mpdecimal, libedit, ncurses) is not in the download. The notices name them and their licences; their texts are in the full python-build-standalone archive, which is large and not downloaded by the build. Reproducing the texts is a 2.1 item. The Tcl, Tk and Tix licence files are in the Python folder already.
- **pip-audit and OSV** were not run (see 6).
- **A Windows machine's wheels for `python.org` 3.12.10 specifically** were checked as `cp312` files, not by installing on Windows.

## Decisions taken for User 1 to review (2.1)
| Taken | Not taken |
|---|---|
| The project's own licence was left exactly as it is (AGPL v3 or later, decision 0065); nothing was added, changed or chosen. | Choosing or changing the licence. |
| Every build writes `THIRD_PARTY_NOTICES.txt` (generated from the installed libraries) at the top of each download, and inside the Mac app. | Relying on the licence files already inside each library's folder; a hand-written notices file. |
| `pyproject.toml` lists the same 13 exact pins as `requirements.txt`, checked by a test. | Leaving it empty; making it the single source of the pins. |
| No library was upgraded in this piece. Flask 3.1.3 and Werkzeug 3.1.9 (fixes), and Click, MarkupSafe and tzdata, are listed for 2.1. | Upgrading Flask and Werkzeug now; upgrading everything. |
| A small guard turns away `/static/` addresses that name a Windows device, as a second wall that stays after the upgrade. | Waiting for the upgrade alone. |
| PyPI's published advisories for each exact version were used as the fault list because pip-audit and OSV could not be reached; said plainly above. | Skipping the check; trusting "latest" alone. |
| `check_privacy.py --package` checks a built package with the repository's rules for our own files and a narrow set for the libraries and Python. | Running the full repository rules on the libraries (false alarms on their own documentation); no package check. |
| The notices name the C libraries inside Python and their licences but do not copy their full texts. | Downloading the full Python archive in every build to copy them. |
| The bundled Python stays at 3.12.10 for 2.0; a newer one is a 2.1 item. | Changing the Python for 2.0. |

## Why we chose it
- A strange computer, a clean Python and only the locked, checksummed files is the way a stranger will meet 2.0. If it passes there, "works on the building computer" is not what was tested.
- The licence texts are a condition of the licences, not a courtesy; generating the file means it cannot go stale.
- A guard is small, tested and takes nothing away; an upgrade of the web framework in the last days before release is the larger risk.

## What else we considered
- Upgrading Flask and Werkzeug now. Both are patch releases in the same series and are probably fine, but the brief was to leave libraries alone unless broken, and a full re-test of every page on every platform is a bigger step than the faults call for.
- Copying the full texts of the small C libraries inside Python. See above.

## What this costs us (the downsides)
- Two pinned libraries have published faults until 2.1. They do not reach the program as reported (explained above), but a household's security reviewer would still see them in a scan.
- The notices file adds about 60 KB to each download.
- The package scan finds only what its rules cover; a real name in a third-party library would not be seen (none is expected).
- The clean-install result is for Linux with Python 3.12.3 (the clone) and 3.12.10 (the bundled one); other systems are by wheels and builds only.

## How hard it is to undo
Easy. Remove the `notices.write_notices` calls, the guard in `web/app.py`, the package scan and the `pyproject.toml` list; nothing else depends on them.

## We should revisit this if
- Any pinned library gets a new advisory, or User 1 wants the audit repeated with `pip-audit` where it can be reached.
- The Python download is refreshed (the notices list and the libraries inside it will change).
- User 1 chooses a different licence for the project.
