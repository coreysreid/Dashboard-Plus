# Health sharing asks first: decision 0145 re-walk

Batch 25 item 142, checked **29 November 2026** against shipped [decision 0145](../../docs/decisions/0145-health-lists-ask-first.md). Read-only check with temporary, invented household data. No shipped code changed.

## Finding, worst first

1. **The fresh sharing page says “Everything is as usual” while health choices still need answers.** `src/dashboard/web/templates/sharing.html` renders that sentence whenever the list of saved changes is empty. A fresh household has five unanswered health lists, so the question card above it says they stay only on this computer, but “Everything is as usual” can sound as though setup is finished. When `questions` is nonempty and `changed` is empty, say **“No sharing choices changed yet. These health lists still need an answer and stay only on this computer.”** Keep the existing sentence only when there are no unanswered questions. This is a clarity issue; the data stayed local in the checks below.

## What held

- **Five lists, no silent yes:** Fresh People Important details, Medicine doses, and Pets Treatments and medicine, Treatments given, and Vet visits all started at “not answered yet.” No choice row or change-log line was created, and no unanswered health record appeared in the first-copy snapshot. Medical first-aid readiness and Pets Weigh-ins were correctly outside this question, as decision 0145 specifies.
- **Both answers:** Settings, What your other computers get showed **“Share them or keep them here?”**, **Share them**, **Keep them here**, and **“Until someone answers, it stays only on this computer.”** Keep saved a local choice without a pending copy. Share on a private list first asked **“Start sharing these private things?”**; after confirmation it saved the choice. Share on a non-private health list saved directly. Undo returned the list to the unanswered question and removed its waiting sync lines. A stale answer form was refused by the focused tests.
- **Existing households:** A simulated pre-0145 household kept explicit saved local and shared choices on restart. The remaining lists still on old defaults became unanswered. Startup removed their old waiting change-log lines; waiting lines for a list explicitly kept Shared remained. An unanswered list was excluded from both new log entries and the snapshot.
- **Words:** The question, the keep-here explanation and the private confirmation use household words. The sentence above is the one mixed signal seen in this pass.

## Evidence and limits

The focused `test_health_lists_ask_first_0145.py` suite passed all 14 cases. A temporary Flask test client checked the fresh sharing page and answer paths; existing-household migration used a simulated old Shared default rather than a previous installed binary. Pairing is not shipped, so a real second-computer first-copy journey was not possible; the snapshot and change-log boundaries were checked directly. The five-list inventory and wording follow decision 0145 and current declarations, checked **29 November 2026**.
