# Before you publish 2.0: a checklist for User 1

Decision 0395 is a dry run of this release. Nothing was tagged, published or pushed. Part A says what machines checked, and how,
so you do not repeat it. Part B is what only a person at a real Windows PC or Mac can confirm: tick it as you go. Use made-up
names. Allow about 30 minutes for each computer. If time is short, do **Windows**, then **Updating**.

If a step fails, stop there and write down the computer, the step and the words on screen.

## Part A. Checked by a machine (25 December 2026)

**The Linux download was built and run for real on a Linux computer**, with the repository's own `tools/build_linux.py`
(the real Python download, checked against its pinned checksum, and the real pinned libraries):

- [x] **Built:** 26.8 MB `.tar.gz`, about 100 MB unpacked. (It was 71.6 MB until the debugging notes in the bundled Python's
      shared library, 204 MB of the 239 MB, were cut out; the build now does that.)
- [x] **Unpacked** into a new empty folder named `Fam ílía Ünï 家/` (spaces, accents, other scripts), and run from
      there with an empty home folder, no `PYTHONPATH`, and **no network at all** (a network namespace with only the loopback
      address; a connection to anything outside said "Network is unreachable").
- [x] **First run:** the data folder was made beside the program, a browser without the launch key was turned away, the
      welcome page appeared, the questions were answered, Home opened, and *Is my data healthy?* said **No problems found**.
- [x] **Stop and start:** *Save and exit* said **Saved and closed**, the program ended with code 0, the run file went and a
      closing backup was made. The next start did not show the welcome page and the two names were still saved.
