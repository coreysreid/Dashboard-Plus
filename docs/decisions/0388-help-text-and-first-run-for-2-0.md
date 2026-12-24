# 0388. Help text and the first run for 2.0

- **Status:** Accepted
- **Date:** 2026-12-24
- **Decided by:** User 1 ("Aim for a polished 2.0 release", and earlier, wording must be plain and short); Claude (how, delegated by User 1)
- **Builds on:** 0189, 0195, 0203 and 0328 (Help), 0270 (first questions), 0309, 0369 and 0379 (who uses, sign-in, levels), 0386 (the update copy)

## In plain words
- Every new 2.0 feature has its own short Help page, written for someone with no technical background: what it is, how to turn it on, what it does and does not do, and what to do if something goes wrong. Each is linked from its own screen and from the Help index.
- The first questions gain two small optional steps (how much to see, and whether several people use the computer) and one line saying where encryption and other devices are. Skipping them changes nothing.
- A "What's new in 2.0" page says the news in plain words. Home links it once after an update, and it can be put away.
- The top of the README now says what the app is, what 2.0 includes, where to install it and the privacy promise.

## What we chose
1. **Fourteen new Help pages**, each about 300 words: Read and Edit, What's new, When Dashboard Plus is updated, Sorting a list and saving the order, My own conversions, A pet's plan and its doses, Go back by, Is my data healthy?, Encrypted records, Printing and the detailed health download, Owners and groups, Sharing some details and Shared with me, Other devices at home, Sync between computers. Detail levels already had a short page. The older long pages keep their sections and each now points to the short page, so no old bookmark breaks. The Help index has a sixth heading, "People, pets and vehicles". Settings screens for these features now open the short page.
2. **No jargon** in any Help page or in What's new: no decision numbers, "migration", or "TLS". The home certificate is explained as how a device knows it has reached this computer. A test keeps these words out. One old "(decision 0267)" was taken out of a page.
3. **Encryption says the hard part first:** if the password and the Secret Key are both lost, the records are gone for good.
4. **First run:** under "What to track", two optional questions with a choice already ticked: *How much do you want to see?* (Simple, Standard suggested, Advanced) and *Who uses this computer?* (just one way, or several who each want their own sign-in). Then one line: Encryption and Other devices at home are later options in Settings. Nobody is asked for a password, ID number or any secret. Answering "several" does not turn Sign-in on, because that needs a password for each person; Home shows one line after setup with links to *Who uses Dashboard Plus* and *Sign-in*.
5. **What's new in 2.0** is at `/whats-new`, from the news in `docs/releases/v2.0.0.md`. Home shows one line, with a "Not now" button, only after an update that made a copy, and never again once put away (kept as a setting, `whats_new.dismissed`, so it is in backups). The page is also linked from Help, and "Do not show this on Home again" is on the page itself.
6. **README** starts with *What it is*, *What 2.0 includes*, *How to install it* (links to the Windows, Mac and Linux guides and the Releases page) and *Our promise about your privacy*.

## Why we chose it
- A newcomer cannot use a feature whose page is a long reference. Short pages, one task each, matched how User 1 asked for wording.
- The first run stays quick: two radio buttons that are already answered, and one sentence.
- Not turning Sign-in on from the first run avoids asking for passwords there (decision 0141).

## What else we considered
- **Turning Sign-in on at once** when "several" is chosen. Lost: it needs a password for each person, which belongs in Settings.
- **One long "what's new" in Help only.** Lost: nobody opens Help after an update.
- **Moving the long sections out of the old pages.** Lost: old bookmarks, and other pages' tests point at those sections.

## What this costs us (the downsides)
- The same fact sits in a short page and in a long section, so a change must be made twice. The short page links to the long one.
- Two more questions on the first screen. They are optional, but the page is a little longer.
- "Several of us" only points to Sign-in; a household that ignores the line stays as before.

## How hard it is to undo
Easy. The new pages, the two questions and the What's new page are separate files and one small block in the setup page.

## We should revisit this if
- A new household still asks how to use a feature that has a page, or skips the two questions every time.
- Households want Sign-in to be turned on from the first run.

## Decisions taken for User 1 to review (2.1)
| Taken | Not taken |
|---|---|
| Short pages are added beside the long ones, which point to them. | Replace the long sections. |
| The first run asks two optional questions with the suggested answer ticked: Standard, and "just one way". | Ask nothing new; or ask each as its own screen. |
| "Several of us" shows a pointer on Home and does not turn Sign-in on. | Turn Sign-in on from the first run. |
| Encryption and Other devices at home are named in one line, not asked. | Ask about them in the first run. |
| What's new is linked from Home once after an update, and from Help. | Show it on every start, or only in Help. |
| Dismissing What's new is remembered for 2.0 only, so 2.1 can show its own. | Remember it for every version. |
| The Help index has a sixth heading, "People, pets and vehicles". | Fit them under "Every day", which was full. |
| The README top is plain words with links to the three install guides. | Copy the install steps into the top. |
