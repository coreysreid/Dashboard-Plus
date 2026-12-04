# Consent screens, proposed words and states

Checked **4 December 2026** against `docs/plans/accounts-and-consent.md`, this folder's `RESPONSE.md`, `MODEL.md` and `ROLES.md`, and decisions 0067, 0140 and 0145. This is the proposed item 167 walk-through, not a shipped screen or an approved authentication design. No new account, grant or helper ability exists until Lane A records the decisions and builds it. A local app account need not be a cloud sign-in.

## Rules on every screen

- A blank answer, a pending invitation, a refused vote and an expired or changed approval grant **no access**. The person preparing a change cannot use it while another owner decides. Every scope and every information owner is rechecked before activation.
- **Look** and **Suggest records** are separate choices. Suggest creates a proposal on Review; it never accepts, changes or deletes a record. For a person, accepting on Review also needs edit authority. For an agent, accepting is never available.
- A broad module grant is narrowed by its list and detail choices. A person cannot grant a field they do not own. Money and health start at **No access** for new parties, including joint-account members. **Show** and **View all** are display choices after permission, never permission themselves.
- An agent's “local” or “online” description is chosen by the household, not verified by Dashboard. Treat either key as copyable. The old helper rule of no private detail remains until a separately approved full-view design ships.
- A grant that widens access must explain that a recipient might keep a copy. Withdrawing stops new access on reachable copies and queued sends; already seen, printed, exported or sent information cannot be recalled. An offline device applies withdrawal when it reconnects.

## A. Invite a person to a joint account

| Screen | What the person sees and does |
|---|---|
| 1. **Choose account** | Heading: **“Invite someone to Example Household”**. Under it: **“This invitation is for this account only. It will not open your private account or another account.”** Link: **“Add a People record instead”** for someone who does not use Dashboard. Button: **“Continue”**. |
| 2. **Choose recipient and role** | **“Who are you inviting?”** Use a direct, private invitation address or code agreed in the account model; do not show a directory of accounts. **“Start as: Member / Guest”**; Owner requires its own explicit joint-ownership decision. **“They will see nothing until the invitation and access choices are approved.”** Buttons: **“Review invitation”**, **“Cancel without inviting”**. |
| 3. **Choose access** | The module/list/detail picker below starts at **No access**. The invitation may give membership alone; it must not silently include records. Explain: **“Choose only what this person needs. Money and health are off until their information owners say yes.”** Button: **“Review what they could see”**. |
| 4. **Review before any name is revealed** | Show the intended recipient, role, joint-account name, and a complete scope summary, including fields and whether suggestions are allowed. **“The invitation has not been sent. Every required owner must approve showing this account and granting this access.”** Buttons: **“Ask owners to approve”**, **“Go back”**, **“Discard invitation”**. An administrator may prepare this page but cannot cast a missing owner's yes. |
| 5. **Owners decide** | Each required owner, in their own signed-in session, sees **“Person B may be invited to Example Household as a Member”**, the exact scope and **“No access begins until every required owner agrees and Person B accepts.”** Buttons: **“Approve this exact invitation”**, **“Do not invite”**, **“Decide later”**. A no leaves it inactive; a changed recipient, role, scope or owner set invalidates earlier approvals. |
| 6. **Recipient accepts** | Only after approvals, the named recipient sees the joint account's name and inviter: **“Join Example Household? You can leave later. Your private account stays separate.”** Buttons: **“Join this account”**, **“Decline”**. Decline creates no membership and reveals no joint records. A People entry becomes associated with the login only after that person confirms it is theirs. |

For an **individual account**, its owner can instead offer one named person a scoped guest grant. The guest starts at **No access**; the owner chooses the exact list and details, reviews the invitation and approves it in their own account. The invitee then accepts or declines. No administrator or joint quorum exists on an individual's private account. The invitation reveals only the scope offered to that guest, not the rest of the account.

## B. Choose module, list and detail scope

The same picker is used for a person or agent. It shows an effective-access preview beside every narrower choice and never makes a denied detail visible through names, counts, search or export.

