# Agents with account and owner consent

Checked **4 December 2026** against `docs/plans/accounts-and-consent.md`, `docs/WORKSTREAMS.md` item 169, decisions 0067 and 0158, and this folder's `RESPONSE.md`, `MODEL.md`, `ROLES.md`, `WALKTHROUGH.md` and `LEDGER.md`. This is a proposed future contract, not a shipped grant. Today a helper key is module-scoped, can look or suggest, and **cannot read or send private details**. No account identity, joint vote or full-view agent permission is live. Lane A should not relax v1 from this draft alone.

## What a permitted agent can do

An agent has one key bound to one app account, one effective consent scope and an optional expiry. The agent is not an account member, administrator or information owner. Its **Look** permission returns only the module, list, record and detail values the relevant information owners approved. Its **Suggest** permission may add new proposals for named record kinds within that scope. A suggestion waits on Review for a person with separate authority to accept the resulting write; it cannot edit, delete, merge, accept or change consent. A broad module tick never overrides a narrower list or detail denial. A hidden account must reveal no title, count, list name or error hint through the API.

An individual account's owner approves its agent. A joint-account agent stays inactive until every required information owner has approved the exact account, recipient, Look/Suggest level and module/list/detail scope. A pending, refused or stale vote is no. The approved scope and owner set are rechecked when a key is issued and on every read or suggestion. A change to recipient, scope, owners or cede status resets approvals. An administrator may prepare and execute the agreed grant, but cannot supply an owner's vote. An agent cannot ask for, propose, vote on, approve, cede, opt out of or withdraw consent, and cannot approve its own proposal.

**Private full view is a later, separate decision.** The current v1 helper rule remains no private fields. If User 1 approves a future full-view option, Review must name every private field, the particular account and agent, where the key may run, and the fact that a copy cannot be recalled. Every *information owner* approves directly in their own session and completes the high-risk second check; cede and opt-out do not substitute. No usable key exists until all checks finish. “View all” on a person's screen is display only and never gives an agent anything. Fraud-grade values banned by decision 0141 remain unavailable regardless of consent.

## An offline receipt helper

The household may choose a helper that runs on its own computer to read a receipt and suggest one proposed entry per receipt line, with related entries arriving as one reviewed batch. It sends a stable retry key, source and short reason; a retry with the same key cannot create another batch. Each proposed line shows the source and what will be added. A person checks the shop, date, item, amount, price and any linked Stock in before acceptance. Suggest does not mean saved, paid, or checked for accuracy. The helper cannot silently turn receipt text into a Money record, change a budget, approve a refund, or accept all its own rows. A proposed private amount is possible only under a future exact consent decision; until then current v1 leaves it for the person to enter. No receipt text may carry passwords, full card or account numbers or ID scans into names, reasons, logs or the proposal queue.

**“Offline” is a household description, not a safety certificate.** Dashboard cannot prove a program never sends data elsewhere. The setup page should say: **“This says where you expect the agent to run. Dashboard cannot verify it. Anyone with its key could use the access you approve.”** Show **On this computer**, **With an online service** and **Not sure** with the same key and consent checks. For an online service say: **“The service may keep a copy of what the agent can read. You cannot take that copy back.”**

## Misuse and exact refusals

These are proposed words. An API refusal must not name a hidden account, list, owner or field. The owner-facing settings page may explain more after its own permission check.

| Case | What must happen | Words to show |
|---|---|---|
| Missing, stolen, revoked or rotated key | Refuse every read and suggestion with the same generic unauthorized response; never confirm whether a key or account exists. A joint owner may revoke immediately; an administrator may suspend. Restore or reissue needs fresh owner approval. | API: **“This agent key cannot be used. Ask an owner to check the agent in Dashboard.”** Owner page: **“This key has been stopped. The agent cannot use it again.”** |
| Wrong account or ungranted module, list or detail | Return no names, counts or private values. A broader tick cannot defeat a detail denial. For hidden account, list or record paths, use the same HTTP 404 `not_found` status and message as a nonexistent path, as in the current API. | **“That table or record could not be found. GET /api/v1/tables lists what this helper may use.”** |
| Consent request or Review acceptance by agent | Refuse before reading request contents or changing state. | **“Agents cannot manage access or accept suggestions. Ask an owner in Dashboard.”** |
| New grant lacks one owner's yes or a second check | Keep it pending, mint no usable key and do not let an administrator bypass the owner. | Owner page: **“Access has not started. Every required owner must approve this exact request and finish their security check.”** |
| Private full view not approved or unavailable in v1 | Return no private field or field name. | **“Private details are not available to this agent.”** |
| Rushed approval | Show exact recipient, account, fields, Look/Suggest, online-copy risk and each required owner's status before a separate per-owner high-risk check. Cancel or stale changes leave access inactive. | **“No access was granted. Review the current request before trying again.”** |
| Permission withdrawn while a request runs | Recheck the effective grant before the final response or write. Hide queued suggestions from newly unauthorized viewers and do not accept under the old scope. | **“This agent's access changed. The request was not completed.”** |

The generic key and scope refusals should use the API's established status shape; ordinary callers should not learn whether an undisclosed account exists. Never log the bearer key, one-time code, private payload or forbidden value in a refusal. Rate and queue limits remain separate defenses; consent never removes them.

## Acceptance checks before promotion

1. Give Example Helper Look on **Example Household › Household stock › Batches** only. It cannot infer Person A's private account, Example Workshop or Example Neighbours from names, counts, search, errors, guide or OpenAPI output.
2. Give it Suggest on receipt lines but no Accept. Two sends with one retry key create one waiting batch, with one proposed entry per receipt line. No Money amount or private detail appears under current v1; a person with edit authority must review each proposed write.
3. Mark the agent **On this computer**, then run its copied key from another process or device. The same scope applies; no trust is granted by the location label. Repeat with **With an online service** and show the copy warning.
4. Two joint information owners approve exact Stock scope. Before the second yes and each required security check, no key works. Change the detail, owner set or recipient while pending; all stale approvals fail. An administrator cannot finish it for an owner.
5. If future private full view is enabled by a new decision, require direct approval from every owner of those details and list each field. A cede, opt-out, Show or View all action alone never grants it. An unowned personal detail remains closed.
6. Revoke a stolen key while Look, Suggest and Review are in flight. Later responses and writes refuse, pending content is hidden from unauthorized viewers, and no old proposal is auto-accepted. A new key has a new grant and owner approvals. No prior exported copy is claimed to be erased.
7. Try every agent consent route and a direct suggestion that looks like a grant. Each is refused without a ledger vote or permission change. No refusal or ledger line contains a secret or private field value.

**Core gap:** today's `core__helpers` and `/api/v1/` enforce module ticks, Look/Suggest and private-field exclusion. They have no app-account binding, information-owner check or consent projection. Lane A must agree on local identity, role/edit authority, the full-view rule, owner quorum, second-factor recovery, immediate key withdrawal and account-scoped API projection before implementing this plan. The ledger in item 168 is the intended enforcement source, not a display-only audit page.
