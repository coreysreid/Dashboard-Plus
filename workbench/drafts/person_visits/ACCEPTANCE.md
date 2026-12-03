# Person visits: promotion checks

Checked against decisions 0121, 0126 and 0140–0145 on 3 December 2026. Use `example.toml` in a disposable data folder. Do not turn the draft on for an existing household to perform these checks.

| # | Action | Expected result |
|---|---|---|
| 1 | Load the module and fixture beside shipped People. | Two visits for Person A; one links to Example clinician; one has a future Go back by date. The generated migration creates only `person_visits__visits`. |
| 2 | Open Person A before pressing Show. | A count for the visit day is visible; kind, reason, notes and clinician are absent from page text, HTML attributes, link targets, title and accessible names. |
| 3 | Press Show, open each visit, then hide it. | The kind appears on the private timeline and short reason on the private record after Show only; Hide restores counts-only. A page refresh or new session does not silently reveal it. |
| 4 | Use Home, Needs attention, Things to do, all printed sheets, export and helper search before and after Show. | No visit kind, clinician, reason, notes or follow-up leaks into these surfaces. Test with a unique invented marker in each text field. |
| 5 | Create a visit from Person A's page. | Person A is preselected; all required fields are clear; optional clinician and Go back by can stay blank; narrow 320 px layout remains usable. |
| 6 | Delete Person A while visits exist; delete Example clinician. | The visited person is protected with a plain message; optional `seen_by` clears without deleting visits. |
| 7 | Leave the health-list sharing question unanswered and inspect the snapshot and change log for another computer. | No visit row, link pair or existence signal travels. It stays local, including a visit entered after pairing starts. |
| 8 | Answer **Keep them here**, then **Share them** and decline the private confirmation; finally confirm it. | Kept-here and declined states send nothing. A confirmed answer permits the visits to travel; the sharing page names Visits as a health list. Undo returns it to unanswered. |
| 9 | While Visits is shared, keep `reason` on this computer for one record. | The receiving computer either has a valid record with the field withheld or the UI prevents an invalid choice with plain words; sync does not silently lose or expose the reason. This is a core acceptance gate. |
| 10 | Enter a full card or identity number into Why and Notes; enter an ordinary short appointment reason. | The forbidden full numbers are refused with decision 0141 wording. The ordinary reason saves. The warning never promises to detect all pasted medical results. |
| 11 | Set Go back by in the past and add a later visit. | The date remains recorded on its visit, without a false reminder, missed-care message or automatic closure. If Lane A implements reminders, replace this row with separate due, dismiss and later-visit checks. |
| 12 | Load the module a second time and inspect migration ownership. | Existing rows survive; no People or core table is changed by this module's migration. |

Promotion is blocked until the intended person-page action and privacy/sync checks pass. The saved follow-up date can be promoted without a reminder if its wording remains explicit.