1. **Module:** **“Money — No access / Choose lists”**. Do not offer a one-press Money full view by accident. Opening it shows only list names the preparer may grant; it does not reveal account data to the recipient yet.
2. **List:** **“Money › Money out — No access / See records without private details / Choose details”**. A list left at No access stays closed even if Money has a broader grant. Other Money transaction types are separate lists.
3. **Detail:** **“Money › Money out › Amount — Keep private / Let this party see”**. Place another choice beside it: **“May suggest new Money out records? No / Yes, waiting on Review”** only if that kind of suggestion is supported and approved. If not supported, say **“Suggestions for this list are not available.”** The person cannot grant Amount merely by choosing Suggest.
4. **Preview:** **“Person B could see Money out, but not Amount. They could not see other Money lists. Suggested records would wait on Review.”** For a full-view agent, list each private field instead of saying only “all”. Button **“Continue to owner approval”**; **“Go back”** changes the draft only.

If a detail belongs to a different information owner, show **“This detail needs its owner's own yes. It will stay hidden until they decide.”** If the owner is unknown, hold the detail closed and ask to resolve ownership; do not treat the joint account's owners as substitutes. A display-only **View all** button can reveal Amount only to a signed-in person who already has this permission.

## C. Add a local or online agent

| Screen | Exact words and action |
|---|---|
| 1. **Name the agent** | Heading: **“Add an agent to Example Household”**. Ask **“Name this helper”** and **“Where will it run? On this computer / With an online service / Not sure”**. Help: **“This describes your setup; Dashboard cannot prove where the agent runs. Anyone with its key can use the access you approve.”** |
| 2. **Choose powers** | **“Look only”** or **“Look and suggest new records”**. Explain **“Suggestions wait for a person on Review. An agent cannot accept, change or delete records, or take part in consent.”** For a receipt helper: **“It may suggest each receipt line within the lists you choose. It does not save a purchase until a person reviews it.”** |
| 3. **Choose scope** | Use the module/list/detail picker. It starts at No access. Current v1 private fields remain unavailable. If a later full-view option has been separately approved, label it **“Include these private details”** and list every one; require direct approval from every information owner, with no cede or opt-out substitute. |
| 4. **Risk and owner review** | **“This key can read what you choose. An online service may keep a copy. A local agent's key can also be copied. A new agent cannot see anything while owners are deciding.”** Show name, run-location claim, account, exact lists/details, Look/Suggest, expiry and each required owner's status. Buttons: **“Ask owners to approve”**, **“Go back”**, **“Cancel without a key”**. |
| 5. **Each owner approves** | In an independent signed-in session: **“Approve Example Receipt Helper for Example Household?”** Show exact fields and risk. **“Your access choice is not finished until you complete the security check. Everyone required must do this for themselves.”** Buttons: **“Agree to this scope and continue to security check”**, **“Do not allow”**, **“Decide later”**. A cede/opt-out arrangement cannot replace direct approval for private full view under item 164's recommendation. |
| 6. **Second check, then key** | After all owners approve, require the high-risk screen below for each required approver. Only then create and show the scoped key once to the authorized person setting up the agent: **“Copy this key now. It will not be shown again.”** **“Revoke this key”** stays available. A rejected, stale or incomplete request never creates a usable key. |

For an individual's private account, that person is the sole required owner and completes the same review and second check. An administrator of a different joint account cannot prepare or approve the private grant.

## D. High-risk warning and second check

Proposed screen for adding an agent to a joint account or widening it to private details:

> **An agent could copy what it sees.** You are approving access to **Example Household › Money › Money out › Amount** for **Example Receipt Helper**. It may run online even if you chose “On this computer.” Suggested records still wait on Review. This choice cannot recall copies already taken. **Person A and Person B must each approve in their own account.**

Fields: **“Confirm with your account password”** and **“Enter your one-time code”**. Buttons: **“Approve this exact access”** and **“Go back without approving”**. A wrong, expired or interrupted check says **“No access was granted. Try again from the current request.”** It must not echo either secret, store it in a module, ledger, export or log, or let one owner's session answer for another. The method that produces an independent one-time code, its enrollment and lost-device recovery are still **open design decisions**. If they are unavailable, the high-risk grant cannot proceed; the screen must not pretend a password alone meets the requested check.

