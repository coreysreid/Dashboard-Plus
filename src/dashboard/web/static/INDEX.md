# src/dashboard/web/static/  (summary: the program's own browser scripts, served at /static/; no third-party code)
| Entry | What it is | Open it when |
|---|---|---|
| common.js | On every page: the Menu button on a narrow screen (0374), Show for private details, folded panels opened for printing, Print buttons, delete confirmations, send-once forms, and the keyboard put on the message after a form is sent (0204) | changing Show, printing, a confirmation or where the keyboard lands |
| form-helpers.js | The forms' typing help: name suggestions, linked lists, typed-date previews, fields that follow a choice, Money tags typed with commas | changing how a form helps while typing |
| action-form.js | The reminder form: typing a date picks "Choose a date", and the repeat's offered date | changing the reminder form |
| place-change.js | Set up my home with many places: a Change link opens that place's form in place (decision 0207) | changing how a large home's places are changed |
| arrange-drag.js | Arrange Home and Arrange this page: drag a card into place, sending the same kind of form as the buttons (decision 0227) | changing how a dragged card lands |
| more-rows.js | "Next 50 rows" and scroll-to-load on a list | changing how a long list loads |
| review-keys.js | Review's keyboard keys and ticked count | changing Review's keys |
| setup.js | Set-up questions: add a pet or person, country and state lists, time zone guess | changing the first-run or settings questions |
| copy-key.js | The Copy button for a helper's new access key | changing the helper key page |
| copy-block.js | The Copy buttons for a helper's starting messages | changing the helper connection page |
| received-ticks.js | Received: a field behind a tick box is greyed out until ticked (decision 0380) | changing the Received form |
| list-sort.js | Shift-click a list heading to add it as the next sort level (decision 0380) | changing how a list is sorted |
| settings-tiles.js | The Settings overview: filter the tiles as you type, and send an old /settings#anchor to /settings/home (decision 0389) | changing the Settings search or old anchors |
| tick-all.js | The Tick all button on Sample records (decision 0411) | changing that button |
