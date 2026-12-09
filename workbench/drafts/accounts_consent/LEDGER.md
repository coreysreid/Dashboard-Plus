# A consent ledger for people and agents

Checked **4 December 2026** against `docs/plans/accounts-and-consent.md`, this folder's `RESPONSE.md`, `MODEL.md`, `ROLES.md` and `WALKTHROUGH.md`, and decisions 0067, 0140 and 0145. This is the proposed Batch 28 item 168 contract. It does not describe a shipped ledger or grant. The current app has one household session, module-scoped helper keys and a sharing-choice history; no individual-account identity or joint-owner quorum exists yet.

## One line: what happened, not the private data

One effective grant, change or withdrawal adds one dated, append-only line. Pending requests, votes, cede/opt-out changes and emergency key suspensions are separate linked lines. The current permission is a transactional projection of valid lines and ownership, never a word copied from the history display.

| Field | Meaning |
|---|---|
| `event_id`, `at_utc`, `policy_version` | Monotonic save order, time, and version that changed. Show time in the household's chosen format; use save order to settle ties. |
| `account_id`, `actor_account_id`, `actor_capacity`, `action` | Which individual or joint account this concerns, which signed-in person acted, whether they voted as an information owner, executed as an administrator or withdrew as a recipient, and `request`, `vote`, `grant`, `change`, `withdraw`, `cede`, `opt_out`, `key_suspend` or `key_revoke`. A program cannot be the actor for a consent vote. |
| `grant_id`, `request_id`, `prior_event_id` | Stable grant identity and links to the votes, exact request and previous effective choice without overwriting earlier history. A new request is needed after scope or owner-set changes. |
| `recipient_id`, `recipient_kind` | The named individual account, guest or account-bound agent key that would receive access. A grant is never to an unnamed “all members” party by accident. |
| `scope` | Checked identifiers for module, list and optional detail, plus the record or information-owner restriction when needed. A narrower denial wins; an unknown owner keeps their detail closed. |
| `before`, `after` | Exact level: no access, see without private details, see named private details, or suggest named record kinds. Suggest does not mean accept or edit. |
| `required_owner_ids`, `quorum_version`, `approval_event_ids` | The information owners whose yes was required and the exact owner/scope snapshot their votes answered. A new owner, changed field or changed recipient makes old votes stale. Direct owner approval is required for an agent's full view under item 164's recommendation. |
| `step_up_verified_at`, `challenge_binding` | For a high-risk grant, a non-secret record that each required owner's independent check answered this exact request and when. Never store the password, one-time code or reusable challenge secret. |
| `effective_at_utc`, `reason_code` | When this action began or stopped new access here, and a short code such as `owner_withdrawal` or `key_suspected`; no private record value or free-text explanation is needed. |

The ledger holds stable app IDs and scope identifiers, not private field values, passwords, one-time codes, helper key material, full financial account identifiers or the text of a private record. Account names, people and list labels are looked up only when an authorized viewer opens history. If that viewer cannot know an account exists, its ledger lines, counts, notifications and search results are absent, not anonymized hints. Appending lines is a program-level audit rule, not a claim that someone with direct control of a local SQLite file cannot alter it.

The **effective-grants projection** stores the current narrow permission for fast checking. It is updated in the same transaction as the event. A proposed grant remains inactive while any required owner has not answered, says no, lacks the required second check, or has a stale vote. All owners opting out, a cede cycle or an absent delegate also leaves it inactive. A recipient's membership alone never opens Money or health details; an account-wide yes cannot approve a differently owned detail.

## How a household reads its history

Settings → **Who can see this?** shows current access first. **Earlier access choices** lists one event per row, newest first, with a link to the exact scope and a folded **Who agreed?** section visible only to people entitled to know those owners and that account. Dates are shown the household's way. Do not print a secret, a private value or a hidden account's name in a row, hover title, notification or PDF.

Invented examples of the words:

| Event | History line |
|---|---|
| Request | **“Person A asked to let Example Helper look at Example Household › Household stock › Batches. No access has started.”** |
| Two-owner grant | **“Person A and Person B agreed. Example Helper may look at Batches and suggest new entries from 4 December, 2:15 pm. Suggestions still wait on Review.”** |
| Narrowing | **“Person B stopped Example Helper seeing batch notes on 4 December, 3:10 pm. Its other approved access stays as shown above.”** |
| Withdrawal | **“Person A stopped Example Helper's access to Batches here on 4 December, 4:05 pm. New access and waiting sends stopped here. One device has not received the change yet. Copies already received cannot be taken back.”** |
| Suspected key | **“Person B revoked Example Helper's key on 4 December, 4:07 pm. A new key needs fresh approval.”** |

The actual line must use the acting person's signed-in identity and the precise before/after scope, not an inferred household name. **Undo** of a widening choice is a new tightening line, never deletion of the old one. Undo or withdrawal cannot recall a printed sheet, exported file, screenshot or data already sent to an offline device. Stable IDs in ledger storage become names only after a viewer-specific permission check; otherwise use a neutral label or omit the line entirely.