## E. Cede a vote or opt out

Only an owner, signed in to their own account, sees **“How should your vote count for Example Household?”** This is a separate consent setting, not an agent suggestion. The screen shows the named joint account, decision class and end date. Default: **“I decide each request myself.”**

- **Cede my vote:** **“Let Person B vote for me on [named joint-account scope] until [date]. I can take this back for future requests.”** Show Person B's name, scope and affected decision classes; refuse a cycle, unavailable delegate or delegation into an individual's private account. Button: **“Confirm this delegation”**.
- **Opt out:** **“I will accept what the other owners decide on [named joint-account scope] until [date]. Outside this scope, ask me.”** If every owner opts out, no grant can proceed. Button: **“Confirm I will not vote in this scope”**.
- **Direct approval still needed:** **“An agent's full view of information you own still needs your own yes. These choices cannot give it for you.”** The owner may **“End this arrangement”** at once for future requests. Earlier grants are not silently revoked; withdraw them separately.

The review page says exactly which pending requests this change would affect. A changed delegation invalidates pending votes that depended on it; re-evaluate quorum before activation. Store an attributable ledger event, not a password or code. An administrator and an agent cannot open this setting on another owner's behalf.

## F. Withdraw access

From **“Who can see this?”**, an information owner opens a party's exact scope. Button: **“Stop this access”**. Confirmation:

> **Stop new access for Person B to Money out Amount?** This takes effect now on this computer and stops new pages, exports, prints, suggestions and queued sends from reachable copies. An offline device applies it when it reconnects. Information already viewed, printed, exported or sent cannot be taken back.

Buttons: **“Stop access now”** and **“Keep access”**. One information owner may withdraw their own grant without an administrator or another owner's vote. After saving, show **“Access stopped here. Some other devices may still be offline. See the consent history for when they receive the change.”** A joint owner may **“Revoke agent key now”** without waiting for a second owner, and an administrator may suspend a suspect key; restoring or replacing it requires fresh owner approval. Neither action erases an accepted record or an earlier external copy.

## States and acceptance walks

| State | What is shown | What is allowed |
|---|---|---|
| Draft | **“Nothing has been sent or shared.”** | Back, edit or discard. |
| Waiting for owners | **“Waiting for Person B. No access has started.”** | Required owner decides in their own session; preparer may cancel. |
| Refused | **“Person B did not approve. No access was granted.”** | Start a new, exact request; no override by an administrator or agent. |
| Stale | **“This request changed while it was waiting. Review it again; earlier approvals no longer count.”** | Recheck owner set, scope, detail ownership and recipient. |
| Approved, second check missing | **“Owners agreed, but the security check is unfinished. No agent key exists.”** | Each required owner completes their own check or cancels. |
| Active | **“Access started on [day and time]. See who approved it.”** | See exact scope, narrow, withdraw or revoke key. |
| Withdrawn | **“New access stopped here on [day and time]. Offline copies may catch up later.”** | Read history; new widening needs a new approval. |

Walk 1: Person A prepares a household invitation for Person B, leaves Money at No access, and obtains all required owner approvals before Person B even sees the household name. Person B declines; no account switcher entry or pantry record appears. Walk 2: Person A and Person B each approve a local receipt agent's Stock suggestion scope; the high-risk checks finish, a key is issued once, and every receipt line waits on Review. Walk 3: an online agent requests Money out Amount; the preparer cannot silently widen the key, and every information owner directly approves private full view only if the later design allows it. Walk 4: Person A withdraws their own detail grant while Person B's computer is offline; new local access stops, the remote copy remains a named limitation until reconnection, and prior printed copies cannot be erased.

**Core work before promotion:** agree on local identity and independent second factor; enforce account-bound grants for every route and export; resolve mixed ownership and offline-device delivery; keep proposal, votes and effective grant separate; store consent events without secrets; test stale owner sets, lost devices and immediate key revocation. Items 168–170 fill in the ledger, agent misuse and migration details. Until then, these are screen words for review, not instructions a household can rely on today.