- [x] **Opening it twice:** the second copy said **Dashboard Plus is already open** and ended, leaving one program.
- [x] **Stopped from outside:** Ctrl+C saved and closed. `kill` (the system's stop, logout or shutdown) and a closed terminal
      window **used to stop it with no closing backup**; they now do a full *Save and exit* (fixed here, tested). Even a
      forced kill leaves nothing that stops the next start.
- [x] **Updating:** the three older data files in `tests/older_data/` (0.1.0 beta, and core steps 13 and 19) were each put in
      a new data folder and started. Each said **Dashboard Plus was updated**, made exactly one `before-update-…` copy, and
      passed *Is my data healthy?*.
- [x] **What is inside:** 6,487 entries, one top folder, nothing owned by the building computer. No `tests`, `docs`, `tools`,
      `.git`, `workbench`, scratch files, `config.toml`, database files or keys. No home-folder, scratch-folder or other path
      from the building computer anywhere, in text or binary. The only email addresses are the Python and library authors' own, in
      their licences. The only "token" hit is a key *type name* in `cryptography`. One library (`colorama`) carries its own
      small test folder.
- [x] **The menu:** `add-to-menu.sh` wrote a valid entry for that folder name; `remove-from-menu.sh` took it out, twice.

**Windows and Mac were read line by line and run as far as Linux allows:**

- [x] **The right libraries exist for each system.** All 13 pinned libraries were downloaded from PyPI for Windows
      (`win_amd64`), Apple silicon (`macosx_11_0_arm64`) and Linux, and every checksum in `requirements.lock` matched.
      `cryptography` has a file for each. For Intel Macs there is none, as 0386 says.
- [x] **The Mac app was built whole** on Linux with the real Apple-silicon Python: 21.9 MB zip, launcher and `python3.12`
      runnable after unzipping, links kept as links, `Info.plist` right (macOS 11, no Dock icon, local-network question).
- [x] **The Windows zip was built** with the real Windows libraries and a stand-in for the Python download (python.org
      cannot be reached from the building computer): 1,937 entries, the longest path 91 letters (Windows stops at 260), no
      two names that differ only in capitals, none Windows cannot hold, batch files with Windows line endings and plain
      letters only, every path in them in quotes, and the bundled Python told to use nothing outside its folder.
- [x] **The release workflow** (`release.yml`) builds each download on its own system, starts and closes it before keeping it,
      uses no secret and never signs, publishes nothing by itself, and writes `SHA256SUMS.txt`. Its tag rule was run for
      `v2.0.0` and `V2.0.0-beta`. The Windows step now also refuses to build without a pinned checksum.
- [x] **The guides:** each of the three now says what to click, which warnings to expect and why, how to check the download,
      update, get records back, where they live and how to uninstall without losing them.

`tests/test_release_dry_run_0395.py` runs these facts on every change, on Linux, with no network. GitHub's own computers
also build, start and close the Windows, Mac and Linux downloads for every change (`tools/smoke_test_portable.py`).

**Also checked by machine since the dry run** (decisions 0396 to 0398, and `tests/test_docs_0401.py`):

- [x] Every link from Home and Help opens, at three window widths, every detail level, Larger and Largest text, by keyboard
      only and with scripts off (0396).
- [x] A damaged, emptied, locked, read-only or full data file is said in plain words, and the good copy is never touched;
      a failed backup shows on Home; a restore refuses a cut or wrong copy (0398).
- [x] 20,000 records over fourteen lists: Home about 1 second, a list page under 100 ms, filters 0.25 s (0398).
- [x] Every relative link and heading link in `docs/` and the README resolves, `docs/INDEX.md` lists every document, and the
      version in the release notes, README and package agree (0401).

## Part B. Only a real computer can confirm

Not checked: **a real Windows PC, a real Mac, a desktop Linux used by hand, what Windows and macOS say about a real
download, a firewall's question, antivirus, or Windows on ARM.** Nothing is signed or notarised.

### 1. Get the files without publishing anything

1. Merge everything meant for 2.0 into `main` and wait for every check to be green.
2. On the [Actions page](https://github.com/coreysreid/Dashboard-Plus/actions), open the newest **CI** run on `main`.
3. Under *Artifacts*, download the one for each computer. Each is a zip that holds the real download.

### 2. On every computer

- [ ] It opens by following only the README, with no help.
- [ ] The browser shows the welcome questions. Answer them.
- [ ] Add three things to Household stock, one of them with a use-by date next week.
- [ ] Home shows that date under Needs attention.
- [ ] Press a heading in the Stock list: it sorts. Use the **Filter** box on it: the count says "Showing … of …".
- [ ] Settings, **Text size**: choose Largest. Nothing runs off the screen. Put it back to Normal.
- [ ] Open **Help** and **What's new in 2.0**: both open, and every link on them works.
- [ ] Switch to **Read**: nothing can be changed. Switch back to **Edit**.
- [ ] Print the emergency sheet. It fits on one page.
- [ ] Close only the browser tab, then open Dashboard Plus again: the page comes back.
- [ ] Open it twice, quickly: one dashboard, no error.
- [ ] Settings, **Is my data healthy?** says all is well.
- [ ] Make a backup, look at it, then **Restore from a backup** and press Undo: everything is as it was.
- [ ] **Save and exit**. Wait for *Saved and closed*, open it again: everything is there.
- [ ] The folder or app can be **deleted** afterwards as the guide says, and a copy of the `data` folder (or on a Mac, of
      the Application Support folder) still opens with a fresh copy of the program.

### 3. Windows (10 or 11, best on one that never had Python)

- [ ] Right-click the zip, *Extract All*, into a folder whose name has a space and an accent, such as `Mi Casa José`.
      Double-click **Open Dashboard**.
- [ ] **Which warning appears?** The README says a blue "Windows protected your PC" box (*More info*, *Run anyway*) **or**
      a small "Open File - Security Warning" (*Run*). Write down which, and whether its words match the README.
- [ ] Double-click **Open Dashboard** inside the zip, without extracting: it tells you to extract first.
- [ ] Close the black window with its **X** instead of *Save and exit*, then open it again: the page comes back and
      everything is there.
- [ ] Windows Security does not remove or flag any file. If it does, note which file and the words.
- [ ] Turn on *Other devices at home*: the firewall asks. Does it say "Python" and offer *Private networks*, as the README says?
- [ ] Copy the folder to a USB stick, use it, **Save and exit**, unplug, plug in again: nothing is lost.
- [ ] Delete the folder as the *Uninstalling* section says: nothing else was left behind except `%LOCALAPPDATA%\Dashboard Plus`.

### 4. Mac (Apple silicon only)

- [ ] About This Mac says Chip: Apple M1 or later.
- [ ] Drag the app to Applications and open it. The warning says it "could not verify" (macOS 15) or something close: write
      down your macOS version and whether *Done*, *Move to Trash* or *Move to Bin*, and *Open Anyway* in Privacy & Security,
      match the README.
- [ ] The app starts at all (no "damaged" or "can't be opened" message, no immediate crash): an Apple-silicon Mac refuses
      programs with no signature, and ours rely on the signatures the Python build and the libraries already carry.
- [ ] Open it **from Downloads without moving it** once: it still starts and finds its records.
- [ ] The page appears within about 20 seconds.
- [ ] In Finder, `~/Library/Application Support/Dashboard Plus` holds the records.
- [ ] Quit the Mac without *Save and exit*, then open the app again: all is there.

### 5. Linux (64-bit Intel or AMD)

- [ ] Unpack with the file manager's *Extract Here* instead of `tar`: `open-dashboard.sh` is still runnable.
- [ ] `./open-dashboard.sh` opens the page.
- [ ] `./add-to-menu.sh`, then open it from the applications menu, and choose *Save and exit* there.
- [ ] Close the terminal window it was started from: it saves and closes (checked by machine with a signal; this checks
      your terminal does the same).

### 6. Updating (on at least one computer)

- [ ] Start with the 0.1.0 download. Add a few things. **Save and exit**.
- [ ] Replace everything except the `data` folder with 2.0 (on a Mac, replace the app). Open it.
- [ ] Home says **Dashboard Plus was updated** and names the copy.
- [ ] Your things are all there. **See your backups** lists one called *Before an update*.
- [ ] Put 0.1.0 back and open it: it refuses in plain words. Put 2.0 back: all is well.

### 7. The new parts most worth a try

- [ ] **Encryption:** with made-up records only, turn it on, print the kit, close, open with the password and key.
- [ ] **Sign-in:** add a second person, give both a password, turn on sign-in. Make one list only yours: the other
      person cannot find it.
- [ ] **Other devices at home:** pair a phone. Windows or the Mac may ask about its firewall: allow *private networks*
      only. Compare the fingerprint on both screens.
- [ ] **Sync:** with two computers on the same version, join them and press *Sync now*. Change the same thing on both
      and sync again: Review asks which to keep. Put one to sleep during a sync, wake it and sync again. On a Mac, allow
      the question about the local network. What else only two computers can show is listed in decision 0390.

### 8. Read

- [ ] The [README](../README.md) top (**What 2.0 includes**) says what the program now does and no more.
- [ ] The release notes, [`releases/v2.0.0.md`](releases/v2.0.0.md). If sections 3 and 4 passed, take out the line
      "Not tested by hand on real Windows or Mac computers".
- [ ] [`DECISIONS_FOR_REVIEW.md`](DECISIONS_FOR_REVIEW.md): what to change for 2.1, and the list *Decisions taken for User 1
      to review (2.1)* in [decision 0395](decisions/0395-release-dry-run-for-2-0.md).

### 9. Publish (only User 1 does this)

1. On GitHub, open **Releases**, then **Draft a new release**.
2. Type a new tag on `main`:
   - **`v2.0.0-beta`** if sections 3 or 4 have not been done by hand. It is marked as a beta. *(Recommended until then.)*
   - **`v2.0.0`** once they pass. It becomes the latest release.
3. Press **Publish release**. GitHub then builds the three downloads, checks them and adds them with the notes and
   checksums. **For about half an hour the release is public with no files.**
4. Check it shows three downloads and `SHA256SUMS.txt`. If it does not, open the red **Release** run on the Actions page.
5. Download one file and compare it with its line in `SHA256SUMS.txt`, as the README says.

After `v2.0.0-beta`, the same build can be published as `v2.0.0` later. If something needs fixing, that is 2.0.1 or 2.1.
