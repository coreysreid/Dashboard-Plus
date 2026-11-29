# Try the current Windows build for one hour

This is a solo run on your own Windows 10 or 11 computer. Use a **fresh extracted copy** of the latest green `main` build and only the invented records below. Do not open your household's real `data` folder. Keep [FEEDBACK.md](FEEDBACK.md) beside you. Set a 60-minute timer; each slot is a guide. If a step stalls for two minutes, note its screen and exact words, then move on. Do not put real names, phone numbers, account or card numbers, medical details, passwords, codes, helper keys or identifying screenshots in feedback. You are checking how the product feels.

The current build includes read-first record pages and **Arrange this page** (decisions 0148–0149), Money with manual entries (0147) and **Bring in from a bank file** (0150), the sharing choices (0140/0145), and **Bring in earlier entries** (0137). The bank file below is **not** a bank export; it is a tiny invented file to check the on-screen review.

| # | Minutes | Do this | Notice |
|---|---:|---|---|
| 1 | 5 | On the [project Actions page](https://github.com/coreysreid/Dashboard-Plus/actions), open the newest green run on `main`. Download **dashboard-plus-windows** under Artifacts, extract its inner `Dashboard-Plus-<version>-windows.zip`; this creates a fresh **Dashboard Plus** folder, and double-click **Open Dashboard**. | Could you find the right file and get through any Windows warning? Did the browser open without help? |
| 2 | 6 | On Welcome, enter **Alex Example** and **Jamie Example**, choose your country and a made-up home description. Switch on **People**, **Pets**, **Pet feeding log**, **Medicine doses**, **Household stock** and **Money**. If Money is not on the setup list, switch it on in Settings. Finish setup. | Did grouped Home make the enabled areas clear? Was Money clearly optional? |
| 3 | 5 | Add a pet named **Demo pet**. In Money, add **Everyday** with starting balance **100.00** and **Savings** with **20.00**, both starting on **1 November 2026**, in your household currency. Use **01/11/26** in AU/UK or **11/01/26** in the US. Leave last-four digits blank. | Did the account form ask for only a name and optional last four, never a full number? Could you find each new record again? |
| 4 | 5 | Open **Settings → What your other computers get**. Find the health lists still asking **Share them or keep them here?** Choose **Keep them here** for Medicine doses. Choose **Share them** for one Pets health list, then use **Undo** so it asks again. Leave other unanswered lists alone. Glance at Money's initial sharing choice. | Could you tell what stays here before an answer, what sharing would send later, and how to change your mind? No other computer is paired yet. |
| 5 | 3 | Check **Tidy sensitive details** by keeping the `http://127.0.0.1:<number>` part of the browser address and opening `/tidy` on that same address. In a fresh trial, expect **Nothing to tidy**. Return Home. | Was the empty page understandable? **Do not type a code or full number just to make this page nonempty.** Tidying old saved values needs a separate migration fixture. |
| 6 | 8 | Make the invented `demo-weights.csv` below in Notepad. In **Pets → Weigh-ins**, choose **Bring in earlier entries**, **Read the file**, check the Pet/Date/Weight matches and press **Check the rows**. Read the two rows and bring them in. Leave them saved for task 7; if time remains, read the same file again to see whether its rows are marked as possible repeats, but do not add them twice. | Were the rows clear before save? Did the pet name match Demo pet? Did a repeated row ask rather than silently double? |
| 7 | 6 | Open Demo pet. Before Edit, look for the latest **4.3 kg** weight, its change, the weight chart and the table with the same numbers. Open **Arrange this page**: move the weight card earlier, hide and show Details, then **Put back as it was**. Add one invented **Demo kibble** feeding and glance at the Feeding calendar. Open Alex Example's page if time remains. | Did the pages read first and use your screen? Were Edit, the chart, the calendar and each card's controls findable? Did arranging work with buttons and the keyboard? |
| 8 | 9 | In Money, add **12.50 Money out** from Everyday to **Example Grocer**, then **5.00 Money in** from **Sample refund**, both on **28 November 2026**. Use **Move money between my accounts** for **10.00** from Everyday to Savings, also on **28 November 2026** (AU/UK **28/11/26**, US **11/28/26**). Press **Show amounts** on Accounts and the November **Money in and out** page. | Before a bank file, Everyday should be **82.50**, Savings **30.00**; the month should show **12.50 out**, **5.00 in**, and leave the move out of both. Does a refund-like Money in read clearly? |
| 9 | 8 | Make the invented `demo-bank.csv` below in Notepad. On Everyday open **Bring in from a bank file**, press **Show**, choose the CSV and **Read the file**. Check which columns are Day, description and amount; check that a minus means Money out. Press **Check again** if you change a match. Read both preview rows, then **Bring in the ticked rows** and use the offered **Undo**. | Did the file stay on your computer? Were dates, signs, any possible repeats, and the chosen account clear before save? After Undo, Everyday should return to **82.50**. |
| 10 | 5 | Choose **Save and exit**, then **Save and exit now**, and wait for **Saved and closed**. Answer [FEEDBACK.md](FEEDBACK.md) using task numbers and exact screen words. | Did you know when it was safe to close or unplug a USB stick? What one change mattered most? |

**Total: 5 + 6 + 5 + 5 + 3 + 8 + 6 + 9 + 8 + 5 = 60 minutes.** Stop a task when its slot ends. Missing a task is useful feedback; do not invent a success. You can keep testing later from the same demo folder.

## Make the two invented CSV files

For each block, open Notepad, paste exactly the lines shown, choose **File → Save as**, set **Save as type: All files** and **Encoding: UTF-8**, and save under the exact `.csv` name in your trial folder. Do not use a real tracker or bank statement for this run. The dates below are ISO year-month-day, so they mean the same day in AU, UK and US.

Save this block as **`demo-weights.csv`**:

```csv
Pet,Date,Weight
Demo pet,2026-11-20,4.1
Demo pet,2026-11-27,4.3
```

Save this block as **`demo-bank.csv`**:

```csv
Date,Description,Amount
2026-11-25,Example cafe,-3.00
2026-11-26,Sample refund,2.00
```

The second block is deliberately short and contains no account number. It is a **test file**, not evidence that a bank uses these headings. After a successful import, the invented Everyday balance would be **81.50** (82.50 − 3.00 + 2.00); Undo should return it to **82.50**. The month figures would briefly show **15.50 Money out** and **7.00 Money in**. Money back remains a separate Money in entry; no refund is linked automatically.

The Windows download, launch, warning and closing words follow [README.md, Using it on Windows](../../../README.md#using-it-on-windows). Screen labels and behavior were checked against current main and decisions 0137, 0140, 0145, 0147–0150 on **29 November 2026**. All names, figures and dates here are invented for a usability check, not household supply, care or financial advice. The test does not verify an actual bank connection, a paired computer, a real old-data migration or a printed sheet.