| Viewer | History they may open |
|---|---|
| Information owner | Grants and votes concerning their own information, including the control to withdraw it. |
| Joint account owner | Joint-account consent state and votes they are entitled to administer, with individually owned details still narrowed. Device delivery status belongs here and to the affected information owner. |
| Recipient member or guest | Their own effective access and changes that affect it, without other owners' private votes, hidden list names or another account's history. |
| Agent | Its current allowed scope through the API, not the consent ledger, other people's votes or another account's existence. |

Whether ordinary export includes a viewer-filtered ledger is a separate decision; it must never expose another account's history by default. Backups may necessarily contain private records and ledger lines, so item 170 must decide their account isolation, restore authority and encryption. Backup access is not an implicit grant to a guest or agent.

## Withdrawal: one stop rule across every surface

1. The information owner chooses **Stop access now** in their own session; no administrator or co-owner vote is needed to tighten their own grant. Under one write lock, the core rechecks authority, increments `policy_version`, appends the withdrawal line, deactivates the effective grant and any affected agent scope, and removes or redacts queued sync payloads for that recipient. It commits all of these or none. A joint owner may revoke a suspected agent key immediately; an administrator may suspend it, but neither may quietly restore it.
2. One account-bound permission evaluator answers every read and write using account visibility, the information owners, active grant, module/list/detail denials and the fixed never-stored rules. A `Show` or `View all` choice is a display step only after permission. Pages, Home cards, linked names, search, autocomplete, counts and notifications must not disclose withheld data or even the existence of a hidden account.
3. Print and export generate a new snapshot through that evaluator for the requesting person, rechecking the policy version before sending bytes. A request that loses permission while it is being built aborts instead of finishing with a stale snapshot. Do not stream a protected export before the final check: bytes already sent cannot be recalled. Buffer the output, then check the policy version once more before sending it. Private browser responses must not be reusable as a fresh authorized page after logout or withdrawal; a prior viewed or cached copy still cannot be erased from another person's possession.
4. Sync projection and a first snapshot use the same evaluator for each destination. Queued, unsent data is scrubbed in the withdrawal transaction, including a list's existence when it is no longer shared. On reconnection, a device processes the withdrawal before any new sync or API operation; it may have read an earlier cached copy while offline. Delivery acknowledgment is tracked separately. Already delivered changes are not claimed to be recalled.
5. Each helper API read and suggestion call checks the key, account, scope and current policy. An affected key or scope is refused as soon as the withdrawal commits. Pending suggestions from a now-revoked scope are held; their content is hidden from anyone who no longer has access, and only an authorized person may see, reject or re-enter them. They are not automatically accepted under old authority. Agents cannot read ledger votes or propose a permission change.
6. Concurrent writes and long responses must recheck the current `policy_version` at their final commit or send boundary. A stale request either restarts under new permissions or refuses with plain words; it must not return a partly private export or accept a suggestion using a withdrawn grant.

**Device receipt is not withdrawal itself.** Keep a separate delivery status for each paired device: the last consent event it acknowledged and when it did so. The history can say **“Stopped here; Example Tablet has not received this yet.”** Once acknowledged, say **“Example Tablet received the change on [day/time].”** Acknowledgment proves delivery of the rule, not deletion of an earlier copy. If the last device is lost, revoke its session/key and report that a local cache may remain. This follows decision 0140's existing distinction between cleaning waiting sync lines and copies already sent.

## Acceptance checks before a build is promoted

1. Two invented owners approve the same exact recipient and scope; the second valid yes activates one grant and one grant line. A no, unanswered vote or unfinished second check yields no access or key.
2. Change a recipient, scope, owner set or detail ownership while votes wait; old approvals cannot activate the new request. Cede cycles, absent delegates and all-opt-out cases grant nothing.
3. An information owner withdraws one private detail while another owner is offline. Their local page, print, export, search, helper read/suggest and queued sync stop immediately; unrelated joint records remain available. The offline device's pending status is truthful.
4. Revoke a suspect agent key while an API request and a Review acceptance are in flight. No newly authorized response after the policy change reveals forbidden data, an in-flight stream stops at its next policy check, and no old suggestion is silently accepted. Bytes already sent remain a prior copy. A new key needs fresh approvals.
5. Generate a sheet and export before and after withdrawal. The new outputs omit withheld data; the earlier files remain named as copies that cannot be recalled. A long export must abort on a policy-version change.
6. Person B cannot find Person A's undisclosed Example Workshop account or its grant history through a switcher, search result, count, print, export, linked name, error message or helper output.
7. No consent-ledger line, consent audit payload, error or log contains a password, one-time code, key material or private record value. A backup may contain private records only under its separately reviewed account and restore rules. One human-readable line is shown for each effective grant, change and withdrawal, with votes and device acknowledgments available only to entitled viewers.

## What the core lacks today

`src/dashboard/core/sync_sharing.py` already saves a household sharing choice and its `core__audit` history in one transaction and scrubs waiting change-log lines when sharing narrows (decision 0140). It has no individual account actor, joint-owner quorum, information-owner scope, per-recipient grant or device delivery status. The v1 helper API (decision 0067) is module-scoped and forbids private detail; it does not consult this proposed ledger. Lane A needs an account-bound evaluator, transactional event/projection write, recipient-specific sync, policy-version checks at response boundaries and a migration decision before any screen in this plan can become a real grant. No accounts or consent code should be changed from this draft alone.
