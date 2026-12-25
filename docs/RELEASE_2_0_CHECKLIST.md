# Before you publish 2.0: a checklist for User 1

Machines have checked that each download is complete, starts, updates records from 0.1.0 and closes. This is the part
only a person at a real computer can check. Use made-up names. Allow about 30 minutes for each computer. If time is
short, do **Windows**, then **Updating**.

If a step fails, stop there and write down the computer, the step and the words on screen.

## 1. Get the files without publishing anything

1. Merge everything meant for 2.0 into `main` and wait for every check to be green.
2. On the [Actions page](https://github.com/coreysreid/Dashboard-Plus/actions), open the newest **CI** run on `main`.
3. Under *Artifacts*, download the one for each computer. Each is a zip that holds the real download.

## 2. On every computer

- [ ] It opens by following only the README, with no help.
- [ ] The browser shows the welcome questions. Answer them.
- [ ] Add three things to Household stock, one of them with a use-by date next week.
- [ ] Home shows that date under Needs attention.
- [ ] Press a heading in the Stock list: it sorts.
- [ ] Switch to **Read**: nothing can be changed. Switch back to **Edit**.
- [ ] Print the emergency sheet. It fits on one page.
- [ ] Close only the browser tab, then open Dashboard Plus again: the page comes back.
- [ ] Open it twice, quickly: one dashboard, no error.
- [ ] Settings, **Is my data healthy?** says all is well.
- [ ] **Save and exit**. Wait for *Saved and closed*, open it again: everything is there.

## 3. Windows (10 or 11, best on one that never had Python)

- [ ] Right-click the zip, *Extract All*. Double-click **Open Dashboard**.
- [ ] The blue "Windows protected your PC" box matches the README's words.
- [ ] Double-click **Open Dashboard** inside the zip, without extracting: it tells you to extract first.
- [ ] Copy the folder to a USB stick, use it, **Save and exit**, unplug, plug in again: nothing is lost.

## 4. Mac (Apple silicon only)

- [ ] About This Mac says Chip: Apple M1 or later.
- [ ] Drag the app to Applications and open it. The warning, and *Open Anyway* in Privacy & Security, match the README.
- [ ] The page appears within about 20 seconds.
- [ ] In Finder, `~/Library/Application Support/Dashboard Plus` holds the records.

## 5. Linux (64-bit Intel or AMD)

- [ ] `./open-dashboard.sh` opens the page.
- [ ] `./add-to-menu.sh`, then open it from the applications menu, and choose *Save and exit* there.

## 6. Updating (on at least one computer)

- [ ] Start with the 0.1.0 download. Add a few things. **Save and exit**.
- [ ] Replace everything except the `data` folder with 2.0 (on a Mac, replace the app). Open it.
- [ ] Home says **Dashboard Plus was updated** and names the copy.
- [ ] Your things are all there. **See your backups** lists one called *Before an update*.
- [ ] Put 0.1.0 back and open it: it refuses in plain words. Put 2.0 back: all is well.

## 7. The new parts most worth a try

- [ ] **Encryption:** with made-up records only, turn it on, print the kit, close, open with the password and key.
- [ ] **Sign-in:** add a second person, give both a password, turn on sign-in. Make one list only yours: the other
      person cannot find it.
- [ ] **Other devices at home:** pair a phone. Windows or the Mac may ask about its firewall: allow *private networks*
      only. Compare the fingerprint on both screens.
- [ ] **Sync:** with two computers on the same version, join them and press *Sync now*. Change the same thing on both
      and sync again: Review asks which to keep. Put one to sleep during a sync, wake it and sync again. On a Mac, allow
      the question about the local network. What else only two computers can show is listed in decision 0390.

## 8. Read

- [ ] The release notes, [`releases/v2.0.0.md`](releases/v2.0.0.md). If sections 3 and 4 passed, take out the line
      "Not tested by hand on real Windows or Mac computers".
- [ ] [`DECISIONS_FOR_REVIEW.md`](DECISIONS_FOR_REVIEW.md): what to change for 2.1.

## 9. Publish (only User 1 does this)

1. On GitHub, open **Releases**, then **Draft a new release**.
2. Type a new tag on `main`:
   - **`v2.0.0-beta`** if sections 3 or 4 have not been done by hand. It is marked as a beta. *(Recommended until then.)*
   - **`v2.0.0`** once they pass. It becomes the latest release.
3. Press **Publish release**. GitHub then builds the three downloads, checks them and adds them with the notes and
   checksums. **For about half an hour the release is public with no files.**
4. Check it shows three downloads and `SHA256SUMS.txt`. If it does not, open the red **Release** run on the Actions page.

After `v2.0.0-beta`, the same build can be published as `v2.0.0` later. If something needs fixing, that is 2.0.1 or 2.1.
